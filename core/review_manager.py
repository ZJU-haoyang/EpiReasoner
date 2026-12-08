"""Project/review orchestration. EpiBrain and training workflows are untouched."""
from pathlib import Path
import numpy as np
from PIL import Image
from PyQt5.QtCore import QObject,QThread,pyqtSignal,QTimer,Qt,QStandardPaths
from ui.localized_widgets import QFileDialog, QMessageBox, QProgressDialog
from core.review_document import ReviewFrame,CATEGORIES
from core.analysis_policy import AnalysisMasks
from core.mask_cleanup import CleanupSession,mask_identity,valid_backup,CATEGORY_ATTRS,PREFIXES
from core.project_store import save_project,load_project


class ReviewTask(QThread):
    succeeded=pyqtSignal(object);failed=pyqtSignal(str)
    def __init__(self,fn,parent):super().__init__(parent);self.fn=fn
    def run(self):
        try:self.succeeded.emit(self.fn(self.isInterruptionRequested))
        except Exception as error:self.failed.emit(str(error))


class ReviewManager(QObject):
    changed=pyqtSignal()
    def __init__(self,parent):
        super().__init__(parent);self.window=parent;self.frames={};self.active_key=''
        self.path='';self.dirty=False;self.syncing=False;self.dialog=None
        self.close_after_save=False
        self.worker=None;self.progress=None;self.measure_worker=None;self.measure_pending=False
        self.bindings_by_key={};self.tokens={};self.project_generation=0
        self.measure_timer=QTimer(self);self.measure_timer.setSingleShot(True)
        self.measure_timer.timeout.connect(self._start_measurements)
        self.autosave_timer=QTimer(self);self.autosave_timer.setInterval(120000)
        self.autosave_timer.timeout.connect(self.autosave);self.autosave_timer.start()

    def key_for(self,image,kind='image'):return kind+':'+str(image)

    def capture(self,scope='current',replace=False,preserve_identity=False,action='Import updated predictions'):
        p=self.window;session=CleanupSession(p)
        displayed_fov=(p.current_image_array is not None and p.current_image_array is getattr(p.fov_manager,'original_array',None))
        if displayed_fov and scope=='current':scope='fov'
        if displayed_fov and scope=='batch' and getattr(p,'_review_display_kind','')!='fov':self.ensure_fov()
        try:bindings=session.bindings(scope)
        except ValueError:
            bindings=[]
            if scope=='fov' and getattr(p.fov_manager,'original_array',None) is None:raise
            if scope=='current' and p.current_image_array is None:raise
            if scope=='batch' and (not p.batch_mode or not p.image_paths):raise
        groups={}
        for b in bindings:groups.setdefault(b.image,{})[b.category]=b
        current_path=p.image_paths[p.current_image_index] if p.image_paths and p.current_image_index<len(p.image_paths) else 'Current image'
        if scope=='current':groups.setdefault(current_path,{})
        elif scope=='batch':
            for image in p.image_paths:groups.setdefault(image,{})
        elif scope=='fov':groups.setdefault(getattr(p.fov_manager,'original_source_path','') or 'Merged FOV',{})
        keys=[]
        for image,classes in groups.items():
            kind='fov' if scope=='fov' else 'image';key=self.key_for(image,kind)
            relevant=[b for b in bindings if b.image==image]
            token=tuple(sorted((category,mask_identity(b.data[b.masks_key])) for category,b in classes.items()))
            self.bindings_by_key[key]=relevant
            if key in self.frames and not replace and (self.tokens.get(key)==token or not classes):
                keys.append(key);continue
            if kind=='fov':rgb=p.fov_manager.original_array
            elif image==current_path and p.current_image_array is not None and not displayed_fov:rgb=p.current_image_array
            elif key in self.frames:rgb=self.frames[key].image
            else:
                with Image.open(image) as original:rgb=np.asarray(original.convert('RGB'))
            existing=self.frames.get(key)
            frame=ReviewFrame(Path(image).name,rgb,p.scale_factor,image,kind)
            frame.confidence_threshold=p.confidence_slider.value()/100
            if existing is not None:
                frame.roi=existing.roi;frame.shape_rule=existing.shape_rule;frame.count_rule=existing.count_rule
            for category,b in classes.items():
                if category not in CATEGORIES:continue
                data=b.data;masks=data[b.masks_key]
                score_key='instance_confidences' if b.masks_key=='instance_masks' else b.masks_key.replace('masks','confidences')
                scores=list(data.get(score_key,data.get('scores',[1.]*len(masks))))
                scores=[float(scores[i]) if i<len(scores) else 1. for i in range(len(masks))]
                backup=valid_backup(data,b.masks_key,b.metadata_key)
                if existing is not None and category in existing.layers and mask_identity(masks)==mask_identity(existing.layers[category]['masks']):
                    frame.layers[category]=existing.state()['layers'][category]
                    frame.next_ids[category]=existing.next_ids[category]
                    continue
                frame.import_layer(category,masks,scores,backup['raw'] if backup else None,backup['audit'] if backup else None)
                if preserve_identity and existing is not None and category in existing.layers and len(existing.layers[category]['masks'])==len(masks):
                    old=existing.layers[category];new=frame.layers[category]
                    new['raw']=list(old['raw']);new['uids']=list(old['uids']);new['states']=dict(old['states'])
                context=getattr(masks,'context',None)
                if context:
                    frame.roi=context.roi;frame.shape_rule=context.shape_rule;frame.count_rule=context.count_rule
                    frame.layers[category]['states']=dict(context.states);frame.scale_factor=context.scale_factor
            if existing is not None:
                # Importing new predictions is itself undoable; old original masks remain in history.
                existing.command(action,lambda f=existing,new=frame:f.restore_state(new.state()))
                frame=existing
            self.frames[key]=frame;self.tokens[key]=token;keys.append(key)
            self.dirty=True
        return keys

    def assert_current(self,key):
        frame=self.frames[key];scope='fov' if frame.kind=='fov' else ('batch' if self.window.batch_mode else 'current')
        try:bindings=CleanupSession(self.window).bindings(scope)
        except ValueError:return
        relevant={b.category:b for b in bindings if b.image==frame.source or (frame.kind=='fov' and b.image==(frame.source or 'Merged FOV'))}
        if not relevant:return
        token=tuple(sorted((c,mask_identity(b.data[b.masks_key])) for c,b in relevant.items()))
        if key in self.tokens and token!=self.tokens[key]:
            raise ValueError('Segmentation changed outside this window. Use Import Latest Segmentation before editing this image.')

    def ensure_active(self):
        if self.syncing or self.window.current_image_array is None or not len(self.window.instance_masks):return
        p=self.window
        before={key:frame.revision for key,frame in self.frames.items()}
        if getattr(p.fov_manager,'original_array',None) is p.current_image_array:
            scope='fov'
        else:scope='current'
        try:keys=self.capture(scope)
        except (ValueError,OSError):return
        if not keys:return
        key=keys[0];frame=self.frames[key]
        if frame.scale_factor!=p.scale_factor:
            frame.command('Change calibration',lambda:setattr(frame,'scale_factor',float(p.scale_factor)))
            self.dirty=True
        if frame.confidence_threshold!=p.confidence_slider.value()/100:
            frame.command('Change confidence threshold',lambda:setattr(frame,'confidence_threshold',p.confidence_slider.value()/100))
            self.dirty=True
        changed=before.get(key)!=frame.revision
        self.publish(key,activate=False,recalculate=changed,mark_dirty=changed)

    def ensure_fov(self):
        if self.syncing:return
        try:
            before={key:frame.revision for key,frame in self.frames.items()}
            for key in self.capture('fov'):
                frame=self.frames[key]
                if frame.scale_factor!=self.window.scale_factor or frame.confidence_threshold!=self.window.confidence_slider.value()/100:
                    def configure():frame.scale_factor=self.window.scale_factor;frame.confidence_threshold=self.window.confidence_slider.value()/100
                    frame.command('Change analysis settings',configure)
                changed=before.get(key)!=frame.revision
                self.publish(key,activate=False,recalculate=changed,mark_dirty=changed)
        except (ValueError,OSError):return

    def prepare_batch(self):
        before={key:frame.revision for key,frame in self.frames.items()}
        keys=self.capture('batch')
        for key in keys:
            frame=self.frames[key];threshold=self.window.confidence_slider.value()/100
            if frame.confidence_threshold!=threshold:
                frame.command('Change confidence threshold',lambda f=frame:setattr(f,'confidence_threshold',threshold));self.dirty=True
            self.publish(key,activate=False,recalculate=False,mark_dirty=False)
        if any(before.get(key)!=self.frames[key].revision for key in keys):self.invalidate_evidence();self.changed.emit()
        return keys

    def invalidate_evidence(self):
        p=self.window
        if p.evidence_manager.worker is not None:p.evidence_manager.worker.requestInterruption()
        for viewer in list(p.evidence_manager.viewers):
            if viewer.export_worker is None:viewer.close()
        p.evidence_manager.results.clear()
        p.evidence_manager.refresh_buttons()
        for kind in ('geometry','spatial'):getattr(p,kind+'_evidence_status').setText('Review or analysis rules changed. Run Analyze again.')

    def publish(self,key,activate=True,recalculate=True,mark_dirty=True):
        if self.syncing:return
        p=self.window;m=p.segmentation_manager;frame=self.frames[key]
        results={category:frame.to_result(category) for category in frame.layers}
        self.syncing=True
        try:
            # Update every known alias for this image, including legacy batch fields.
            for b in self.bindings_by_key.get(key,[]):
                if b.category not in results:continue
                data=results[b.category]
                b.data[b.masks_key]=data['masks'];b.data[b.boxes_key]=data['boxes']
                score_key='instance_confidences' if b.masks_key=='instance_masks' else b.masks_key.replace('masks','confidences')
                b.data[score_key]=data['confidences']
                if b.masks_key=='masks':
                    b.data['scores']=data['scores'];b.data['instance_count']=data['instance_count']
                if '_mask_cleanup' in data:b.data[b.metadata_key]=data['_mask_cleanup']
                else:b.data.pop(b.metadata_key,None)
            if frame.kind=='fov':
                fov=p.fov_manager;fov.original_array=frame.image;fov.original_image=Image.fromarray(frame.image)
                fov.original_source_path=frame.source;fov.merged_multi_results=results
                fov.merged_single_result=None
                mapping={'stoma':'stomata','pavement-cell':'pavement','area':'aperture'}
                p.fov_merged_results={mapping[c]:data for c,data in results.items()}
                m.fov_merged_results=p.fov_merged_results
            else:
                if frame.source in p.image_paths:
                    index=p.image_paths.index(frame.source)
                    if p.batch_mode:
                        if m.batch_multi_results is None:m.batch_multi_results=[{} for _ in p.image_paths]
                        while len(m.batch_multi_results)<len(p.image_paths):m.batch_multi_results.append({})
                        m.batch_multi_results[index]=results
                # Saved projects carry every image's categories, not only the active prompt.
            active_source=p.image_paths[p.current_image_index] if p.image_paths and p.current_image_index<len(p.image_paths) else 'Current image'
            displayed_fov=(p.current_image_array is not None and p.current_image_array is getattr(p.fov_manager,'original_array',None))
            is_current=(frame.kind=='image' and frame.source==active_source and not displayed_fov) or (frame.kind=='fov' and p.current_image_array is frame.image)
            if activate or is_current:
                self.active_key=key
                if frame.kind=='image' and frame.source in p.image_paths:p.current_image_index=p.image_paths.index(frame.source)
                p.current_image_array=frame.image;p.current_image=Image.fromarray(frame.image)
                p._review_display_kind=frame.kind
                if activate:p.state=None  # Rebuild EpiVision state lazily before a new prediction.
                if activate:
                    p.confidence_slider.blockSignals(True);p.confidence_slider.setValue(round(frame.confidence_threshold*100));p.confidence_slider.blockSignals(False)
                p.scale_factor=frame.scale_factor
                p.scale_spinbox.blockSignals(True);p.scale_spinbox.setValue(frame.scale_factor);p.scale_spinbox.blockSignals(False)
                category=p.current_prompt if p.current_prompt in results else next(iter(results),'pavement-cell')
                p.current_prompt=category
                for c,attr in CATEGORY_ATTRS.items():setattr(m,attr,results.get(c))
                for c,prefix in PREFIXES.items():
                    data=results.get(c,{'masks':[],'boxes':[],'confidences':[]})
                    setattr(p,prefix+'_masks',data['masks']);setattr(p,prefix+'_boxes',data['boxes']);setattr(p,prefix+'_confidences',data['confidences'])
                current=results.get(category,{'masks':[],'boxes':[],'confidences':[]})
                p.instance_masks=current['masks'];p.instance_boxes=current['boxes'];p.instance_confidences=current['confidences']
                p.__dict__.pop('_mask_cleanup_instance',None)
                if current.get('_mask_cleanup'):p.__dict__['_mask_cleanup_instance']=current['_mask_cleanup']
                for c,button in [('stoma','show_stomata_btn'),('pavement-cell','show_pavement_btn'),('area','show_aperture_btn')]:
                    if hasattr(p,button):getattr(p,button).setEnabled(c in results)
                if hasattr(p,'export_comprehensive_btn'):p.export_comprehensive_btn.setEnabled(all(c in results for c in CATEGORIES))
                for button in ('calc_phenotype_btn','export_btn'):
                    if hasattr(p,button):getattr(p,button).setEnabled(bool(results))
                if p.batch_mode and hasattr(p,'export_batch_comprehensive_btn'):
                    p.export_batch_comprehensive_btn.setEnabled(bool(m.batch_multi_results))
                if recalculate:
                    m.current_phenotype_df=None;m.comprehensive_report=None;m.fov_comprehensive_report=None
                    for name in ('stoma_df','pavement_df','aperture_df'):
                        if hasattr(m,name):delattr(m,name)
                    p.instance_major_axes=[];p.instance_minor_axes=[]
                    for prefix in PREFIXES.values():
                        p.phenotype_data[prefix]=[]
                        setattr(p,prefix+'_major_axes',[]);setattr(p,prefix+'_minor_axes',[])
                    p.phenotype_display.setText('Measurements are being recalculated from the reviewed masks and analysis rules.')
                    self.measure_timer.start(300)
                p.clear_axis_lines();p.update_display()
            # Recollect aliases after canonical dictionaries have been rebound.
            try:
                scope='fov' if frame.kind=='fov' else ('batch' if p.batch_mode else 'current')
                bindings=CleanupSession(p).bindings(scope)
                relevant=[b for b in bindings if b.image==frame.source or (frame.kind=='fov' and b.image==(frame.source or 'Merged FOV'))]
                self.bindings_by_key[key]=relevant
                canonical={b.category:b for b in relevant}
                self.tokens[key]=tuple(sorted((c,mask_identity(b.data[b.masks_key])) for c,b in canonical.items()))
            except ValueError:pass
            if mark_dirty:
                self.dirty=True;self.invalidate_evidence();self.changed.emit()
        finally:self.syncing=False

    def _start_measurements(self):
        if not self.active_key or self.active_key not in self.frames:return
        if self.measure_worker is not None:
            self.measure_pending=True;self.measure_worker.requestInterruption();return
        key=self.active_key;frame=self.frames[key];revision=frame.revision;generation=self.project_generation
        results={c:frame.to_result(c) for c in frame.layers};scale=frame.scale_factor
        def calculate(cancelled):
            import pandas as pd
            from core.phenotype_calculator import PhenotypeCalculator
            calc=PhenotypeCalculator(scale);calc.check_cancel=cancelled;tables={}
            for c,data in results.items():
                if cancelled():raise InterruptedError('Superseded measurement task.')
                tables[c]=calc.calculate_basic_properties(data['masks'],data['boxes'],data['confidences'])
            report=calc.generate_comprehensive_report(tables.get('stoma',pd.DataFrame()),tables.get('pavement-cell',pd.DataFrame()),
                tables.get('area'),frame.effective_area_um2,frame.name,frame.source) if all(c in tables for c in CATEGORIES) else None
            return key,revision,generation,tables,report
        self.measure_worker=ReviewTask(calculate,self)
        self.measure_worker.succeeded.connect(self._measured)
        self.measure_worker.failed.connect(lambda text:None if text.startswith('Superseded') else self.window.phenotype_display.setText(text))
        self.measure_worker.finished.connect(self._measure_finished);self.measure_worker.start()

    def _measured(self,value):
        key,revision,generation,tables,report=value
        if generation!=self.project_generation or key!=self.active_key or key not in self.frames or self.frames[key].revision!=revision:return
        p=self.window;m=p.segmentation_manager
        for c,attr in [('stoma','stoma_df'),('pavement-cell','pavement_df'),('area','aperture_df')]:
            if c in tables:setattr(m,attr,tables[c])
        m.comprehensive_report=report
        if self.frames[key].kind=='fov':p.fov_manager.comprehensive_report=report;m.fov_comprehensive_report=report
        from core.measurement_registry import apply_dataframe_state
        from types import SimpleNamespace
        for category,table in tables.items():
            state=SimpleNamespace(instance_masks=self.frames[key].layers[category]['masks'],scale_factor=p.scale_factor)
            apply_dataframe_state(state,table)
            prefix=PREFIXES[category]
            setattr(p,prefix+'_major_axes',state.instance_major_axes);setattr(p,prefix+'_minor_axes',state.instance_minor_axes)
        df=tables.get(p.current_prompt)
        m.current_phenotype_df=df;apply_dataframe_state(p,df)
        p.phenotype_data.update({PREFIXES[c]:table.to_dict('records') for c,table in tables.items()})
        m.update_phenotype_display();p.update_display()

    def _measure_finished(self):
        thread=self.measure_worker;self.measure_worker=None;thread.deleteLater()
        if self.measure_pending:self.measure_pending=False;self.measure_timer.start(1)

    def open(self):
        if self.dialog is not None:self.dialog.show();self.dialog.raise_();return
        try:
            scope=self.window.review_scope_combo.currentData()
            keys=self.capture(scope)
            if keys:self.active_key=keys[0]
        except (ValueError,OSError) as error:
            QMessageBox.information(self.window,'Review Workspace',str(error));return
        from ui.review_workspace import ReviewWorkspace
        self.dialog=ReviewWorkspace(self,self.window)
        self.dialog.finished.connect(lambda:setattr(self,'dialog',None));self.dialog.show()

    def settings(self):
        p=self.window
        return {'active':self.active_key,'image_paths':list(p.image_paths),'batch_mode':p.batch_mode,
            'current_image_index':p.current_image_index,'current_prompt':p.current_prompt,'confidence':p.confidence_slider.value(),
            'dark_mode':p.dark_mode,'vision_model_path':p.model_path_input.text(),
            'project_path':self.path,
            'cleanup_policies':{key:vars(policy) for key,policy in p.cleanup_manager.policies.items()}}

    def _project_task(self,fn,title,success,quiet=False):
        if self.worker is not None:return False
        self.worker=ReviewTask(fn,self)
        if not quiet:
            self.progress=QProgressDialog(title,'Cancel',0,0,self.window);self.progress.setWindowModality(Qt.WindowModal)
            self.progress.setMinimumDuration(0);self.progress.canceled.connect(self.worker.requestInterruption)
        def deliver(value):
            try:success(value)
            except Exception as error:QMessageBox.warning(self.window,title,str(error))
        self.worker.succeeded.connect(deliver)
        self.worker.failed.connect(lambda text:self.window.status_label.setText(title+': '+text) if quiet else QMessageBox.warning(self.window,title,text))
        self.worker.finished.connect(self._project_finished)
        if self.progress:self.progress.show()
        self.worker.start();return True

    def _project_finished(self):
        if self.progress:self.progress.close();self.progress.deleteLater();self.progress=None
        thread=self.worker;self.worker=None;thread.deleteLater()
        if self.close_after_save:
            self.close_after_save=False
            if not self.dirty:QTimer.singleShot(0,self.window.close)

    def save(self,save_as=False):
        if self.worker is not None:return
        p=self.window
        try:
            if p.current_image_array is not None:self.capture('batch' if p.batch_mode else 'current')
            if getattr(p.fov_manager,'merged_multi_results',None) or getattr(p.fov_manager,'merged_single_result',None):self.capture('fov')
        except (ValueError,OSError) as error:
            QMessageBox.warning(p,'Save Project',str(error));return
        if not self.frames:QMessageBox.information(p,'Save Project','Load an image first.');return
        path=self.path
        if save_as or not path:
            path,_=QFileDialog.getSaveFileName(p,'Save EpiReasoner Project','analysis.epireasoner','EpiReasoner Project (*.epireasoner)')
            if not path:return
        if not path.lower().endswith('.epireasoner'):path+='.epireasoner'
        snapshot={key:frame.frozen_copy() for key,frame in self.frames.items()};settings=self.settings()
        revisions={key:frame.revision for key,frame in self.frames.items()}
        def write(cancelled):save_project(path,snapshot,settings,cancelled);return path
        def saved(value):
            self.path=value
            self.dirty=revisions!={key:frame.revision for key,frame in self.frames.items()}
            p.status_label.setText('Project saved: '+value);self.changed.emit()
        self._project_task(write,'Saving Project',saved)

    def load(self):
        if self.worker is not None:return
        if self.dirty and QMessageBox.question(self.window,'Unsaved Review Changes','Replace the current project without saving?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        path,_=QFileDialog.getOpenFileName(self.window,'Open EpiReasoner Project','','EpiReasoner Project (*.epireasoner)')
        if not path:return
        recovery=Path(path+'.autosave.epireasoner')
        chosen=path
        if recovery.exists() and recovery.stat().st_mtime>Path(path).stat().st_mtime:
            if QMessageBox.question(self.window,'Recovery Available','Open the newer autosaved project?',QMessageBox.Yes|QMessageBox.No,QMessageBox.Yes)==QMessageBox.Yes:chosen=str(recovery)
        def read(cancelled):return load_project(chosen,cancelled)
        def loaded(value):self.install(*value);self.path=path;self.dirty=False;self.changed.emit()
        self._project_task(read,'Opening Project',loaded)

    def install(self,frames,settings):
        if not frames:raise ValueError('This project has no image documents.')
        p=self.window;m=p.segmentation_manager
        self.frames=frames;self.bindings_by_key={};self.tokens={};self.project_generation+=1
        p.current_image_array=None;p.current_image=None;p.instance_masks=[];p.instance_boxes=[];p.instance_confidences=[]
        p._review_display_kind='image'
        for c,attr in CATEGORY_ATTRS.items():setattr(m,attr,None)
        for prefix in PREFIXES.values():setattr(p,prefix+'_masks',[])
        p.fov_manager.original_array=None;p.fov_manager.original_image=None
        p.fov_manager.merged_multi_results={};p.fov_manager.merged_single_result=None
        p.fov_merged_results={};m.fov_merged_results={}
        p.image_paths=list(settings.get('image_paths',[]))
        image_frames=[frame for frame in frames.values() if frame.kind=='image']
        if not p.image_paths:p.image_paths=[frame.source for frame in image_frames]
        p.batch_mode=bool(settings.get('batch_mode',len(image_frames)>1));p.batch_results=[]
        m.batch_multi_results=[{} for _ in p.image_paths] if p.batch_mode else None
        p.current_image_index=min(settings.get('current_image_index',0),max(0,len(p.image_paths)-1))
        p.current_prompt=settings.get('current_prompt','pavement-cell')
        p.confidence_slider.blockSignals(True);p.confidence_slider.setValue(settings.get('confidence',50));p.confidence_slider.blockSignals(False)
        p.dark_mode=bool(settings.get('dark_mode',False));p.apply_stylesheet()
        p.model_path_input.setText(settings.get('vision_model_path',p.model_path_input.text()))
        from core.mask_cleanup import CleanupPolicy
        for category,values in settings.get('cleanup_policies',{}).items():
            if category in CATEGORIES:p.cleanup_manager.policies[category]=CleanupPolicy(**values)
        for key in frames:self.publish(key,activate=False,recalculate=False,mark_dirty=False)
        self.active_key=settings.get('active') if settings.get('active') in frames else next(iter(frames))
        self.publish(self.active_key,activate=True,mark_dirty=False)
        from ui.main_window import update_navigation_info
        p.resize_figure();update_navigation_info(p);self.invalidate_evidence()
        if self.dialog is not None:self.dialog.reload_frames()
        p.status_label.setText('Project opened. Masks, history and analysis rules restored; model weights were not loaded.')

    def autosave(self):
        if not self.frames or not self.dirty or self.worker is not None:return
        path=self.path+'.autosave.epireasoner' if self.path else str(self.recovery_path())
        try:Path(path).parent.mkdir(parents=True,exist_ok=True)
        except OSError as error:self.window.status_label.setText('Autosave unavailable: '+str(error));return
        settings=self.settings();snapshot={key:frame.frozen_copy() for key,frame in self.frames.items()}
        # Autosave uses the same atomic format and never replaces the user's saved project.
        def write(cancelled):save_project(path,snapshot,settings,cancelled);return path
        self._project_task(write,'Autosaving Recovery Project',lambda _:None,quiet=True)

    def recovery_path(self):
        return Path(QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation))/'EpiReasoner'/'recovery.epireasoner'

    def recover(self):
        if self.worker is not None:return
        if self.dirty and QMessageBox.question(self.window,'Unsaved Review Changes','Replace current changes with a recovery file?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        candidate=self.path+'.autosave.epireasoner' if self.path else str(self.recovery_path())
        path,_=QFileDialog.getOpenFileName(self.window,'Recover Autosaved Project',candidate,'EpiReasoner Project (*.epireasoner)')
        if not path:return
        def recovered(value):
            frames,settings=value;self.install(frames,settings);self.path=settings.get('project_path','');self.dirty=True
            self.window.status_label.setText('Recovery loaded. Save Project to keep this recovered version.');self.changed.emit()
        self._project_task(lambda cancelled:load_project(path,cancelled),'Recovering Project',recovered)

    def shutdown(self):
        self.measure_timer.stop();busy=False
        for thread in (self.worker,self.measure_worker):
            if thread is not None:thread.requestInterruption();busy=True
        return not busy
