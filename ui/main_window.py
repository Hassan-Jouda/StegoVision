from datetime import datetime, timezone
from pathlib import Path
import json
import os
import tempfile
from PySide6.QtCore import Qt, QSettings, Slot, QSize, QSignalBlocker
from PySide6.QtGui import QKeySequence, QIcon
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit, QComboBox, QSpinBox, QFileDialog, QMessageBox, QStackedWidget, QListWidget, QListWidgetItem, QProgressBar, QScrollArea, QStyle
from core.image_loader import load_image
from core.steganography import extract
from core.integrity_checker import checksum
from core.pixel_analyzer import histograms
from core.reports import export
from ui.widgets import Worker, Preview
from config import FILTER
from ui.dashboard import Dashboard
from ui.embed_lab import EmbedLab
from ui.extract_lab import ExtractLab
from ui.image_analysis import ImageAnalysis
from ui.comparison import Comparison
from ui.transforms import Transforms
from ui.watermarks import Watermarks
from ui.settings import Settings

NAMES = [("Overview","نظرة عامة"),("Write message","كتابة رسالة"),("Read message","قراءة رسالة"),
         ("Pixel inspector","فحص البكسلات"),("Compare files","مقارنة الملفات"),("Transform","معالجة الصورة"),
         ("Watermark","العلامة المائية"),("Preferences","التفضيلات")]


