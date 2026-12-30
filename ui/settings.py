from pathlib import Path
from PySide6.QtWidgets import QFileDialog
from ui.nav_icons import navigation_icons


class Settings:
    def build_prefs(self,prefs):
        self.label(prefs,"Language","اللغة")
        self.language=self.combo(prefs,[("العربية","العربية"),("English","English")])
        self.language.setCurrentIndex(0 if self.ar else 1)
        self.label(prefs,"Appearance","المظهر")
        self.theme=self.combo(prefs,[("Dark","داكن"),("Light","فاتح")])
        self.theme.setCurrentIndex(int(self.pref.value("light",0)))
        self.label(prefs,"Default format","صيغة التصدير الافتراضية")
        self.fmt=self.combo(prefs,[("PNG","PNG"),("JPEG","JPEG")])
        self.fmt.setCurrentIndex(int(self.pref.value("jpeg",0)))
        self.label(prefs,"JPEG quality","جودة JPEG")
        self.quality=self.spin(prefs,1,100,int(self.pref.value("quality",85)))
        self.dirlabel=self.label(prefs,"","")
        self.dirlabel.setText(self.directory())
        self.button(prefs,"Choose export folder","اختيار مجلد التصدير",self.choose_dir)
        self.button(prefs,"Apply preferences","تطبيق التفضيلات",self.preferences)
        self.button(prefs,"Reset preferences","استعادة الإعدادات الافتراضية",self.reset_preferences)
        self.label(prefs,"StegoVision 1.2 · Offline image processing and analysis","StegoVision 1.2 · معالجة الصور وتحليلها محليًا")
        prefs.addStretch()

    def choose_dir(self):
        path=QFileDialog.getExistingDirectory(self,self.t("Folder","المجلد"),self.directory())
        if path:
            self.dirlabel.setText(path)

    def preferences(self):
        for k,v in [("lang","en" if self.language.currentIndex() else "ar"),("light",self.theme.currentIndex()),
                    ("jpeg",self.fmt.currentIndex()),("quality",self.quality.value()),("directory",self.dirlabel.text())]:
            self.pref.setValue(k,v)
        self.style_app()
        self.set_language(self.language.currentIndex()==0)
        self.statusBar().showMessage(self.t("Preferences saved.","تم حفظ التفضيلات."))

    def reset_preferences(self):
        self.language.setCurrentIndex(0)
        self.theme.setCurrentIndex(0)
        self.fmt.setCurrentIndex(0)
        self.quality.setValue(85)
        self.dirlabel.setText(str(Path.home()/"Pictures"))
        self.preferences()

    def style_app(self):
        light=self.theme.currentIndex()
        bg,card,fg,accent=("#f1f5f9","#ffffff","#162b3d","#176e70") if light else ("#101923","#162331","#edf4f7","#86e5cd")
        edge,muted,selected,ink=("#c9d6dc","#526a76","#d7eee8","white") if light else ("#304253","#acc1cd","#21473f","#112b28")
        for index,icon in enumerate(navigation_icons(accent)):
            self.nav.item(index).setIcon(icon)
        self.setStyleSheet(f"""
          QWidget {{background:{bg};color:{fg};font:10pt 'Segoe UI';}}
          QFrame#topbar,QFrame#rail,QFrame#canvasCard {{background:{card};border:1px solid {edge};}}
          QFrame#canvasCard {{border-radius:12px;}}
          QLabel {{background:transparent;}}
          QLabel#secondary {{color:{muted};padding:0 10px;}}
          QLineEdit,QTextEdit,QComboBox,QSpinBox,QGraphicsView {{background:{card};border:1px solid {edge};border-radius:7px;padding:6px;}}
          QPushButton {{background:{card};border:1px solid {edge};border-radius:7px;padding:7px 13px;}}
          QPushButton:hover {{border-color:{accent};color:{accent};}}
          QPushButton#primary {{background:{accent};color:{ink};border:1px solid {accent};font-weight:600;}}
          QPushButton:disabled,QPushButton#primary:disabled {{background:{bg};color:{muted};border:1px solid {edge};}}
          QPushButton:focus,QTextEdit:focus,QComboBox:focus {{border:2px solid {accent};}}
          QListWidget {{background:{card};border:0;outline:0;}}
          QListWidget::item {{padding:8px 4px;border-radius:6px;}} QListWidget::item:selected {{background:{selected};color:{fg};}}
          QLabel#brand {{font:600 16pt 'Segoe UI';}} QLabel#heading {{font:600 23pt 'Segoe UI';}}
          QLabel#section {{font:600 15pt 'Segoe UI';}}
          QProgressBar {{border:0;background:{edge};border-radius:3px;}}
          QProgressBar::chunk {{background:{accent};border-radius:3px;}}
          QStatusBar {{color:{muted};padding:1px 12px;}}
          QScrollArea {{border:0;}}
        """)

    def directory(self):
        return self.pref.value("directory",str(Path.home()/"Pictures"))
