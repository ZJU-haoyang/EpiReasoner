"""Display-only interface localization. Analysis identifiers and saved data stay stable."""
import re
import weakref
from PyQt5.QtCore import QObject,pyqtSignal,QSettings,QTranslator,QCoreApplication
from PyQt5.QtWidgets import QApplication
from core.translations_zh import TEXT,PHRASES

LANGUAGES=('en','zh_CN')
_phrase_pattern=None
_protected=re.compile(r'</?[A-Za-z][^>]*>|\b[A-Za-z]:[\\/][^\r\n<>]*|(?<![\w])[^\s<>"\']*\.(?:png|jpe?g|tiff?|bmp|json|csv|xlsx?|pdf|pt|pth|bin|epireasoner)\b',re.I)


def translate(text,language=None):
    """Translate known interface prose while preserving paths, numbers and markup."""
    if text is None:return ''
    text=str(text)
    if language is None:
        app=QApplication.instance();manager=getattr(app,'_epireasoner_language',None) if app else None
        language=manager.language if manager else 'en'
    if language!='zh_CN' or not text:return text
    if text in TEXT:return TEXT[text]
    global _phrase_pattern
    if _phrase_pattern is None:
        keys=sorted(set(TEXT)|set(PHRASES),key=len,reverse=True)
        _phrase_pattern=re.compile(r'(?<![A-Za-z0-9_])(?:'+'|'.join(re.escape(k) for k in keys if k)+r')(?![A-Za-z0-9_])')
    def prose(value):return _phrase_pattern.sub(lambda m:TEXT.get(m[0],PHRASES.get(m[0],m[0])),value)
    parts=[];position=0
    for match in _protected.finditer(text):
        parts.append(prose(text[position:match.start()]));parts.append(match[0]);position=match.end()
    parts.append(prose(text[position:]))
    return ''.join(parts)


class QtChineseTranslator(QTranslator):
    """Translate Qt's native dialog and editing controls without shipping a QM file."""
    def isEmpty(self):return False
    def translate(self,context,source,disambiguation=None,n=-1):
        if context.startswith(('QPlatformTheme','QDialogButtonBox','QMessageBox','QFileDialog','QFileSystemModel','QLineEdit','QTextControl','QAbstractSpinBox','QWidgetTextControl')):
            clean=source.replace('&','')
            return TEXT.get(source,TEXT.get(clean,''))
        return ''


class LanguageManager(QObject):
    changed=pyqtSignal(str)
    def __init__(self,app,settings=None):
        super().__init__(app)
        self.settings=settings if settings is not None else QSettings('EpiReasoner','EpiReasoner')
        self.language='en';self.bindings={};self.qt_translator=QtChineseTranslator(self)
        self.set_language(str(self.settings.value('ui/language','en')),persist=False)
    def configure(self,settings):
        if self.settings is settings:return
        self.settings=settings;self.set_language(str(settings.value('ui/language','en')),persist=False)
    def register(self,binding):
        key=id(binding)
        self.bindings[key]=weakref.ref(binding,lambda _ref:self.bindings.pop(key,None))
        binding._retranslate()
    def set_language(self,language,persist=True):
        if language not in LANGUAGES:language='en'
        previous=self.language;self.language=language
        if persist:
            self.settings.setValue('ui/language',language);self.settings.sync()
        if previous==language:return
        app=QApplication.instance()
        if language=='zh_CN':app.installTranslator(self.qt_translator)
        else:app.removeTranslator(self.qt_translator)
        for key,reference in list(self.bindings.items()):
            binding=reference()
            if binding is None:self.bindings.pop(key,None);continue
            try:binding._retranslate()
            except RuntimeError:self.bindings.pop(key,None)
        self.changed.emit(language)
    def toggle(self):self.set_language('zh_CN' if self.language=='en' else 'en')


def language_manager(settings=None):
    app=QApplication.instance()
    if app is None:raise RuntimeError('Create QApplication before using interface localization.')
    manager=getattr(app,'_epireasoner_language',None)
    if manager is None:
        manager=LanguageManager(app,settings);app._epireasoner_language=manager
    elif settings is not None:manager.configure(settings)
    return manager
