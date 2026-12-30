from PySide6.QtWidgets import QTextEdit, QProgressBar, QFileDialog
from config import FILTER
from core.image_loader import load_image
from ui.extract_lab import read_message
from core.steganography import embed, capacity
from core.pixel_analyzer import pixel
from core.compression_lab import transform
from core.steganography import extract
from PIL import Image


class EmbedLab:
    def build_write(self,write):
        self.mode=self.combo(write,[("Exact · PNG (LSB)","دقيق · PNG ‏(LSB)"),("Compression tolerant · short text","مقاوم للضغط · نص قصير")])
        self.mode.setCurrentIndex(1)
        self.hint=self.label(write,"","")
        self.message=QTextEdit()
        self.message.setAcceptRichText(False)
        self.message.setPlaceholderText(self.t("Enter your message…","اكتب رسالتك هنا…"))
        write.addWidget(self.message)
        self.counter=self.label(write,"","")
        self.budget=QProgressBar()
        self.budget.setFixedHeight(7)
        self.budget.setTextVisible(False)
        write.addWidget(self.budget)
        self.encode_button=self.button(write,"Embed, verify and save PNG","تضمين النص والتحقق منه وحفظ PNG",self.save_message)
        self.encode_button.setObjectName("primary")
        self.embview=self.preview(write)
        self.pixel_change=self.label(write,"","")
        row=self.row(write)
        self.open_saved=self.button(row,"Read saved image","قراءة الصورة المحفوظة",self.open_written)
        self.open_saved.setEnabled(False)
        self.check_received=self.button(row,"Check received copy…","فحص النسخة المستلمة…",self.verify_delivery)
        self.check_received.setEnabled(False)
        self.delivery_status=self.label(write,"","")
        self.embview.picked.connect(self.inspect_change)
        self.message.textChanged.connect(self.count)
        self.mode.currentIndexChanged.connect(self.count)

    def count(self):
        msg=self.message.toPlainText()
        robust=bool(self.mode.currentIndex())
        cap=capacity(self.image,robust) if self.image else 0
        used=len(msg.encode())
        fits=bool(self.image and used and used<=cap and (not robust or min(self.image.size)>=512))
        self.encode_button.setEnabled(fits)
        self.budget.setRange(0,max(1,cap))
        self.budget.setValue(min(used,cap))
        self.counter.setText(self.t("Characters · bits · bytes / capacity","أحرف · بتات · بايت / السعة")+f"     {len(msg)}   ·   {len(msg.encode())*8}   ·   {len(msg.encode())} / {cap}")
        self.hint.setText(self.t("Repeated brightness patterns tolerate some JPEG compression. Minimum 512 × 512. Test the received copy.",
            "تتكرر الرسالة في أنماط سطوع تتحمل بعض ضغط JPEG. الحد الأدنى 512 × 512. اختبر النسخة المستلمة.") if robust else
            self.t("LSB writes one bit per RGB channel. Send the PNG as a file or document, or attach it to email.",
                   "يكتب LSB بتًا في كل قناة لون. أرسل ملف PNG كمستند في واتساب أو تيليجرام، أو كمرفق في البريد."))
        if not self.image:
            self.hint.setText(self.t("Open an image to measure its capacity.","افتح صورة لقياس سعتها."))
        elif used>cap:
            self.hint.setText(self.t("Reduce the message by this many UTF-8 bytes: ","قلّل نص الرسالة بهذا العدد من البايتات: ")+str(used-cap))
        elif robust and min(self.image.size)<512:
            self.hint.setText(self.t("Choose a larger image or select exact PNG mode.","اختر صورة أكبر أو انتقل إلى وضع PNG الدقيق."))

    def save_message(self):
        if not self.ready():
            return
        msg=self.message.toPlainText()
        robust=bool(self.mode.currentIndex())
        if not msg or len(msg.encode())>capacity(self.image,robust) or (robust and min(self.image.size)<512):
            self.error(self.t("Check the message length and image dimensions.","تحقق من طول الرسالة وأبعاد الصورة."))
            return
        path=self.destination("message","png")
        if not path:
            return
        def save():
            result=embed(self.image,msg,robust)
            self.write_image(path,result,"PNG",100,msg)
            simulation=None
            if robust:
                preview=result.copy()
                preview.thumbnail((480,480),Image.Resampling.LANCZOS)
                jpeg,_=transform(preview,"JPEG",50)
                try:
                    recovered=extract(jpeg)[0]==msg
                except ValueError:
                    recovered=False
                simulation=dict(dimensions=jpeg.size,JPEG_quality=50,message_recovered=recovered)
            return result,simulation
        def saved(data):
            result,simulation=data
            self.results["embed"]=result
            self.details["embed"]=dict(mode="robust" if robust else "LSB",bytes=len(msg.encode()),verified=True)
            self.embview.show_image(result)
            status=self.t("Verified from saved PNG.","تم التحقق من النص بقراءة ملف PNG المحفوظ.")
            if simulation:
                self.details["embed"]["local_compression_test"]=simulation
                status+="  "+(self.t("Local resize and JPEG 50 test passed.","نجح اختبار التصغير وضغط JPEG المحلي بجودة 50.") if simulation["message_recovered"]
                              else self.t("Local JPEG 50 test failed. Send as a file.","تعذرت قراءة النص بعد اختبار التصغير والضغط. أرسل الصورة كمستند."))
            self.pixel_change.setText(status+"  "+path)
            self.written_path=path
            self.open_saved.setEnabled(True)
            self.check_received.setEnabled(True)
            self.details.pop("delivery",None)
            self.delivery_status.clear()
        self.work(self.t("Embedding and verifying","تضمين وتحقق"),save,saved)

    def open_written(self):
        self.receive_file(self.written_path)

    def verify_delivery(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Check received copy","فحص النسخة المستلمة"),"",FILTER)[0]
        if not path:
            return
        def verify():
            received,info=load_image(path)
            original=extract(self.results["embed"])[0]
            result=read_message(received)
            return dict(file=info["name"],message_intact=result is not None,
                        same_message=result is not None and result[0]==original)
        def show(record):
            self.details["delivery"]=record
            self.refresh_delivery_status()
        self.work(self.t("Checking received copy","فحص النسخة المستلمة"),verify,show)

    def refresh_delivery_status(self):
        record=self.details.get("delivery")
        if record:
            if record["same_message"]:
                verdict=self.t("Original message recovered","تم استرجاع الرسالة الأصلية")
            elif record["message_intact"]:
                verdict=self.t("Contains a different message","تحتوي النسخة على رسالة مختلفة")
            else:
                verdict=self.t("Message could not be recovered","تعذّر استرجاع الرسالة")
            self.delivery_status.setText(verdict+"  ·  "+record["file"])

    def inspect_change(self,x,y):
        if "embed" in self.results:
            self.pixel_change.setText(pixel(self.image,x,y)+" → "+pixel(self.results["embed"],x,y))
