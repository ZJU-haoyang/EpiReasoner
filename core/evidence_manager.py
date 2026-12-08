"""Qt orchestration for segmentation-backed analysis; model-free worker."""
import tempfile

from PyQt5.QtCore import QObject, QThread, Qt, pyqtSignal
from ui.localized_widgets import QMessageBox, QProgressDialog

from core.evidence_analysis import analyze_frames, collect_frames, missing_categories, CATEGORY_NAMES, AnalysisCancelled


class EvidenceWorker(QThread):
    progress = pyqtSignal(int, str)
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, frames, kind, parent=None):
        super().__init__(parent)
        self.frames = frames
        self.kind = kind

    def run(self):
        owner = tempfile.TemporaryDirectory(prefix='omni_evidence_')
        total = max(1, sum(len(f.cells) for f in self.frames)*20 if self.kind == 'geometry' else len(self.frames)*3)
        step = 0
        def progress(text):
            nonlocal step
            step += 1
            self.progress.emit(min(99, int(step*100/total)), text)
        try:
            result = analyze_frames(self.frames, self.kind, owner.name, progress,
                                    self.isInterruptionRequested)
            result.cache_owner = owner  # cache lifetime follows result/viewer lifetime
            self.succeeded.emit(result)
        except AnalysisCancelled:
            owner.cleanup()
            self.cancelled.emit()
        except Exception as error:
            owner.cleanup()
            self.failed.emit(str(error))


class EvidenceAnalysisManager(QObject):
    analysis_finished = pyqtSignal()

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.results = {}
        self.viewers = []
        self.worker = None
        self.progress = None
        self.last_error = None

    def scope(self):
        return self.parent_window.evidence_source_combo.currentData()

    def refresh_buttons(self, *args):
        parent = self.parent_window
        running = self.worker is not None
        for kind in ('geometry', 'spatial'):
            getattr(parent, kind + '_analyze_btn').setEnabled(not running)
            getattr(parent, kind + '_visualize_btn').setEnabled(not running and (kind, self.scope()) in self.results)
        parent.evidence_source_combo.setEnabled(not running)

    def frames(self):
        slider = getattr(self.parent_window, 'confidence_slider', None)
        review=getattr(self.parent_window,'review_manager',None)
        if review is not None:
            if self.scope()=='fov':review.ensure_fov()
            elif self.scope()=='current':review.ensure_active()
            else:
                review.prepare_batch()
        return collect_frames(self.parent_window, self.scope(), slider.value()/100 if slider else 0.5)

    def start(self, kind):
        if self.worker is not None:
            return
        self.last_error = None
        try:
            frames = self.frames()
            missing = []
            for frame in frames:
                absent = missing_categories(frame, kind)
                if absent:
                    missing.append(frame.name + ': ' + ', '.join(CATEGORY_NAMES[c] for c in absent))
            if missing:
                extra = f'\n{len(missing)-8} additional images have missing segmentation.' if len(missing) > 8 else ''
                raise ValueError('Complete these classes manually first (or use Analyze All Phenotypes):\n\n' +
                                 '\n'.join(missing[:8]) + extra)
        except (ValueError, OSError) as error:
            self.last_error = str(error)
            QMessageBox.warning(self.parent_window, 'Missing Analysis Data', str(error))
            return
        self.active_key = (kind, self.scope())
        self.worker = EvidenceWorker(frames, kind, self)
        self.progress = QProgressDialog('Preparing analysis...', 'Cancel', 0, 100, self.parent_window)
        self.progress.setWindowTitle('Single-Cell Geometry' if kind == 'geometry' else 'Population Spatial Analysis')
        self.progress.setWindowModality(Qt.WindowModal)
        self.progress.setAutoClose(False)
        self.progress.setAutoReset(False)
        self.progress.setMinimumDuration(0)
        self.progress.canceled.connect(self.worker.requestInterruption)
        self.worker.progress.connect(self._on_progress)
        self.worker.succeeded.connect(self._on_success)
        self.worker.failed.connect(self._on_error)
        self.worker.cancelled.connect(self._on_cancelled)
        self.worker.finished.connect(self._on_thread_finished)
        self.refresh_buttons()
        self.progress.show()
        self.worker.start()

    def _on_progress(self, value, text):
        if self.progress:
            self.progress.setValue(value)
            self.progress.setLabelText(text)

    def _on_success(self, result):
        self.results[self.active_key] = result
        kind = self.active_key[0]
        text = f'Analyzed {len(result.summaries)} image(s); generated {len(result.panels)} view(s).'
        if result.warnings:
            text += f' {len(result.warnings)} note(s); see the gallery.'
        getattr(self.parent_window, kind + '_evidence_status').setText(text)
        self.parent_window.status_label.setText('✅ ' + text)

    def _on_error(self, message):
        self.last_error = message
        self.parent_window.status_label.setText('Analysis failed: ' + message)
        if self.progress:
            self.progress.close()
        QMessageBox.warning(self.parent_window, 'Analysis Failed', message)

    def _on_cancelled(self):
        self.parent_window.status_label.setText('Analysis cancelled. No new results were saved.')

    def _on_thread_finished(self):
        if self.progress:
            self.progress.close()
            self.progress.deleteLater()
            self.progress = None
        thread = self.worker
        self.worker = None
        thread.deleteLater()
        self.refresh_buttons()
        self.analysis_finished.emit()

    def show_result(self, kind):
        result = self.results.get((kind, self.scope()))
        if result is None:
            QMessageBox.information(self.parent_window, 'Not Analyzed', 'Run the corresponding analysis first.')
            return
        try:
            signatures = tuple(f.signature() for f in self.frames())
            if signatures != result.signatures:
                raise ValueError('The image, segmentation, confidence or calibration has changed. Run the analysis again.')
        except (ValueError, OSError) as error:
            QMessageBox.warning(self.parent_window, 'Outdated Analysis Results', str(error))
            return
        from ui.evidence_viewer import EvidenceViewer
        viewer = EvidenceViewer(result, self.parent_window)
        self.viewers.append(viewer)
        viewer.finished.connect(lambda: self.viewers.remove(viewer) if viewer in self.viewers else None)
        selected = getattr(self.parent_window, 'explain_metric_combo', None)
        if kind == 'geometry' and selected is not None:
            viewer.select_metric(selected.currentData())
        viewer.show()

    def shutdown(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            return False
        return True
