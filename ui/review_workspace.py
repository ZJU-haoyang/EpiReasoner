"""Interactive mask review, analysis region, validation and method catalog."""
from pathlib import Path
import csv,json
import cv2
import numpy as np
from PyQt5.QtCore import Qt,QTimer,QPointF,QRectF
from PyQt5.QtGui import QImage,QPixmap,QPen,QColor,QKeySequence
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QFormLayout, QSplitter, QStackedWidget, QAbstractItemView, QSpinBox, QDoubleSpinBox, QShortcut
from ui.localized_widgets import QDialog, QWidget, QPushButton, QLabel, QTableWidget, QTableWidgetItem, QCheckBox, QTextBrowser, QFileDialog, QMessageBox, QInputDialog
from ui.controls import NoWheelComboBox as QComboBox
from ui.evidence_viewer import ImageView
from ui.phenotype_styles import STUDIO_STYLE,card,text_label,prediction_legend
from core.review_document import CATEGORIES
from core.evidence_analysis import CATEGORY_NAMES
from core.mask_cleanup import binary_mask
from core.prediction_palette import prediction_rgb,CATEGORY_ALPHA
from core.measurement_registry import metric_definitions,MEASUREMENT_VERSION


def button(text,slot,layout,primary=False):
    item=QPushButton(text);item.clicked.connect(slot)
    if primary:item.setProperty('role','primary')
    layout.addWidget(item);return item


def table(headers):
    widget=QTableWidget(0,len(headers));widget.setHorizontalHeaderLabels(headers)
    widget.setSelectionBehavior(QAbstractItemView.SelectRows)
    widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
    widget.setEditTriggers(QAbstractItemView.NoEditTriggers)
    widget.verticalHeader().hide();widget.horizontalHeader().setStretchLastSection(True)
    widget.setAlternatingRowColors(True)
    return widget


def fill_table(widget,rows,keys):
    widget.setRowCount(len(rows))
    for i,row in enumerate(rows):
        for j,key in enumerate(keys):
            value=row.get(key,'')
            if isinstance(value,float):value=f'{value:.4g}'
            item=QTableWidgetItem(str(value));item.setData(Qt.UserRole,row)
            widget.setItem(i,j,item)
    widget.resizeColumnsToContents()


class MethodsDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.setWindowTitle('Measurement Definitions');self.resize(950,650)
        self.setObjectName('phenotypeGallery');self.setStyleSheet(STUDIO_STYLE)
        layout=QVBoxLayout(self);layout.addWidget(text_label('Measurement methods','title'))
        layout.addWidget(text_label(MEASUREMENT_VERSION+'  ·  Units, formulas and interpretation limits'))
        self.definitions=metric_definitions();self.list=table(['Metric','Unit'])
        fill_table(self.list,list(self.definitions.values()),['title','unit']);layout.addWidget(self.list,2)
        self.details=QTextBrowser();layout.addWidget(self.details,1)
        self.list.itemSelectionChanged.connect(self.select)
        button('Export Definitions JSON',self.export,layout)
        if self.list.rowCount():self.list.selectRow(0)
    def select(self):
        items=self.list.selectedItems()
        if items:
            row=items[0].data(Qt.UserRole)
            self.details.setPlainText(row['title']+'\n\n'+row['definition']+'\n\n'+row['limitations']+'\n\nVersion: '+row['version'])
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Export Definitions','measurement_definitions.json','JSON (*.json)')
        if path:
            try:Path(path).write_text(json.dumps(self.definitions,indent=2,ensure_ascii=False),encoding='utf-8')
            except OSError as error:QMessageBox.warning(self,'Export',str(error))


