import json
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QFileDialog
from core.image_loader import load_image
from core.integrity_checker import checksum, identical
from core.pixel_analyzer import histograms
from core.quality_metrics import compare
from core.steganography import extract, extract_file
from config import FILTER


class Comparison:
    def build_pair(self,pair):
        self.button(pair,"Open second / received image","فتح الصورة الثانية أو النسخة المستلمة",self.compare_file)
        self.variant=self.combo(pair,[("Second image","الصورة الثانية"),("Absolute difference","الفارق المطلق"),("Heatmap","خريطة الفروق")])
        row=self.row(pair)
        self.left=self.preview(row)
        self.right=self.preview(row)
        self.left.moved.connect(self.right.follow)
        self.right.moved.connect(self.left.follow)
        self.variant.currentIndexChanged.connect(self.pair_view)
        self.pairtext=self.plain(pair)
        self.pairtext.setMaximumHeight(150)
        self.pairfig=Figure(figsize=(5,1.5),tight_layout=True)
        self.pairchart=FigureCanvasQTAgg(self.pairfig)
        self.pairchart.setFixedHeight(135)
        pair.addWidget(self.pairchart)
        self.label(pair,"Lower MSE and MAE mean smaller pixel errors. Higher PSNR and SSIM indicate closer images.","انخفاض MSE وMAE يعني فروقًا أصغر بين البكسلات. ارتفاع PSNR وSSIM يعني تشابهًا أكبر.")

    def compare_file(self):
        if not self.ready():
            return
        path=QFileDialog.getOpenFileName(self,self.t("Compare","مقارنة"),"",FILTER)[0]
        if not path:
            return
        def compute():
            image,info=load_image(path)
            info["SHA256"]=checksum(path)
            def message_in(img):
                try:
                    return extract(img)[0]
                except ValueError:
                    return None
            original_message=message_in(self.image)
            received_message=message_in(image)
            data=dict(byte_identical=identical(self.path,path) and self.info["SHA256"]==info["SHA256"] if self.path else None,
                      received_message_verified=received_message is not None,
                      same_message=original_message==received_message if original_message is not None else None)
            try:
                _, attached_name = extract_file(image)
                data.update(attached_file=attached_name, attached_file_verified=True)
            except ValueError:
                data.update(attached_file=None, attached_file_verified=False)
            diff=heat=None
            if self.image.size==image.size:
                stats,diff,heat=compare(self.image,image)
                data.update(stats)
            else:
                data["metrics"]=self.t("Dimensions differ","تختلف الأبعاد")
            data.update(first=self.info,second=info)
            return image,diff,heat,data,histograms(image)
        def show(result):
            image,diff,heat,data,hist=result
            self.details["comparison"]=dict(**data,second_histogram=hist)
            self.original_comparison=(image,diff,heat)
            self.variant.setCurrentIndex(0)
            self.variant.setEnabled(diff is not None)
            self.left.show_image(self.image)
            self.pair_view()
            self.describe_comparison()
            self.draw_hist(self.pairfig,self.pairchart,self.hist,hist)
        self.work(self.t("Comparing images","مقارنة الصور"),compute,show)

    def describe_comparison(self):
        data=self.details["comparison"]
        def verdict(value):
            if value is None:
                return "—"
            return self.t("Yes","نعم") if value else self.t("No","لا")
        rows=[data["first"]["name"]+"  ↔  "+data["second"]["name"],
              self.t("Files are identical","تطابق الملفين")+"   "+verdict(data["byte_identical"]),
              self.t("Received message verified","سلامة الرسالة المستلمة")+"   "+verdict(data["received_message_verified"]),
              self.t("Original message recovered","استرجاع الرسالة الأصلية")+"   "+verdict(data["same_message"])]
        rows.extend(self.quality_lines(data))
        if data.get("attached_file_verified"):
            rows.append(self.t("Attached file verified","تم التحقق من الملف المرفق")+"   "+data["attached_file"])
        self.pairtext.setPlainText("\n".join(rows))

    def quality_lines(self,data):
        if "MSE" not in data:
            return [self.t("Pixel metrics require equal dimensions.","تتطلب مقارنة البكسلات أبعادًا متطابقة.")]
        metrics=[]
        for key in ("MSE","MAE","SSIM","PSNR_dB"):
            value=data[key]
            metrics.append(f"{key}  {value:.4g}" if isinstance(value,float) else f"{key}  {value if value is not None else '—'}")
        return [self.t("Changed pixels","البكسلات المتغيرة")+f'   {data["changed_pixels"]:,}   ({data["changed_percent"]:.2f}%)',
                "     ·     ".join(metrics)]

    def pair_view(self):
        if self.original_comparison:
            image=self.original_comparison[self.variant.currentIndex()]
            if image:
                self.right.show_image(image)
                self.left.sync()
