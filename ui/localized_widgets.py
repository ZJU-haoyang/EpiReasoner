"""Qt adapters retaining English source text separately from translated display text.

Only interface widgets opt in through imports; user inputs, filenames, model
prompts, item data and analysis/export objects are never translated.
"""
from PyQt5 import QtWidgets as Qt
from PyQt5.QtCore import Qt as QtCore,QSignalBlocker,QTimer
from PyQt5.QtGui import QIcon
from core.i18n import language_manager,translate


class _Properties:
    _text_properties={}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        properties={**self._text_properties,'toolTip':('toolTip','setToolTip'),'statusTip':('statusTip','setStatusTip'),
                    'windowTitle':('windowTitle','setWindowTitle'),'placeholderText':('placeholderText','setPlaceholderText')}
        self._i18n_sources={};self._i18n_setters={}
        for name,(getter,setter) in properties.items():
            if hasattr(self._qt_type,getter) and hasattr(self._qt_type,setter):
                value=getattr(self._qt_type,getter)(self)
                self._i18n_sources[name]=value;self._i18n_setters[name]=setter
        language_manager().register(self)
    def _remember(self,name,text):
        if not hasattr(self,'_i18n_sources'):self._i18n_sources={};self._i18n_setters={}
        text='' if text is None else str(text)
        self._i18n_sources[name]=text;self._i18n_setters[name]='set'+name[0].upper()+name[1:]
        getattr(self._qt_type,self._i18n_setters[name])(self,translate(text))
    def _retranslate(self):
        for name,text in self._i18n_sources.items():
            getattr(self._qt_type,self._i18n_setters[name])(self,translate(text))
    def setText(self,text):self._remember('text',text)
    def setTitle(self,text):self._remember('title',text)
    def setToolTip(self,text):self._remember('toolTip',text)
    def setStatusTip(self,text):self._remember('statusTip',text)
    def setWindowTitle(self,text):self._remember('windowTitle',text)
    def setPlaceholderText(self,text):self._remember('placeholderText',text)


class QWidget(_Properties,Qt.QWidget):_qt_type=Qt.QWidget
class QMainWindow(_Properties,Qt.QMainWindow):_qt_type=Qt.QMainWindow
class QDialog(_Properties,Qt.QDialog):_qt_type=Qt.QDialog
class QLabel(_Properties,Qt.QLabel):
    _qt_type=Qt.QLabel;_text_properties={'text':('text','setText')}
class QPushButton(_Properties,Qt.QPushButton):
    _qt_type=Qt.QPushButton;_text_properties={'text':('text','setText')}
class QCheckBox(_Properties,Qt.QCheckBox):
    _qt_type=Qt.QCheckBox;_text_properties={'text':('text','setText')}
class QRadioButton(_Properties,Qt.QRadioButton):
    _qt_type=Qt.QRadioButton;_text_properties={'text':('text','setText')}
class QToolButton(_Properties,Qt.QToolButton):
    _qt_type=Qt.QToolButton;_text_properties={'text':('text','setText')}
class QGroupBox(_Properties,Qt.QGroupBox):
    _qt_type=Qt.QGroupBox;_text_properties={'title':('title','setTitle')}
class QLineEdit(_Properties,Qt.QLineEdit):
    _qt_type=Qt.QLineEdit
    def setText(self,text):Qt.QLineEdit.setText(self,text)  # User/model/path values.


class _Document:
    def _content_enabled(self):return self.isReadOnly() and not self.property('i18n_skip_content')
    def _set_document(self,method,text):
        if self._content_enabled():self._i18n_document=(method,str(text));text=translate(text)
        else:self._i18n_document=None
        getattr(self._qt_type,method)(self,text)
    def setText(self,text):self._set_document('setText',text)
    def setHtml(self,text):self._set_document('setHtml',text)
    def setPlainText(self,text):self._set_document('setPlainText',text)
    def clear(self):self._i18n_document=None;self._qt_type.clear(self)
    def _retranslate(self):
        super()._retranslate()
        source=getattr(self,'_i18n_document',None)
        if source and self._content_enabled():
            position=self.verticalScrollBar().value()
            getattr(self._qt_type,source[0])(self,translate(source[1]))
            self.verticalScrollBar().setValue(position)
class QTextEdit(_Document,_Properties,Qt.QTextEdit):_qt_type=Qt.QTextEdit
class QTextBrowser(_Document,_Properties,Qt.QTextBrowser):_qt_type=Qt.QTextBrowser


