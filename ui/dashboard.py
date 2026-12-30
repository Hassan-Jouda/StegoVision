from core.image_processor import contour_sample
from PySide6.QtWidgets import QFrame, QVBoxLayout
from core.pixel_analyzer import histograms
import json


class Dashboard:
    def describe_source(self):
        info = self.info
        fields = [
            (self.t("Format", "الصيغة"), info["format"]),
            (self.t("Dimensions", "الأبعاد"), f'{info["width"]} × {info["height"]}'),
            (self.t("Pixels", "البكسلات"), f'{info["pixels"]:,}'),
            (self.t("Source color mode", "ألوان المصدر"), info.get("source_mode", "RGB")),
            (self.t("Source depth", "عمق المصدر"), info.get("source_bits_per_sample", info.get("source_bits_per_pixel", 8))),
            (self.t("Working image", "صورة المعالجة"), "RGB · 8 bit/channel"),
            (self.t("File bytes", "حجم الملف بالبايت"), info.get("file_bytes", "—")),
            (self.t("Grayscale entropy", "إنتروبيا السطوع"), round(info["entropy_L"], 4)),
            ("SHA-256", info.get("SHA256", "—")),
            (self.t("Metadata", "البيانات الوصفية"), json.dumps(info.get("metadata", {}), ensure_ascii=False)),
        ]
        self.props.setPlainText("\n".join(f"{key}   {value}" for key, value in fields))

    def build_home(self,home):
        self.welcome=QFrame()
        self.welcome.setObjectName("canvasCard")
        home.addWidget(self.welcome,1)
        card=QVBoxLayout(self.welcome)
        card.setContentsMargins(16,14,16,14)
        self.label(card,"Start with an image","ابدأ بصورة").setObjectName("section")
        self.label(card,"Drop an image here, or use the contour sample below.","اسحب صورتك إلى النافذة أو استخدم عيّنة التضاريس اللونية أدناه.")
        self.sample_image=contour_sample()
        art=self.preview(card)
        art.show_image(self.sample_image)
        actions=self.row(card)
        self.button(actions,"Choose image…","اختيار صورة…",self.open_file).setObjectName("primary")
        self.button(actions,"Use this sample","استخدام هذه العيّنة",self.new_sample)
        actions.addStretch()
        self.homeview=self.preview(home)
        self.homeview.hide()
        row=self.row(home)
        self.sample_again=self.button(row,"Load sample","تحميل العيّنة",self.new_sample)
        self.sample_again.hide()
        self.button(row,"Write a message","كتابة رسالة في صورة",lambda:self.nav.setCurrentRow(1))
        self.button(row,"Read a received image or attachment…","فتح صورة مستلمة أو مرفق…",self.receive_file)
        self.props=self.plain(home)
        self.props.setMaximumHeight(155)
        self.props.hide()

    def new_sample(self):
        image=self.sample_image
        self.loaded((image,dict(name="Contours",format="RGB",width=image.width,height=image.height,pixels=image.width*image.height,
                              working_channels="RGB",working_bits_per_channel=8,entropy_L=image.convert("L").entropy()),histograms(image),None))
