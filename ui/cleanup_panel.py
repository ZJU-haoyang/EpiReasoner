"""Optional cleanup controls and a read-only before/after preview."""
from pathlib import Path
import cv2
import numpy as np
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QImage,QPixmap,QPainter,QPen,QPolygonF
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QGridLayout, QDoubleSpinBox, QHeaderView, QAbstractItemView, QSplitter, QStyle, QStyleOptionSpinBox
from ui.localized_widgets import QWidget, QDialog, QPushButton, QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox
from ui.controls import NoWheelComboBox as QComboBox
from ui.phenotype_styles import STUDIO_STYLE,card,text_label
from ui.evidence_viewer import ImageView
from core.mask_cleanup import CleanupPolicy,binary_mask
from core.prediction_palette import CATEGORY_RGB

NAMES={'stoma':'Stomata','pavement-cell':'Pavement Cells','area':'Apertures'}


class CleanupSpinBox(QDoubleSpinBox):
    def wheelEvent(self,event):
        event.ignore()

    def paintEvent(self,event):
        super().paintEvent(event)
        option=QStyleOptionSpinBox()
        self.initStyleOption(option)
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(self.palette().buttonText().color(),1.3))
        for control,direction in [(QStyle.SC_SpinBoxUp,-1),(QStyle.SC_SpinBoxDown,1)]:
            rect=self.style().subControlRect(QStyle.CC_SpinBox,option,control,self)
            center=rect.center()
            painter.drawPolyline(QPolygonF([QPointF(center.x()-3,center.y()-direction),
                QPointF(center.x(),center.y()+direction*2),QPointF(center.x()+3,center.y()-direction)]))


def create_cleanup_panel(parent):
    panel=QWidget()
    panel.setObjectName('maskCleanupPanel')
    panel.setStyleSheet(STUDIO_STYLE)
    layout=QVBoxLayout(panel)
    layout.setContentsMargins(12,12,12,12)
    group=card()
    layout.addWidget(group)
    outer=QVBoxLayout(group)
    outer.setContentsMargins(10,6,10,6)
    parent.cleanup_expand_btn=QPushButton('Mask Cleanup  ▸')
    parent.cleanup_expand_btn.setCheckable(True)
    parent.cleanup_expand_btn.setProperty('role','secondary')
    outer.addWidget(parent.cleanup_expand_btn)
    details=QWidget()
    details.hide()
    outer.addWidget(details)
    parent.cleanup_expand_btn.toggled.connect(details.setVisible)
    parent.cleanup_expand_btn.toggled.connect(lambda checked: parent.cleanup_expand_btn.setText('Mask Cleanup  ▾' if checked else 'Mask Cleanup  ▸'))
    content=QVBoxLayout(details)
    content.setContentsMargins(14,12,14,12)
    content.setSpacing(8)
    content.addWidget(text_label('Remove small disconnected fragments. Ambiguous cells are kept for review.'))
    content.addWidget(text_label('Source','field'))
    parent.cleanup_scope_combo=QComboBox()
    for name,scope in [('Current Image','current'),('Batch Folder','batch'),('Merged FOV','fov')]:
        parent.cleanup_scope_combo.addItem(name,scope)
    content.addWidget(parent.cleanup_scope_combo)
    grid=QGridLayout()
    grid.addWidget(text_label('Class profile','field'),0,0,1,2)
    profile=QComboBox()
    for category in ('pavement-cell','stoma','area'):
        profile.addItem(NAMES[category],category)
    grid.addWidget(profile,1,0,1,2)
    main=CleanupSpinBox(); main.setRange(95,100); main.setDecimals(1); main.setSuffix(' %')
    fragment=CleanupSpinBox(); fragment.setRange(.01,5); fragment.setDecimals(2); fragment.setSingleStep(.1); fragment.setSuffix(' %')
    main.setToolTip('Minimum fraction of the entire instance occupied by its largest connected component.')
    fragment.setToolTip('Every other component must be strictly smaller than this fraction of the main component.')
    grid.addWidget(text_label('Minimum main area','field'),2,0)
    grid.addWidget(text_label('Maximum fragment','field'),2,1)
    grid.addWidget(main,3,0); grid.addWidget(fragment,3,1)
    def load_profile():
        policy=parent.cleanup_manager.policies[profile.currentData()]
        main.blockSignals(True); fragment.blockSignals(True)
        main.setValue(policy.dominant_fraction*100); fragment.setValue(policy.fragment_fraction*100)
        main.blockSignals(False); fragment.blockSignals(False)
    def save_profile():
        parent.cleanup_manager.policies[profile.currentData()]=CleanupPolicy(main.value()/100,fragment.value()/100)
    profile.currentIndexChanged.connect(load_profile)
    main.valueChanged.connect(save_profile); fragment.valueChanged.connect(save_profile)
    load_profile()
    content.addLayout(grid)
    content.addWidget(text_label('Profiles are saved per class. Cleanup checks all available classes.'))
    buttons=QHBoxLayout()
    parent.cleanup_preview_btn=QPushButton('Preview cleanup')
    parent.cleanup_preview_btn.setProperty('role','primary')
    parent.cleanup_preview_btn.clicked.connect(lambda: parent.cleanup_manager.start())
    parent.cleanup_restore_btn=QPushButton('Restore original')
    parent.cleanup_restore_btn.setProperty('role','secondary')
    parent.cleanup_restore_btn.clicked.connect(lambda: parent.cleanup_manager.start(True))
    buttons.addWidget(parent.cleanup_preview_btn); buttons.addWidget(parent.cleanup_restore_btn)
    content.addLayout(buttons)
    parent.cleanup_status=text_label('Optional. Apply after each new prediction. No hole filling or contour smoothing.','status')
    content.addWidget(parent.cleanup_status)
    return panel