SOURCE_ROLE=QtCore.UserRole+137
class QComboBox(_Properties,Qt.QComboBox):
    _qt_type=Qt.QComboBox
    def addItem(self,*args):
        index=self.count();Qt.QComboBox.addItem(self,*args)
        text=args[1] if isinstance(args[0],QIcon) else args[0]
        self.setItemData(index,str(text),SOURCE_ROLE)
        Qt.QComboBox.setItemText(self,index,translate(text))
    def addItems(self,items):
        for item in items:self.addItem(item)
    def insertItem(self,index,*args):
        index=max(0,min(index,self.count()));Qt.QComboBox.insertItem(self,index,*args)
        text=args[1] if isinstance(args[0],QIcon) else args[0]
        self.setItemData(index,str(text),SOURCE_ROLE);Qt.QComboBox.setItemText(self,index,translate(text))
    def insertItems(self,index,items):
        for offset,item in enumerate(items):self.insertItem(index+offset,item)
    def setItemText(self,index,text):
        self.setItemData(index,str(text),SOURCE_ROLE);Qt.QComboBox.setItemText(self,index,translate(text))
    def sourceItemText(self,index):
        value=self.itemData(index,SOURCE_ROLE)
        return str(value) if value is not None else Qt.QComboBox.itemText(self,index)
    def sourceCurrentText(self):return self.sourceItemText(self.currentIndex())
    def findText(self,text,*args):
        for index in range(self.count()):
            if self.sourceItemText(index)==text:return index
        return Qt.QComboBox.findText(self,translate(text),*args)
    def _retranslate(self):
        blocker=QSignalBlocker(self)
        super()._retranslate()
        for i in range(self.count()):Qt.QComboBox.setItemText(self,i,translate(self.sourceItemText(i)))
        del blocker


class QTabWidget(_Properties,Qt.QTabWidget):
    _qt_type=Qt.QTabWidget
    def addTab(self,widget,*args):
        result=Qt.QTabWidget.addTab(self,widget,*args);self.setTabText(result,args[-1]);return result
    def insertTab(self,index,widget,*args):
        result=Qt.QTabWidget.insertTab(self,index,widget,*args);self.setTabText(result,args[-1]);return result
    def setTabText(self,index,text):
        widget=self.widget(index)
        if widget is not None:widget.setProperty('_i18n_tab_source',str(text))
        Qt.QTabWidget.setTabText(self,index,translate(text))
    def _retranslate(self):
        blocker=QSignalBlocker(self);super()._retranslate()
        for i in range(self.count()):
            source=self.widget(i).property('_i18n_tab_source')
            if source is not None:Qt.QTabWidget.setTabText(self,i,translate(source))
        del blocker


class QTableWidgetItem(_Properties,Qt.QTableWidgetItem):
    _qt_type=Qt.QTableWidgetItem;_text_properties={'text':('text','setText')}
class QTableWidget(_Properties,Qt.QTableWidget):
    _qt_type=Qt.QTableWidget
    def _retranslate(self):
        super()._retranslate()
        # Item/header bindings may be refreshed after their table. Size once all
        # display strings have changed so CJK headers do not inherit narrow EN widths.
        import weakref
        reference=weakref.ref(self)
        def fit_columns():
            widget=reference()
            if widget is not None:
                try:widget.resizeColumnsToContents()
                except RuntimeError:pass
        QTimer.singleShot(0,fit_columns)
    def setHorizontalHeaderLabels(self,labels):
        for index,label in enumerate(labels):
            if index<self.columnCount():self.setHorizontalHeaderItem(index,QTableWidgetItem(label))
    def setVerticalHeaderLabels(self,labels):
        for index,label in enumerate(labels):
            if index<self.rowCount():self.setVerticalHeaderItem(index,QTableWidgetItem(label))


class QProgressDialog(_Properties,Qt.QProgressDialog):
    _qt_type=Qt.QProgressDialog;_text_properties={'labelText':('labelText','setLabelText')}
    def __init__(self,*args,**kwargs):
        self._cancel_source=args[1] if len(args)>1 and isinstance(args[0],str) else None
        self._cancel_removed=self._cancel_source is None
        super().__init__(*args,**kwargs)
    def setLabelText(self,text):self._remember('labelText',text)
    def setCancelButtonText(self,text):
        self._cancel_source=text;self._cancel_removed=text is None
        if text is not None:Qt.QProgressDialog.setCancelButtonText(self,translate(text))
    def setCancelButton(self,button):
        self._cancel_removed=button is None;Qt.QProgressDialog.setCancelButton(self,button)
    def _retranslate(self):
        super()._retranslate()
        if not self._cancel_removed and self._cancel_source is not None:Qt.QProgressDialog.setCancelButtonText(self,translate(self._cancel_source))


