from pathlib import Path
from PIL import Image
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFileDialog, QLineEdit, QColorDialog
from core.image_loader import load_image
from core.watermark_lab import watermark
from config import FILTER


class Watermarks:
    def build_mark(self,mark):
        self.watertext=QLineEdit("StegoVision")
        self.watertext.setMaxLength(160)
        mark.addWidget(self.watertext)
        row=self.row(mark)
        self.button(row,"Logo…","شعار…",self.choose_logo)
        self.button(row,"Use text","استخدام النص",self.clear_logo)
        self.button(row,"Color…","اللون…",self.choose_color)
        row=self.row(mark)
        self.label(row,"Size","الحجم")
        self.fontsize=self.spin(row,8,240,48)
        self.label(row,"Opacity %","العتامة %")
        self.opacity=self.spin(row,0,100,70)
        self.label(row,"Angle","الزاوية")
        self.angle=self.spin(row,-180,180,0)
        self.position=self.combo(mark,[("Bottom right","أسفل اليمين"),("Bottom left","أسفل اليسار"),("Top right","أعلى اليمين"),
                                       ("Top left","أعلى اليسار"),("Center","الوسط")])
        self.markview=self.preview(mark)
        self.button(mark,"Save watermarked image","حفظ الصورة بالعلامة",lambda:self.save_result("watermark"))
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.update_mark)
        for sig in [self.watertext.textChanged,self.fontsize.valueChanged,self.opacity.valueChanged,self.angle.valueChanged,self.position.currentIndexChanged]:
            sig.connect(lambda *_:self.timer.start(180))

    def choose_logo(self):
        path=QFileDialog.getOpenFileName(self,self.t("Logo","شعار"),"",FILTER)[0]
        if path:
            try:
                load_image(path)
                with Image.open(path) as source:
                    self.logo=source.convert("RGBA")
                self.logo_path=Path(path).name
                self.update_mark()
            except Exception as e:
                self.error(e)

    def clear_logo(self):
        self.logo=None
        self.logo_path=""
        self.update_mark()

    def choose_color(self):
        color=QColorDialog.getColor(QColor(self.color),self)
        if color.isValid():
            self.color=color.name()
            self.update_mark()

    def update_mark(self):
        if self.image is None:
            return
        self.results.pop("watermark",None)
        if self.logo is None and not self.watertext.text().strip():
            self.markview.scene().clear()
            return
        options=dict(text=self.watertext.text(),size=self.fontsize.value(),color=self.color,opacity=self.opacity.value(),
                     angle=self.angle.value(),position=self.position.currentIndex())
        try:
            result=watermark(self.image,logo=self.logo,**options)
            self.details["watermark"]=dict(**options,logo=self.logo_path)
            self.results["watermark"]=result
            self.markview.show_image(result)
        except Exception as e:
            self.error(e)