class CleanupPreviewDialog(QDialog):
    def __init__(self,manager,plan,parent):
        super().__init__(parent)
        self.manager,self.plan=manager,plan
        self.applied=False
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle('Mask Cleanup — Preview and Review')
        self.resize(1220,850)
        self.setStyleSheet(STUDIO_STYLE)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(16,14,16,14)
        header=card('hero'); heading=QVBoxLayout(header)
        heading.addWidget(text_label('Mask cleanup preview','title'))
        cleaned=sum(row['status']=='cleaned' for row in plan.rows)
        review=sum(row['status'] in ('review','empty') for row in plan.rows)
        self.summary=text_label(f'{len(plan.rows)} instances · {cleaned} can be cleaned · {review} need review. Predictions are unchanged until Apply.')
        heading.addWidget(self.summary)
        layout.addWidget(header)
        filters=QHBoxLayout()
        filters.addWidget(text_label('Show','field',False))
        self.filter=QComboBox()
        for title,value in [('All instances','all'),('Proposed changes','cleaned'),('Needs review','review')]:
            self.filter.addItem(title,value)
        filters.addWidget(self.filter)
        filters.addWidget(text_label('Instance IDs remain unchanged. Review cases are never automatically removed.'),1)
        layout.addLayout(filters)
        splitter=QSplitter(Qt.Vertical)
        self.table=QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(['Image','Class','Instance ID','Status','Components','Removed pixels','Main area (%)'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        splitter.addWidget(self.table)
        images=QSplitter(Qt.Horizontal)
        images.setChildrenCollapsible(False)
        self.views=[]
        for title in ['Original prediction','Cleanup candidate']:
            frame=card('imageCard'); column=QVBoxLayout(frame)
            column.addWidget(text_label(title,'heading'))
            view=ImageView(); column.addWidget(view,1)
            self.views.append(view); images.addWidget(frame)
        splitter.addWidget(images)
        splitter.setSizes([200,400])
        layout.addWidget(splitter,1)
        self.note=text_label('Select an instance. Magenta marks removed pixels on the candidate. Wheel to zoom; drag to pan.')
        layout.addWidget(self.note)
        actions=QHBoxLayout()
        fit=QPushButton('Fit both'); fit.clicked.connect(self.fit_views); actions.addWidget(fit)
        export=QPushButton('Export cleanup report'); export.clicked.connect(self.export_report); actions.addWidget(export)
        actions.addStretch()
        self.apply_button=QPushButton('Apply cleanup'); self.apply_button.setProperty('role','primary')
        self.apply_button.clicked.connect(self.apply)
        actions.addWidget(self.apply_button)
        close=QPushButton('Close'); close.clicked.connect(self.close); actions.addWidget(close)
        layout.addLayout(actions)
        self.filter.currentIndexChanged.connect(self.populate)
        self.table.currentCellChanged.connect(self.show_instance)
        self.populate()

    def populate(self):
        mode=self.filter.currentData()
        self.indices=[i for i,row in enumerate(self.plan.rows) if mode=='all' or
                      row['status']==mode or (mode=='review' and row['status']=='empty')]
        self.table.setRowCount(len(self.indices))
        for visible,index in enumerate(self.indices):
            row=self.plan.rows[index]
            values=[Path(row['image']).name,NAMES.get(row['category'],row['category']),row['instance_id'],
                    row['status'].title(),row['components'],row['removed_pixels'],f"{row['main_fraction']*100:.2f}"]
            for column,value in enumerate(values):
                item=QTableWidgetItem(str(value)); item.setToolTip(row['reason'])
                self.table.setItem(visible,column,item)
        if self.indices:
            self.table.selectRow(0)
            self.show_instance(0)
        else:
            for view in self.views: view.scene().clear()
            self.note.setText('No instances in this filter.')

    def show_instance(self,row,*args):
        if row<0 or row>=len(self.indices): return
        index=self.indices[row]
        raw,clean=self.plan.samples[index]
        before,after=binary_mask(raw),binary_mask(clean)
        x,y,w,h=cv2.boundingRect(before)
        if not w or not h: x,y,w,h=0,0,before.shape[1],before.shape[0]
        x0,y0=max(0,x-12),max(0,y-12)
        x1,y1=min(before.shape[1],x+w+12),min(before.shape[0],y+h+12)
        info=self.plan.rows[index]
        color=CATEGORY_RGB.get(info['category'],(139,117,200))
        for view,mask in zip(self.views,[before,after]):
            canvas=np.full((y1-y0,x1-x0,3),255,np.uint8)
            canvas[mask[y0:y1,x0:x1]>0]=color
            if view is self.views[1]:
                removed=(before[y0:y1,x0:x1]>0)&(after[y0:y1,x0:x1]==0)
                canvas[removed]=(220,40,130)
            qimage=QImage(canvas.data,canvas.shape[1],canvas.shape[0],canvas.strides[0],QImage.Format_RGB888).copy()
            view.scene().clear()
            view.scene().addPixmap(QPixmap.fromImage(qimage))
            view.scene().setSceneRect(0,0,canvas.shape[1],canvas.shape[0])
        self.note.setText(info['reason']+' Magenta = proposed removal; main contour and holes are preserved.')
        QTimer.singleShot(0,self.fit_views)

    def fit_views(self):
        for view in self.views: view.fit()

    def apply(self):
        try:
            self.manager.apply(self.plan)
        except Exception as error:
            QMessageBox.warning(self,'Cleanup Not Applied',str(error))
            return
        self.apply_button.setEnabled(False)
        self.applied=True
        self.summary.setText('Cleanup applied. Review instances were retained. Run phenotype evidence analysis again.')

    def export_report(self):
        path,_=QFileDialog.getSaveFileName(self,'Export Cleanup Report','mask_cleanup_report.csv','CSV Files (*.csv)')
        if path:
            try:
                from core.cleanup_manager import write_cleanup_audit
                write_cleanup_audit(path,[dict(row,report_stage='applied' if self.applied else 'preview') for row in self.plan.rows])
            except OSError as error:
                QMessageBox.warning(self,'Export Failed',str(error))