class Studio(Dashboard, EmbedLab, ExtractLab, ImageAnalysis, Comparison, Transforms, Watermarks, Settings, QMainWindow):
    def __init__(self):
        super().__init__()
        self.pref=QSettings("StegoVision","Studio")
        self.ar=self.pref.value("lang","ar")=="ar"
        self.image=self.path=self.logo=None
        self.info={}
        self.results={}
        self.worker=None
        self.logo_path=""
        self.color="#ffffff"
        self.original_comparison=None
        self.details={}
        self.text_bindings=[]
        self.combo_bindings=[]
        self.setWindowTitle("StegoVision")
        self.resize(1150,780)
        self.setAcceptDrops(True)
        self.construct()

    def t(self,en,ar):
        return ar if self.ar else en

    def label(self,layout,en,ar):
        widget=QLabel(self.t(en,ar))
        if en or ar:
            self.text_bindings.append((widget,en,ar))
        widget.setTextFormat(Qt.TextFormat.PlainText)
        widget.setWordWrap(True)
        layout.addWidget(widget)
        return widget

    def button(self,layout,en,ar,action):
        button=QPushButton(self.t(en,ar))
        self.text_bindings.append((button,en,ar))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda checked=False: action())
        layout.addWidget(button)
        return button

    def combo(self,layout,items):
        box=QComboBox()
        box.addItems([self.t(*v) for v in items])
        self.combo_bindings.append((box,items))
        layout.addWidget(box)
        return box

    def spin(self,layout,low,high,value):
        box=QSpinBox()
        box.setRange(low,high)
        box.setValue(value)
        layout.addWidget(box)
        return box

    def row(self,layout):
        row=QHBoxLayout()
        layout.addLayout(row)
        return row

    def preview(self,layout):
        view=Preview()
        layout.addWidget(view,1)
        return view

    def plain(self,layout):
        w=QTextEdit()
        w.setReadOnly(True)
        layout.addWidget(w)
        return w

    def construct(self):
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.ar else Qt.LayoutDirection.LeftToRight)
        root=QWidget()
        self.setCentralWidget(root)
        outer=QVBoxLayout(root)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(0)
        bar=QFrame()
        bar.setObjectName("topbar")
        outer.addWidget(bar)
        header=QHBoxLayout(bar)
        header.setContentsMargins(20,12,20,12)
        logo=QLabel()
        logo.setPixmap(QIcon(str(Path(__file__).resolve().parents[1]/"assets"/"studio.ico")).pixmap(34,34))
        header.addWidget(logo)
        brand=self.label(header,"StegoVision","StegoVision")
        brand.setObjectName("brand")
        self.filename=self.label(header,"Image studio","استوديو الصور")
        self.filename.setObjectName("secondary")
        header.addStretch()
        self.button(header,"العربية","English",lambda:self.set_language(not self.ar))
        self.report_button=self.button(header,"Export report","تصدير تقرير",self.report)
        self.report_button.setEnabled(False)
        opener=self.button(header,"Open image","فتح صورة",self.open_file)
        opener.setShortcut(QKeySequence.StandardKey.Open)
        opener.setObjectName("primary")
        body=self.row(outer)
        rail=QFrame()
        rail.setObjectName("rail")
        body.addWidget(rail)
        col=QVBoxLayout(rail)
        col.setContentsMargins(10,18,10,12)
        self.rail_button=self.button(col,"☰   Workspace","☰   مساحة العمل",self.collapse)
        self.nav=QListWidget()
        self.nav.setFixedWidth(176)
        self.nav.setIconSize(QSize(18,18))
        self.nav.setSpacing(2)
        col.addWidget(self.nav)
        self.stack=QStackedWidget()
        body.addWidget(self.stack,1)
        pages=[]
        for names in NAMES:
            item=QListWidgetItem(self.t(*names))
            item.setToolTip(self.t(*names))
            self.nav.addItem(item)
            page=QWidget()
            layout=QVBoxLayout(page)
            layout.setContentsMargins(22,16,22,16)
            layout.setSpacing(10)
            title=self.label(layout,*names)
            title.setObjectName("heading")
            scroll=QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            pages.append(layout)
        home,write,read,inspect,pair,lab,mark,prefs=pages
        self.build_home(home)
        self.build_write(write)
        self.build_read(read)
        self.build_inspect(inspect)
        self.build_pair(pair)
        self.build_lab(lab)
        self.build_mark(mark)
        self.build_prefs(prefs)
        self.nav.currentRowChanged.connect(self.navigate)
        self.nav.setCurrentRow(0)
        self.progress=QProgressBar()
        self.progress.setRange(0,0)
        self.progress.setMaximumWidth(120)
        self.statusBar().addPermanentWidget(self.progress)
        self.progress.hide()
        self.style_app()
        self.count()
        self.statusBar().showMessage(self.t("Ready","جاهز"))

    def set_language(self,arabic):
        old=self.ar
        self.ar=arabic
        self.pref.setValue("lang","ar" if arabic else "en")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if arabic else Qt.LayoutDirection.LeftToRight)
        for widget,en,ar in self.text_bindings:
            if widget.text()==(ar if old else en):
                widget.setText(self.t(en,ar))
        for box,items in self.combo_bindings:
            with QSignalBlocker(box):
                for i,labels in enumerate(items):
                    box.setItemText(i,self.t(*labels))
        self.language.setCurrentIndex(0 if arabic else 1)
        for i,names in enumerate(NAMES):
            item=self.nav.item(i)
            item.setText(self.t(*names) if self.nav.width()>60 else "")
            item.setToolTip(self.t(*names))
        self.message.setPlaceholderText(self.t("Enter your message…","اكتب رسالتك هنا…"))
        self.file_label.setText(self.t("No file attached","لم يتم إرفاق ملف") if not self.attachment_path else Path(self.attachment_path).name)
        self.attach_button.setText(self.t("Attach a file…","إرفاق ملف…"))
        self.encode_button.setText(self.t("Embed, verify and save PNG","تضمين النص والتحقق منه وحفظ PNG"))
        self.save_attachment.setText(self.t("Extract attached file…","استخراج الملف المرفق…"))
        self.open_attachment_button.setText(self.t("Open extracted file…","فتح الملف المستخرج…"))
        if self.image:
            self.describe_source()
        if "extraction" in self.details:
            self.show_message((self.decoded.toPlainText(),self.details["extraction"]["mode"]) if self.details["extraction"]["CRC32_verified"] else None)
        self.refresh_delivery_status()
        if "comparison" in self.details:
            self.describe_comparison()
        if "transform" in self.details:
            self.describe_transform()
        self.count()
        self.statusBar().showMessage(self.t("Ready","جاهز"))

    def collapse(self):
        small=self.nav.width()>60
        self.nav.setFixedWidth(48 if small else 175)
        self.rail_button.setText("☰" if small else self.t("☰   Workspace","☰   مساحة العمل"))
        for i,names in enumerate(NAMES):
            self.nav.item(i).setText("" if small else self.t(*names))


    def navigate(self,i):
        self.stack.setCurrentIndex(i)
        if self.image and i in (0,2,3,5,6):
            if i==3:
                self.inspect_view()
            elif i==6:
                self.update_mark()
            else:
                {0:self.homeview,2:self.readview,5:self.labsource}[i].show_image(self.image)

    def error(self,msg):
        QMessageBox.warning(self,"StegoVision",str(msg))

    def ready(self):
        if self.image is None:
            self.error(self.t("Open an image first.","افتح صورة أولًا."))
            return False
        return True

    def work(self,title,fn,done):
        if self.worker:
            return
        self.centralWidget().setEnabled(False)
        self.progress.show()
        self.statusBar().showMessage(title)
        self.completed_action=done
        self.worker=Worker(fn,self)
        self.worker.done.connect(self.show_completed)
        self.worker.failed.connect(self.error)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    @Slot(object)
    def show_completed(self,result):
        self.completed_action(result)

    @Slot()
    def finish(self):
        self.worker.deleteLater()
        self.worker=None
        self.completed_action=None
        self.progress.hide()
        self.centralWidget().setEnabled(True)
        self.statusBar().showMessage(self.t("Ready","جاهز"))

    def closeEvent(self,event):
        if self.worker:
            event.ignore()
        else:
            super().closeEvent(event)

    def dragEnterEvent(self,event):
        if not self.worker and event.mimeData().hasUrls() and event.mimeData().urls()[0].isLocalFile():
            event.acceptProposedAction()

    def dropEvent(self,event):
        if not self.worker:
            self.open_file(event.mimeData().urls()[0].toLocalFile())

    def open_file(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Open image","فتح صورة"),"",FILTER)[0]
        if path:
            self.work(self.t("Opening image…","جارٍ فتح الصورة…"),lambda:self.source_data(path),self.loaded)

    def source_data(self,path):
        image,info=load_image(path)
        info.update(SHA256=checksum(path),entropy_L=image.convert("L").entropy())
        return image,info,histograms(image),path


    def loaded(self,data):
        self.image,self.info,self.hist,self.path=data
        self.welcome.hide()
        self.sample_again.show()
        self.homeview.show()
        self.props.show()
        self.results.clear()
        self.report_button.setEnabled(True)
        self.check_received.setEnabled(False)
        self.save_text.setEnabled(False)
        self.copy_text.setEnabled(False)
        self.delivery_status.clear()
        self.open_saved.setEnabled(False)
        self.file_payload=self.file_name=None
        self.file_label.setText(self.t("No file attached","لم يتم إرفاق ملف"))
        self.attachment_path=None
        self.details.clear()
        self.original_comparison=None
        for v in (self.embview,self.labview,self.left,self.right,self.markview,self.readview,self.insview,self.homeview,self.labsource):
            v.scene().clear()
        for w in (self.decoded,self.read_status,self.labtext,self.pairtext,self.pixel_change,self.pixel_label):
            w.clear()
        self.file_payload=self.file_name=None
        self.save_attachment.setEnabled(False)
        self.save_text.setEnabled(False)
        self.copy_text.setEnabled(False)
        self.pairfig.clear()
        self.pairchart.draw_idle()
        self.filename.setText(self.info["name"])
        self.describe_source()
        self.draw_hist(self.figure,self.chart,self.hist)
        self.navigate(self.nav.currentRow())
        self.count()

    def destination(self,stem,suffix):
        path=QFileDialog.getSaveFileName(self,self.t("Save","حفظ"),str(Path(self.directory())/(stem+"."+suffix)),
               suffix.upper()+" (*."+suffix+")")[0]
        if path and Path(path).suffix.lower() not in ({".jpg",".jpeg"} if suffix=="jpg" else {"."+suffix}):
            self.error(self.t("Choose a filename ending in ", "اختر اسم ملف ينتهي بـ " )+"."+suffix)
            return ""
        return path

    def write_image(self,path,image,fmt,quality,verify=None):
        # Verify the actual serialized file before replacing the destination.
        fd,tmp=tempfile.mkstemp(dir=Path(path).parent,suffix=".tmp")
        os.close(fd)
        try:
            image.save(tmp,format=fmt,quality=quality)
            if verify is not None:
                reopened,_=load_image(tmp)
                if extract(reopened)[0]!=verify:
                    raise ValueError("Saved message verification failed")
            os.replace(tmp,path)
        finally:
            Path(tmp).unlink(missing_ok=True)

    def save_result(self,kind):
        if kind=="watermark":
            self.timer.stop()
            self.update_mark()
        if kind not in self.results:
            self.error(self.t("Create a result first.","أنشئ النتيجة أولًا."))
            return
        fmt="JPEG" if int(self.pref.value("jpeg",0)) else "PNG"
        quality=int(self.pref.value("quality",85))
        image=self.results[kind]
        if kind=="transform":
            params=self.details[kind]
            if params["operation"] in ("JPEG","PNG"):
                fmt=params["operation"]
                if fmt=="JPEG":
                    quality=params["value"]
                    image=self.image
        path=self.destination(kind,"jpg" if fmt=="JPEG" else "png")
        if path:
            self.work(self.t("Saving","جارٍ الحفظ"),lambda:self.write_image(path,image,fmt,quality),lambda _:None)

    def report(self):
        if not self.ready():
            return
        path,selected=QFileDialog.getSaveFileName(self,self.t("Export report","تصدير التقرير"),str(Path(self.directory())/"analysis"),
                                                  "JSON (*.json);;CSV (*.csv);;HTML (*.html)")
        if path:
            if not Path(path).suffix:
                path+="."+selected.split()[0].lower()
                if Path(path).exists() and QMessageBox.question(self,"StegoVision",self.t("Replace existing report?","استبدال التقرير الموجود؟"))!=QMessageBox.StandardButton.Yes:
                    return
            try:
                export(path,dict(timestamp=datetime.now(timezone.utc).isoformat(),image=self.info,operations=self.details,histograms=self.hist))
            except Exception as e:
                self.error(e)