class QAction(_Properties,Qt.QAction):
    _qt_type=Qt.QAction;_text_properties={'text':('text','setText')}
class QMenu(_Properties,Qt.QMenu):
    _qt_type=Qt.QMenu;_text_properties={'title':('title','setTitle')}
    def addAction(self,*args):
        if args and isinstance(args[0],str):
            action=QAction(args[0],self)
            if len(args)>1 and callable(args[1]):action.triggered.connect(args[1])
            Qt.QMenu.addAction(self,action);return action
        return Qt.QMenu.addAction(self,*args)
class QMenuBar(_Properties,Qt.QMenuBar):
    _qt_type=Qt.QMenuBar
    def addMenu(self,*args):
        if len(args)==1 and isinstance(args[0],str):
            menu=QMenu(args[0],self);Qt.QMenuBar.addMenu(self,menu);return menu
        return Qt.QMenuBar.addMenu(self,*args)


class QMessageBox(_Properties,Qt.QMessageBox):
    _qt_type=Qt.QMessageBox;_text_properties={'text':('text','setText'),'informativeText':('informativeText','setInformativeText')}
    def setInformativeText(self,text):self._remember('informativeText',text)
    def addButton(self,*args):
        if len(args)==2 and isinstance(args[0],str):
            button=QPushButton(args[0],self);Qt.QMessageBox.addButton(self,button,args[1]);return button
        return Qt.QMessageBox.addButton(self,*args)
    @staticmethod
    def information(parent,title,text,*args,**kwargs):return Qt.QMessageBox.information(parent,translate(title),translate(text),*args,**kwargs)
    @staticmethod
    def warning(parent,title,text,*args,**kwargs):return Qt.QMessageBox.warning(parent,translate(title),translate(text),*args,**kwargs)
    @staticmethod
    def critical(parent,title,text,*args,**kwargs):return Qt.QMessageBox.critical(parent,translate(title),translate(text),*args,**kwargs)
    @staticmethod
    def question(parent,title,text,*args,**kwargs):return Qt.QMessageBox.question(parent,translate(title),translate(text),*args,**kwargs)


class QFileDialog(Qt.QFileDialog):
    @staticmethod
    def getOpenFileName(parent=None,caption='',directory='',filter='',*args,**kwargs):
        path,selected=Qt.QFileDialog.getOpenFileName(parent,translate(caption),directory,translate(filter),*args,**kwargs)
        return path,filter if selected==translate(filter) else selected
    @staticmethod
    def getOpenFileNames(parent=None,caption='',directory='',filter='',*args,**kwargs):
        paths,selected=Qt.QFileDialog.getOpenFileNames(parent,translate(caption),directory,translate(filter),*args,**kwargs)
        return paths,filter if selected==translate(filter) else selected
    @staticmethod
    def getSaveFileName(parent=None,caption='',directory='',filter='',*args,**kwargs):
        path,selected=Qt.QFileDialog.getSaveFileName(parent,translate(caption),directory,translate(filter),*args,**kwargs)
        return path,filter if selected==translate(filter) else selected
    @staticmethod
    def getExistingDirectory(parent=None,caption='',directory='',*args,**kwargs):
        return Qt.QFileDialog.getExistingDirectory(parent,translate(caption),directory,*args,**kwargs)


class QInputDialog(Qt.QInputDialog):
    @staticmethod
    def getDouble(parent,title,label,*args,**kwargs):return Qt.QInputDialog.getDouble(parent,translate(title),translate(label),*args,**kwargs)
    @staticmethod
    def getInt(parent,title,label,*args,**kwargs):return Qt.QInputDialog.getInt(parent,translate(title),translate(label),*args,**kwargs)
    @staticmethod
    def getText(parent,title,label,*args,**kwargs):return Qt.QInputDialog.getText(parent,translate(title),translate(label),*args,**kwargs)
    @staticmethod
    def getItem(parent,title,label,items,*args,**kwargs):
        display=[translate(item) for item in items]
        value,accepted=Qt.QInputDialog.getItem(parent,translate(title),translate(label),display,*args,**kwargs)
        return (items[display.index(value)] if value in display else value),accepted
