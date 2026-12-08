"""Background preview and atomic application of reversible mask cleanup."""
import csv
from PyQt5.QtCore import QObject, QThread, pyqtSignal, Qt
from ui.localized_widgets import QMessageBox, QProgressDialog
from core.mask_cleanup import CleanupSession, build_plan, default_policies


class CleanupWorker(QThread):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    progress = pyqtSignal(int,str)

    def __init__(self, bindings, policies, restore, scope, parent):
        super().__init__(parent)
        self.bindings, self.policies, self.restore = bindings, policies, restore
        self.scope = scope

    def run(self):
        try:
            plan=build_plan(self.bindings, self.policies, self.restore,
                self.isInterruptionRequested, self.progress.emit)
            plan.scope=self.scope
            self.succeeded.emit(plan)
        except Exception as error:
            self.failed.emit(str(error))


def write_cleanup_audit(path, rows):
    fields = ['report_stage','image','category','instance_id','status','components','original_pixels',
              'removed_pixels','main_fraction','dominant_fraction','fragment_fraction','reason']
    with open(path, 'w', newline='', encoding='utf-8-sig') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows({key:row.get(key,'') for key in fields} for row in rows)


class MaskCleanupManager(QObject):
    def __init__(self, parent):
        super().__init__(parent)
        self.window=parent
        self.session=CleanupSession(parent)
        self.policies=default_policies()
        self.worker=None
        self.progress=None
        self.dialogs=[]
        self.last_rows=[]

    def start(self, restore=False):
        if self.worker is not None:
            return
        if self.window.evidence_manager.worker is not None:
            QMessageBox.information(self.window,'Analysis Running','Wait for the current analysis before changing masks.')
            return
        scope=self.window.cleanup_scope_combo.currentData()
        try:
            review=getattr(self.window,'review_manager',None)
            if review is not None:
                for key in review.capture(scope):review.publish(key,activate=False,recalculate=False,mark_dirty=False)
            bindings=self.session.bindings(scope)
        except ValueError as error:
            QMessageBox.information(self.window,'Mask Cleanup',str(error))
            return
        self.worker=CleanupWorker(bindings,dict(self.policies),restore,scope,self)
        self.progress=QProgressDialog('Inspecting instance components...','Cancel',0,100,self.window)
        self.progress.setWindowTitle('Restore Original Predictions' if restore else 'Mask Cleanup Preview')
        self.progress.setWindowModality(Qt.WindowModal)
        self.progress.setAutoClose(False)
        self.progress.setMinimumDuration(0)
        self.progress.canceled.connect(self.worker.requestInterruption)
        self.worker.progress.connect(lambda value,text: self.progress.setValue(min(99,value)) if self.progress else None)
        self.worker.succeeded.connect(self._ready)
        self.worker.failed.connect(self._failed)
        self.worker.finished.connect(self._finished)
        self.window.cleanup_preview_btn.setEnabled(False)
        self.window.cleanup_restore_btn.setEnabled(False)
        self.progress.show()
        self.worker.start()

    def _ready(self, plan):
        if self.worker.isInterruptionRequested():
            return
        if plan.restore:
            if not plan.entries:
                self.window.cleanup_status.setText('No applied cleanup in this source. Original predictions are already active.')
            else:
                try:
                    self.apply(plan)
                except Exception as error:
                    QMessageBox.warning(self.window,'Mask Cleanup',str(error))
        else:
            from ui.cleanup_panel import CleanupPreviewDialog
            dialog=CleanupPreviewDialog(self,plan,self.window)
            self.dialogs.append(dialog)
            dialog.finished.connect(lambda: self.dialogs.remove(dialog) if dialog in self.dialogs else None)
            dialog.show()

    def _failed(self, message):
        self.window.cleanup_status.setText(message)

    def _finished(self):
        if self.progress:
            self.progress.close()
            self.progress.deleteLater()
            self.progress=None
        worker=self.worker
        self.worker=None
        worker.deleteLater()
        self.window.cleanup_preview_btn.setEnabled(True)
        self.window.cleanup_restore_btn.setEnabled(True)

    def apply(self, plan):
        p=self.window
        if p.evidence_manager.worker is not None:
            raise ValueError('Wait for the current analysis before applying cleanup.')
        if any(viewer.export_worker is not None for viewer in p.evidence_manager.viewers):
            raise ValueError('Wait for the current evidence export before applying cleanup.')
        self.session.commit(plan)
        review=getattr(p,'review_manager',None)
        if review is not None:
            for key in review.capture(plan.scope,preserve_identity=True,action='Restore masks before cleanup' if plan.restore else 'Apply mask cleanup'):
                review.publish(key,activate=False,recalculate=False)
        self.last_rows=plan.rows
        # Old galleries contain a snapshot. Close them so they cannot export stale evidence.
        for viewer in list(p.evidence_manager.viewers):
            viewer.close()
        p.evidence_manager.results.clear()
        for kind in ('geometry','spatial'):
            getattr(p,kind+'_evidence_status').setText('Masks changed. Run Analyze again.')
        p.evidence_manager.refresh_buttons()
        m=p.segmentation_manager
        from core.phenotype_calculator import PhenotypeCalculator
        m.phenotype_calculator=PhenotypeCalculator(p.scale_factor)
        # Cached per-class tables must also be refreshed before class switching/export.
        complete = all(getattr(m,name,None) is not None for name in ('stomata_results','pavement_cell_results','aperture_results'))
        for category,attr,table in [('stoma','stomata_results','stoma_df'),
                                   ('pavement-cell','pavement_cell_results','pavement_df'),
                                   ('area','aperture_results','aperture_df')]:
            data=getattr(m,attr,None)
            if data is not None and not complete:
                setattr(m,table,m.phenotype_calculator.calculate_basic_properties(
                    data.get('masks',[]),data.get('boxes',[]),data.get('confidences',[])))
        if complete:
            m.calculate_comprehensive_phenotype()
        if getattr(m,'batch_multi_results',None):
            m.batch_comprehensive_reports=[]  # batch export recalculates from masks, never old reports
        fov=p.fov_manager
        fov_data = getattr(fov,'merged_multi_results',None) or {}
        changed_owners = {id(entry[0].data) for entry in plan.entries}
        if fov_data and any(id(data) in changed_owners for data in fov_data.values()):
            fov.phenotype_calculator=PhenotypeCalculator(p.scale_factor)
            fov.calculate_comprehensive_phenotype_multi()
            m.fov_comprehensive_report=fov.comprehensive_report
        if len(p.instance_masks):
            m.on_calc_phenotype()
        else:
            m.current_phenotype_df=None
        p.clear_axis_lines()
        p.update_display()
        cleaned=sum(row['status']=='cleaned' for row in plan.rows)
        review=sum(row['status'] in ('review','empty') for row in plan.rows)
        text=('Original predictions restored.' if plan.restore else f'Applied: {cleaned} instance(s) cleaned; {review} need review.')
        p.cleanup_status.setText(text+' Re-run phenotype evidence analysis after any mask change.')
        p.status_label.setText(text)

    def shutdown(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            return False
        return True
