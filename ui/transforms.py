import json
from core.steganography import extract
from core.quality_metrics import compare
from core.compression_lab import transform


class Transforms:
    def build_lab(self,lab):
        self.operations=["JPEG","PNG","resize","crop","rotate","gray","blur","noise"]
        self.operation=self.combo(lab,[("JPEG","JPEG"),("PNG","PNG"),("Resize (%)","تغيير الحجم (%)"),("Center crop (%)","قص مركزي (%)"),
            ("Rotate (degrees)","تدوير (درجات)"),("Grayscale","تدرج رمادي"),("Blur (radius)","تمويه (نصف القطر)"),("Noise (σ)","ضجيج (σ)")])
        self.amount=self.spin(lab,1,100,int(self.pref.value("quality",85)))
        self.operation.currentIndexChanged.connect(self.operation_changed)
        self.button(lab,"Apply and measure","تطبيق وقياس النتيجة",self.apply_transform)
        row=self.row(lab)
        self.labsource=self.preview(row)
        self.labview=self.preview(row)
        self.labtext=self.plain(lab)
        self.labtext.setMaximumHeight(165)
        self.button(lab,"Save result","حفظ النتيجة",lambda:self.save_result("transform"))

    def operation_changed(self,i):
        ranges=[(1,100,self.quality.value()),(0,0,0),(1,100,75),(1,100,75),(-180,180,90),(0,0,0),(1,30,2),(1,80,8)]
        lo,hi,value=ranges[i]
        self.amount.setRange(lo,hi)
        self.amount.setValue(value)
        self.amount.setEnabled(lo!=hi)

    def apply_transform(self):
        if not self.ready():
            return
        op=self.operations[self.operation.currentIndex()]
        value=self.amount.value()
        def run():
            image,size=transform(self.image,op,value)
            data=dict(operation=op,value=value,source_bytes=self.info.get("file_bytes"),encoded_bytes=size,
                      encoding="JPEG" if op=="JPEG" else "PNG",dimensions=image.size)
            if image.size==self.image.size:
                data.update(compare(self.image,image)[0])
            else:
                data["metrics"]=self.t("Dimensions differ","تختلف الأبعاد")
            try:
                data["valid_message"]=extract(image)[1]
            except ValueError:
                data["valid_message"]=False
            return image,data
        def show(result):
            image,data=result
            self.results["transform"]=image
            self.details["transform"]=data
            self.labview.show_image(image)
            self.describe_transform()
        self.work(self.t("Processing image","معالجة الصورة"),run,show)

    def describe_transform(self):
        data=self.details["transform"]
        w,h=data["dimensions"]
        rows=[f'{data["encoding"]}    {w} × {h}    {data["encoded_bytes"]/1024:,.1f} KiB',
              self.t("Readable message","رسالة قابلة للقراءة")+"   "+(data["valid_message"] or self.t("No","لا"))]
        self.labtext.setPlainText("\n".join(rows+self.quality_lines(data)))