class EditView(ImageView):
    def __init__(self,workspace):
        super().__init__(workspace);self.workspace=workspace;self.points=[];self.dragging=False
        self.preview=None;self.stroke=None
        self.setMouseTracking(True)
    def point(self,event):
        p=self.mapToScene(event.pos());h,w=self.workspace.frame.shape
        return (max(0,min(w-1,round(p.x()))),max(0,min(h-1,round(p.y()))))
    def mousePressEvent(self,event):
        mode=self.workspace.tool.currentData()
        if event.button()!=Qt.LeftButton or mode=='pan':return super().mousePressEvent(event)
        if self.workspace.raw.isChecked():return
        p=self.point(event)
        if mode=='select':self.workspace.pick(p,bool(event.modifiers()&Qt.ControlModifier));return
        if mode in ('polygon','roi','exclude_roi'):
            self.points.append(p);self.preview_points();return
        if mode in ('brush','erase','split'):
            if len(self.workspace.selected)!=1:self.workspace.message('Select one instance first.');return
            self.points=[p];self.dragging=True
            if mode in ('brush','erase'):
                self.stroke=binary_mask(self.workspace.selected_mask()).copy();self.paint(p,p)
            self.preview_points();return
    def paint(self,a,b):
        value=0 if self.workspace.tool.currentData()=='erase' else 1
        size=self.workspace.brush.value();cv2.line(self.stroke,a,b,value,size)
        cv2.circle(self.stroke,b,max(1,size//2),value,-1)
    def mouseMoveEvent(self,event):
        if self.dragging:
            p=self.point(event)
            if self.stroke is not None:self.paint(self.points[-1],p)
            self.points.append(p);self.preview_points();return
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if self.dragging and event.button()==Qt.LeftButton:
            end=self.point(event)
            if self.stroke is not None:self.paint(self.points[-1],end)
            self.points.append(end)
            self.dragging=False;mode=self.workspace.tool.currentData();points=list(self.points)
            if self.stroke is not None:
                mask=self.stroke;self.stroke=None
                if mode=='brush':mask=self.workspace.unoccupied(mask)
                self.workspace.run(lambda:self.workspace.frame.replace(self.workspace.category,self.workspace.selected[0],mask,'Paint mask' if mode=='brush' else 'Erase mask'))
            elif mode=='split':
                self.workspace.run(lambda:self.workspace.frame.split(self.workspace.category,self.workspace.selected[0],points,self.workspace.brush.value()))
            self.cancel();return
        super().mouseReleaseEvent(event)
    def mouseDoubleClickEvent(self,event):
        if self.workspace.tool.currentData() in ('polygon','roi','exclude_roi'):self.finish();return
        super().mouseDoubleClickEvent(event)
    def preview_points(self):
        if self.preview is not None:self.scene().removeItem(self.preview)
        from PyQt5.QtGui import QPainterPath
        path=QPainterPath()
        if self.points:
            path.moveTo(*self.points[0])
            for p in self.points[1:]:path.lineTo(*p)
        pen=QPen(QColor('#f43f5e'),2);pen.setCosmetic(True)
        self.preview=self.scene().addPath(path,pen)
    def cancel(self):
        if self.preview is not None:
            try:self.scene().removeItem(self.preview)
            except RuntimeError:pass
        self.preview=None;self.points=[];self.stroke=None;self.dragging=False
    def finish(self):
        if len(self.points)<3:self.workspace.message('Draw at least three polygon vertices.');return
        mask=np.zeros(self.workspace.frame.shape,np.uint8);cv2.fillPoly(mask,[np.asarray(self.points,np.int32)],1)
        mode=self.workspace.tool.currentData();frame=self.workspace.frame
        if mode=='polygon':
            mask=self.workspace.unoccupied(mask,exclude_selected=False)
            self.workspace.run(lambda:frame.add(self.workspace.category,mask))
        else:
            roi=np.ones(frame.shape,np.uint8) if frame.roi is None else np.asarray(frame.roi,np.uint8).copy()
            if mode=='roi':roi=mask
            else:roi[mask>0]=0
            self.workspace.run(lambda:frame.set_roi(roi))
        self.cancel()


class ReviewWorkspace(QDialog):
    def __init__(self,manager,parent):
        super().__init__(parent);self.manager=manager;self.selected=[];self.worker=None;self.validation=None;self.gt=None
        self.validation_identity=None;self.refreshing=False
        self.setWindowTitle('EpiReasoner · Review Workspace');self.setObjectName('phenotypeGallery')
        self.setStyleSheet(STUDIO_STYLE+'''QTableWidget {background:#fff;alternate-background-color:#f8fafc;color:#334155;border:1px solid #dce3ef;border-radius:6px;} QHeaderView::section {background:#eef2ff;color:#475569;padding:6px;border:0;} QSpinBox,QDoubleSpinBox {padding:5px;}''')
        self.resize(1420,900);self.setAttribute(Qt.WA_DeleteOnClose)
        root=QVBoxLayout(self);hero=card('hero');row=QHBoxLayout(hero)
        row.addWidget(text_label('Review & measure','title'),1)
        button('Open Project',manager.load,row);button('Save Project',manager.save,row,True)
        root.addWidget(hero)
        selectors=QHBoxLayout();self.frames=QComboBox();self.frames.setMinimumWidth(300);selectors.addWidget(self.frames,2)
        self.classes=QComboBox()
        for category in CATEGORIES:self.classes.addItem(CATEGORY_NAMES[category],category)
        selectors.addWidget(self.classes,1);self.raw=QCheckBox('Raw predictions (read only)');selectors.addWidget(self.raw)
        button('Import Latest Segmentation',self.import_latest,selectors)
        button('Methods',lambda:MethodsDialog(self).exec_(),selectors);root.addLayout(selectors)
        tools=QHBoxLayout();self.tool=QComboBox()
        for label,value in [('Select / Ctrl: multi-select','select'),('Pan','pan'),('Paint selected','brush'),('Erase selected','erase'),('Add polygon','polygon'),('Split selected with line','split'),('Set ROI polygon','roi'),('Exclude ROI polygon','exclude_roi')]:self.tool.addItem(label,value)
        tools.addWidget(self.tool,1);tools.addWidget(QLabel('Brush / cut (px)'));self.brush=QSpinBox();self.brush.setRange(1,200);self.brush.setValue(3);tools.addWidget(self.brush)
        button('Finish Polygon',lambda:self.view.finish(),tools);button('Undo',self.undo,tools);button('Redo',self.redo,tools)
        root.addLayout(tools)
        split=QSplitter(Qt.Horizontal);left=QWidget();ll=QVBoxLayout(left);ll.setContentsMargins(0,0,0,0)
        self.view=EditView(self);ll.addWidget(self.view,1);ll.addWidget(prediction_legend())
        bottom=QHBoxLayout();button('Fit Image',self.view.fit,bottom);button('100%',lambda:self.view.resetTransform(),bottom)
        bottom.addWidget(text_label('Wheel: zoom  ·  Polygon: double-click / Enter  ·  Esc: cancel'));ll.addLayout(bottom)
        split.addWidget(left);right=QWidget();right.setMinimumWidth(390);rl=QVBoxLayout(right);rl.setContentsMargins(0,0,0,0)
        self.section=QComboBox();self.section.addItems(['Instances & Quality','Analysis Region','Validation','History'])
        rl.addWidget(self.section);self.stack=QStackedWidget();rl.addWidget(self.stack,1)
        self.build_quality();self.build_region();self.build_validation();self.build_history()
        self.section.currentIndexChanged.connect(self.stack.setCurrentIndex)
        split.addWidget(right);split.setSizes([920,450]);root.addWidget(split,1)
        self.status=text_label('Select an instance to locate and review it.');root.addWidget(self.status)
        self.frames.currentIndexChanged.connect(self.change_frame);self.classes.currentIndexChanged.connect(self.change_class)
        self.raw.toggled.connect(self.render);self.tool.currentIndexChanged.connect(self.change_tool)
        manager.changed.connect(self.refresh)
        self.reload_frames()
        for key,fn in [('Ctrl+Z',self.undo),('Ctrl+Y',self.redo),('Return',self.view.finish),('Escape',self.view.cancel),('Delete',self.delete)]:
            shortcut=QShortcut(QKeySequence(key),self);shortcut.activated.connect(fn)
        QTimer.singleShot(0,self.view.fit)

    @property
    def frame(self):return self.manager.frames[self.frames.currentData()]
    @property
    def category(self):return self.classes.currentData()
    def message(self,text):self.status.setText(text)
    def import_latest(self):
        try:
            scope=self.manager.window.review_scope_combo.currentData()
            self.manager.capture(scope,replace=True);self.reload_frames()
        except Exception as error:QMessageBox.warning(self,'Import',str(error))
    def reload_frames(self):
        self.frames.blockSignals(True);self.frames.clear()
        for key,frame in self.manager.frames.items():self.frames.addItem(frame.name+(' · Merged FOV' if frame.kind=='fov' else ''),key)
        index=self.frames.findData(self.manager.active_key);self.frames.setCurrentIndex(max(0,index));self.frames.blockSignals(False)
        self.change_frame()
    def change_frame(self):
        self.view.cancel();self.selected=[];self.gt=None;self.validation=None;self.validation_identity=None
        if not self.frames.currentData():return
        try:self.manager.assert_current(self.frames.currentData())
        except ValueError as error:self.message(str(error));return
        self.manager.publish(self.frames.currentData(),activate=True,mark_dirty=False)
        self.classes.blockSignals(True);self.classes.setCurrentIndex(max(0,self.classes.findData(self.manager.window.current_prompt)));self.classes.blockSignals(False)
        self.restore_validation()
        self.refresh();self.view.fit()
    def change_class(self):
        self.view.cancel();self.selected=[];self.restore_validation();self.refresh()
        try:self.manager.assert_current(self.frames.currentData())
        except ValueError as error:self.message(str(error));return
        self.manager.window.current_prompt=self.category
        self.manager.publish(self.frames.currentData(),activate=False,mark_dirty=False)
    def restore_validation(self):
        self.gt=self.frame.ground_truth.get(self.category)
        self.validation=next((item for item in reversed(self.frame.validation_results) if item.get('category')==self.category),None)
        self.validation_identity=(self.frames.currentData(),self.category,self.validation['revision']) if self.validation else None
        fill_table(self.matches,self.validation['matches'] if self.validation else [],['prediction_id','reference_id','iou','dice'])
    def change_tool(self):
        self.view.cancel();self.view.setDragMode(self.view.ScrollHandDrag if self.tool.currentData()=='pan' else self.view.NoDrag)
    def run(self,fn):
        if self.raw.isChecked():self.message('Turn off Raw predictions before editing.');return
        try:
            self.manager.assert_current(self.frames.currentData())
            fn();self.manager.window.current_prompt=self.category;self.manager.publish(self.frames.currentData());self.refresh()
        except Exception as error:QMessageBox.information(self,'Review',str(error))
    def undo(self):self.run(self.frame.undo)
    def redo(self):self.run(self.frame.redo)
    def selected_mask(self):return self.frame.layers[self.category]['masks'][self.selected[0]-1]
    def unoccupied(self,mask,exclude_selected=True):
        result=mask.copy()
        for i,other in enumerate(self.frame.layers.get(self.category,{}).get('masks',[]),1):
            if exclude_selected and i in self.selected:continue
            result[binary_mask(other)>0]=0
        return result
    def pick(self,p,multi=False):
        masks=self.frame.layers.get(self.category,{}).get('masks',[])
        found=next((i+1 for i,m in enumerate(masks) if m[p[1],p[0]]),None)
        if not multi:self.selected=[]
        if found:
            if found in self.selected:self.selected.remove(found)
            else:self.selected.append(found)
        self.render();self.message('Selected '+', '.join(map(str,self.selected)) if self.selected else 'No instance selected.')
        self.instances.blockSignals(True);self.instances.clearSelection()
        for i,row in enumerate(self.rows):
            if row['instance_id'] in self.selected:
                for j in range(self.instances.columnCount()):self.instances.item(i,j).setSelected(True)
        self.instances.blockSignals(False)
    def render(self):
        if not self.frames.currentData():return
        frame=self.frame;raw=self.raw.isChecked();h,w=frame.shape
        token=(id(frame),frame.revision,raw)
        if getattr(self,'render_token',None)!=token:
            rgb=frame.image.astype(np.float32).copy()
            for category in ('pavement-cell','stoma','area'):
                layer=frame.layers.get(category,{})
                for i,mask in enumerate(layer.get('raw' if raw else 'masks',[]),1):
                    b=mask>0
                    if not b.any():continue
                    color=np.asarray(prediction_rgb(category,i),float)
                    alpha=CATEGORY_ALPHA[category] if layer.get('states',{}).get(str(i))!='excluded' else .12
                    rgb[b]=(1-alpha)*frame.image[b]+alpha*color
            if frame.roi is not None:rgb[~frame.roi]=rgb[~frame.roi]*.35
            rgb=np.ascontiguousarray(rgb.clip(0,255).astype(np.uint8))
            image=QImage(rgb.data,w,h,rgb.strides[0],QImage.Format_RGB888).copy()
            self.base_pixmap=QPixmap.fromImage(image);self.render_token=token
        self.view.cancel();self.view.scene().clear()
        self.view.scene().addPixmap(self.base_pixmap);self.view.scene().setSceneRect(0,0,w,h)
        pen=QPen(QColor('#fff'),2);pen.setCosmetic(True)
        for i in self.selected:
            masks=frame.layers.get(self.category,{}).get('masks',[])
            if i>len(masks):continue
            x,y,bw,bh=cv2.boundingRect(binary_mask(masks[i-1]));self.view.scene().addRect(x,y,bw,bh,pen)
        if self.gt_visible.isChecked() and self.gt is not None:
            pen=QPen(QColor('#f43f5e'),1.5);pen.setCosmetic(True)
            from PyQt5.QtGui import QPolygonF
            for mask in self.gt['masks']:
                contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
                for c in contours:
                    if len(c)>1:self.view.scene().addPolygon(QPolygonF([QPointF(float(x),float(y)) for x,y in c[:,0,:]]),pen)
    def refresh(self):
        if self.refreshing or not self.frames.currentData():return
        self.refreshing=True
        try:
            frame=self.frame;masks=frame.layers.get(self.category,{}).get('masks',[])
            self.selected=[i for i in self.selected if i<=len(masks) and np.any(masks[i-1])]
            all_rows=frame.quality_rows(self.low_conf.value())
            rows=[r for r in all_rows if r['category']==self.category]
            if self.filter.currentIndex()==1:rows=[r for r in rows if r['flags'] and r['state'] not in ('accepted','corrected','excluded')]
            elif self.filter.currentIndex()==2:rows=[r for r in rows if r['state']=='excluded']
            self.rows=rows;self.instances.blockSignals(True)
            fill_table(self.instances,rows,['instance_id','state','confidence','flags']);self.instances.blockSignals(False)
            self.region_info.setText(f'Effective area: {frame.effective_area_um2:,.3f} μm²\nCalibration: {frame.scale_factor:g} px/μm\nShape-eligible: {sum(r["include_shape"] and r["confidence"]>=frame.confidence_threshold for r in all_rows)} instances across classes\nCounts use a separate inclusion rule.')
            self.shape_rule.blockSignals(True);self.count_rule.blockSignals(True)
            self.shape_rule.setCurrentIndex(0 if frame.shape_rule=='fully_inside' else 1)
            self.count_rule.setCurrentIndex(0 if frame.count_rule=='centroid' else 1)
            self.shape_rule.blockSignals(False);self.count_rule.blockSignals(False)
            history=[{'action':('✓ ' if i<frame.cursor else '↪ ')+h['action'],'time':h['time']} for i,h in enumerate(frame.history)]
            fill_table(self.history,history,['action','time'])
            self.validation_text.setPlainText(self.validation_description())
            self.render()
        finally:self.refreshing=False
    def build_quality(self):
        page=QWidget();layout=QVBoxLayout(page);layout.addWidget(text_label('Review queue','heading'))
        self.filter=QComboBox();self.filter.addItems(['All live instances','Unresolved issues','Excluded instances']);layout.addWidget(self.filter)
        row=QHBoxLayout();row.addWidget(QLabel('Low confidence below'));self.low_conf=QDoubleSpinBox();self.low_conf.setRange(0,1);self.low_conf.setSingleStep(.05);self.low_conf.setValue(.5);row.addWidget(self.low_conf);layout.addLayout(row)
        self.instances=table(['ID','State','Confidence','Quality flags']);layout.addWidget(self.instances,1)
        row=QHBoxLayout();button('Accept',lambda:self.status_change('accepted'),row);button('Exclude',lambda:self.status_change('excluded'),row);button('Reset Review',lambda:self.status_change('unreviewed'),row);layout.addLayout(row)
        row=QHBoxLayout();button('Merge Selected',self.merge,row);button('Delete',self.delete,row);button('Change Class',self.reclassify,row);layout.addLayout(row)
        button('Export Quality CSV',self.export_quality,layout)
        layout.addWidget(text_label('Flags are review suggestions. Accepted items remain measurable; excluded instances retain masks but do not enter measurements. IDs remain stable after deletions.'))
        self.filter.currentIndexChanged.connect(self.refresh);self.low_conf.valueChanged.connect(self.refresh)
        self.instances.itemSelectionChanged.connect(self.table_selection);self.stack.addWidget(page)
    def table_selection(self):
        rows=sorted({i.row() for i in self.instances.selectedIndexes()});self.selected=[self.rows[i]['instance_id'] for i in rows]
        self.render()
        if len(self.selected)==1:
            x,y,w,h=cv2.boundingRect(binary_mask(self.selected_mask()));self.view.centerOn(x+w/2,y+h/2)
    def status_change(self,state):
        if self.selected:self.run(lambda:self.frame.set_status(self.category,self.selected,state))
    def merge(self):self.run(lambda:self.frame.merge(self.category,self.selected))
    def delete(self):
        if self.selected:self.run(lambda:self.frame.delete(self.category,self.selected))
    def reclassify(self):
        if len(self.selected)!=1:self.message('Select one instance to change class.');return
        names=[CATEGORY_NAMES[c] for c in CATEGORIES];name,ok=QInputDialog.getItem(self,'Change Class','Destination class',names,0,False)
        if ok:self.run(lambda:self.frame.reclassify(self.category,self.selected[0],CATEGORIES[names.index(name)]))
    def export_quality(self):
        path,_=QFileDialog.getSaveFileName(self,'Export Quality','quality.csv','CSV (*.csv)')
        if path:
            try:
                rows=self.frame.quality_rows(self.low_conf.value())
                with open(path,'w',newline='',encoding='utf-8-sig') as f:
                    writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['instance_id']);writer.writeheader();writer.writerows(rows)
            except OSError as error:QMessageBox.warning(self,'Export',str(error))
    def build_region(self):
        page=QWidget();layout=QVBoxLayout(page);layout.addWidget(text_label('Effective analysis region','heading'))
        layout.addWidget(text_label('Use Set ROI polygon to define the valid region; Exclude ROI polygon removes damaged or unusable areas. Original masks are never cropped.'))
        row=QHBoxLayout();button('Draw ROI',lambda:self.tool.setCurrentIndex(6),row);button('Exclude Area',lambda:self.tool.setCurrentIndex(7),row);layout.addLayout(row)
        button('Restore Full Image ROI',lambda:self.run(lambda:self.frame.set_roi(None)),layout)
        form=QFormLayout();self.shape_rule=QComboBox();self.shape_rule.addItems(['Exclude boundary-touching masks','Include any intersecting mask'])
        self.count_rule=QComboBox();self.count_rule.addItems(['Centroid inside valid region','Entire mask away from boundary'])
        form.addRow('Shape statistics',self.shape_rule);form.addRow('Count & density',self.count_rule);layout.addLayout(form)
        self.shape_rule.currentIndexChanged.connect(self.rules);self.count_rule.currentIndexChanged.connect(self.rules)
        self.region_info=text_label('');layout.addWidget(self.region_info)
        layout.addWidget(text_label('Boundary means the image edge or the one-pixel perimeter of the effective region. Density uses valid ROI area, including its boundary. Centroids use foreground pixel centers, rounded to the nearest pixel.'))
        layout.addStretch();self.stack.addWidget(page)
    def rules(self):
        self.run(lambda:self.frame.set_rules('fully_inside' if self.shape_rule.currentIndex()==0 else 'all','centroid' if self.count_rule.currentIndex()==0 else 'fully_inside'))
    def build_validation(self):
        page=QWidget();layout=QVBoxLayout(page);layout.addWidget(text_label('Segmentation validation','heading'))
        layout.addWidget(text_label('Integer TIFF / PNG labels: 0 = background, each positive integer = one instance of the selected class. COCO polygon JSON is also supported. Dimensions must match exactly.'))
        button('Import Ground Truth',self.import_gt,layout)
        row=QHBoxLayout();row.addWidget(QLabel('Matching IoU'));self.iou=QDoubleSpinBox();self.iou.setRange(.01,1);self.iou.setSingleStep(.05);self.iou.setValue(.5);row.addWidget(self.iou);layout.addLayout(row)
        self.gt_visible=QCheckBox('Show reference outlines (rose)');self.gt_visible.toggled.connect(self.render);layout.addWidget(self.gt_visible)
        self.validation_source=QComboBox();self.validation_source.addItems(['Reviewed masks · all non-excluded instances','Raw model predictions · all instances']);layout.addWidget(self.validation_source)
        self.validation_roi=QCheckBox('Apply count / ROI rule to both sets');layout.addWidget(self.validation_roi)
        self.validate_btn=button('Evaluate Selected Class',self.evaluate,layout,True)
        self.validation_text=QTextBrowser();layout.addWidget(self.validation_text,1)
        self.matches=table(['Prediction ID','Reference ID','IoU','Dice']);layout.addWidget(self.matches,1)
        self.matches.itemSelectionChanged.connect(self.match_selection)
        button('Export Validation JSON + Matches CSV',self.export_validation,layout)
        layout.addWidget(text_label('One-to-one matching maximizes matches above the threshold, then IoU. Measurement errors use matched pairs only; inspect misses and merges separately.'))
        self.stack.addWidget(page)
    def import_gt(self):
        path,_=QFileDialog.getOpenFileName(self,'Import Ground Truth','','Instance labels or COCO (*.tif *.tiff *.png *.json)')
        if not path:return
        try:
            from core.segmentation_validation import load_ground_truth
            self.gt=load_ground_truth(path,self.frame.shape,self.category,self.frame.name)
            for mask in self.gt['masks']:mask.setflags(write=False)
            self.frame.ground_truth[self.category]=self.gt;self.manager.dirty=True
            self.validation=None;self.message(f'Imported {len(self.gt["masks"])} reference instances for {CATEGORY_NAMES[self.category]}.');self.render()
        except Exception as error:QMessageBox.warning(self,'Ground Truth',str(error))
    def evaluate(self):
        if self.worker is not None:return
        if self.gt is None:self.message('Import ground truth for this image and class first.');return
        from core.review_manager import ReviewTask
        from core.analysis_policy import eligible,AnalysisContext
        from core.segmentation_validation import evaluate_instances
        frame=self.frame;layer=frame.layers.get(self.category,{})
        source=self.validation_source.currentIndex();predictions=list(layer.get('raw' if source else 'masks',[]))
        context=frame.context(self.category)
        apply_roi=self.validation_roi.isChecked();references=list(self.gt['masks'])
        empty=np.broadcast_to(np.uint8(0),frame.shape)
        for i,mask in enumerate(predictions):
            excluded=not source and layer.get('states',{}).get(str(i+1))=='excluded'
            if excluded or (apply_roi and not eligible(mask,context,i+1)[1]):predictions[i]=empty
        if apply_roi:
            reference_context=AnalysisContext(frame.shape,frame.scale_factor,frame.roi,frame.shape_rule,frame.count_rule)
            references=[mask if eligible(mask,reference_context,i+1)[1] else empty for i,mask in enumerate(references)]
        gt=self.gt;threshold=self.iou.value();identity=(self.frames.currentData(),self.category,frame.revision)
        category=self.category;scale=frame.scale_factor
        def calculate(cancelled):
            result=evaluate_instances(predictions,references,scale,threshold,gt['ids'],frame.shape,cancelled)
            result.update(image=frame.name,category=category,reference_source=gt['source'],source='raw' if source else 'reviewed',revision=identity[2],scale_factor=scale,roi_count_policy=apply_roi)
            return result
        self.worker=ReviewTask(calculate,self);self.validate_btn.setEnabled(False)
        def done(result):
            if identity[:2]!=(self.frames.currentData(),self.category) or self.manager.frames.get(identity[0]) is not frame:return
            self.validation=result;self.validation_identity=identity;frame.validation_results.append(result)
            self.manager.dirty=True;fill_table(self.matches,result['matches'],['prediction_id','reference_id','iou','dice']);self.refresh()
        self.worker.succeeded.connect(done);self.worker.failed.connect(lambda text:QMessageBox.warning(self,'Validation',text))
        def finished():
            thread=self.worker;self.worker=None;thread.deleteLater();self.validate_btn.setEnabled(True)
        self.worker.finished.connect(finished);self.worker.start()
    def validation_description(self):
        if self.validation is None:return 'Import reference instances, then evaluate. No model inference is required.'
        stale=self.validation_identity and self.validation_identity[2]!=self.frame.revision
        lines=['STALE — masks or analysis settings changed. Evaluate again.'] if stale else []
        lines += [f'{key}: {value:.5g}' if isinstance(value,(float,np.floating)) else f'{key}: {value}' for key,value in self.validation['summary'].items()]
        lines += ['Unmatched prediction IDs: '+str(self.validation['unmatched_predictions']),'Unmatched reference IDs: '+str(self.validation['unmatched_references'])]
        return '\n'.join(lines)
    def match_selection(self):
        items=self.matches.selectedItems()
        if items:
            row=items[0].data(Qt.UserRole);self.selected=[row['prediction_id']];self.render()
            masks=self.frame.layers.get(self.category,{}).get('masks',[])
            if self.selected[0]<=len(masks):
                x,y,w,h=cv2.boundingRect(binary_mask(masks[self.selected[0]-1]));self.view.centerOn(x+w/2,y+h/2)
    def export_validation(self):
        if self.validation is None:self.message('Evaluate the class first.');return
        path,_=QFileDialog.getSaveFileName(self,'Export Validation','validation.json','JSON (*.json)')
        if not path:return
        try:
            result={**self.validation,'stale':self.validation_identity[2]!=self.frame.revision}
            Path(path).write_text(json.dumps(result,indent=2,default=lambda value:value.item() if isinstance(value,np.generic) else str(value)),encoding='utf-8')
            rows=result['matches']
            with Path(path).with_suffix('.matches.csv').open('w',newline='',encoding='utf-8-sig') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['prediction_id','reference_id','iou','dice']);writer.writeheader();writer.writerows(rows)
        except Exception as error:QMessageBox.warning(self,'Export',str(error))
    def build_history(self):
        page=QWidget();layout=QVBoxLayout(page);layout.addWidget(text_label('Reversible history','heading'))
        self.history=table(['Action','UTC time']);layout.addWidget(self.history,1)
        row=QHBoxLayout();button('Undo',self.undo,row);button('Redo',self.redo,row);layout.addLayout(row)
        layout.addWidget(text_label('Project files include raw predictions, reviewed masks, review states, ROI, calibration, validation results and undo history. Model weights are referenced by path.'))
        self.stack.addWidget(page)
    def closeEvent(self,event):
        if self.worker is not None:
            self.worker.requestInterruption();self.message('Cancelling validation. Close again when it finishes.');event.ignore();return
        try:self.manager.changed.disconnect(self.refresh)
        except (TypeError,RuntimeError):pass
        super().closeEvent(event)
