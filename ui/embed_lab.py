from pathlib import Path
import hashlib
from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QTextEdit, QProgressBar, QFileDialog
from config import FILTER
from core.image_loader import load_image
from ui.extract_lab import read_message
from core.steganography import embed, capacity
from core.pixel_analyzer import pixel
from core.compression_lab import transform
from core.steganography import extract, embed_file, extract_file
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
        file_row=self.row(write)
        self.attach_button=self.button(file_row,"Attach a file…","إرفاق ملف…",self.choose_attachment)
        self.file_label=self.label(file_row,"No file attached","لم يتم إرفاق ملف")
        self.file_label.setObjectName("secondary")
        self.attachment_path=None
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
        self.attach_button.setEnabled(not robust)
        if self.attachment_path:
            fits=bool(self.image and not robust and self.attachment_fits())
            self.encode_button.setEnabled(fits)
        self.budget.setRange(0,max(1,cap))
        self.budget.setValue(min(used,cap))
        if self.attachment_path:
            try:
                file_bytes=Path(self.attachment_path).stat().st_size
            except OSError:
                file_bytes=0
            available=max(0,(self.image.width*self.image.height*3)//8-42-len(Path(self.attachment_path).name.encode("utf-8"))) if self.image and not robust else 0
            self.counter.setText(self.t("File size / capacity","حجم الملف / السعة")+f"   {file_bytes:,} / {available:,} bytes")
            self.hint.setText(self.t("Files use exact PNG pixel storage. PNG compression, JPEG conversion or resizing can destroy the attachment.","تُضمّن الملفات في بكسلات PNG بدقة. قد يفسدها تحويل JPEG أو تغيير الأبعاد.") if fits else
                self.t("Choose a smaller file or a larger image in exact PNG mode.","اختر ملفًا أصغر أو صورة أكبر في وضع PNG الدقيق."))
            return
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
        if self.attachment_path:
            if robust:
                self.error(self.t("Choose exact PNG mode for file attachments.","اختر وضع PNG الدقيق لإرفاق الملفات."))
                return
            if not self.attachment_fits():
                self.error(self.t("File does not fit this image. Choose a smaller file or a larger image.","الملف أكبر من سعة الصورة. اختر ملفًا أصغر أو صورة أكبر."))
                return
            path=self.destination("attachment","png")
            if not path:
                return
            def save_file():
                result=embed_file(self.image,self.attachment_path)
                self.write_image(path,result,"PNG",100)
                return result
            def saved_file(result):
                self.results["embed"]=result
                self.details["attachment"]=dict(name=Path(self.attachment_path).name,bytes=Path(self.attachment_path).stat().st_size,
                    sha256=hashlib.sha256(Path(self.attachment_path).read_bytes()).hexdigest(),verified=True)
                self.details.pop("delivery",None)
                self.embview.show_image(result)
                self.pixel_change.setText(self.t("File attached and verified in PNG. Send as a file/document.","تم إرفاق الملف والتحقق منه داخل PNG. أرسله كملف أو مستند.")+"  "+path)
                self.written_path=path
                self.open_saved.setEnabled(True)
                self.check_received.setEnabled(True)
            self.work(self.t("Attaching and verifying file","إرفاق الملف والتحقق منه"),save_file,saved_file)
            return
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
        if self.details.get("attachment"):
            self.receive_attachment(self.written_path)
        else:
            self.receive_file(self.written_path)

    def choose_attachment(self):
        path=QFileDialog.getOpenFileName(self,self.t("Choose attachment","اختيار الملف المراد إرفاقه"),"")[0]
        if path:
            if Path(path).suffix.lower()==".exe":
                self.error(self.t("Executable files cannot be attached.","لا يمكن إرفاق ملفات تنفيذية."))
                return
            self.attachment_path=path
            self.message.clear()
            self.file_label.setText(Path(path).name)
            with QSignalBlocker(self.mode):
                self.mode.setCurrentIndex(0)
            self.message.setEnabled(False)
            self.count()

    def clear_attachment(self):
        self.attachment_path=None
        self.file_label.setText(self.t("No file attached","لم يتم إرفاق ملف"))
        self.message.setEnabled(True)
        self.count()

    def receive_attachment(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Open PNG with attachment","فتح صورة PNG المحتوية على مرفق"),"", "PNG (*.png)")[0]
        if not path:
            return
        def done(pair):
            data,frame,name=pair
            self.nav.setCurrentRow(2)
            self.loaded(data)
            self.show_attachment((frame,name))
        def worker():
            data=self.source_data(path)
            frame,name=extract_file(data[0])
            return data,frame,name
        self.work(self.t("Opening attached file…","فتح الملف المرفق…"),worker,done)

    def attachment_fits(self):
        if not self.image or not self.attachment_path:
            return False
        path=Path(self.attachment_path)
        try:
            return len(path.name.encode("utf-8")) <= 4096 and 42+len(path.name.encode("utf-8"))+path.stat().st_size <= self.image.width*self.image.height*3//8
        except OSError:
            return False

    def verify_delivery(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Check received copy","فحص النسخة المستلمة"),"",FILTER)[0]
        if not path:
            return
        def verify():
            received,info=load_image(path)
            if self.details.get("attachment"):
                frame,name=extract_file(received)
                header_size=42
                data=frame[header_size+len(name.encode("utf-8")):]
                return dict(file=info["name"],attachment_verified=name==self.details["attachment"]["name"] and
                            hashlib.sha256(data).hexdigest()==self.details["attachment"]["sha256"])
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
            if record.get("attachment_verified"):
                verdict=self.t("Original attachment verified","تم التحقق من الملف الأصلي")
            elif "same_message" not in record:
                verdict=self.t("Attachment does not match or is damaged","الملف مختلف أو تالف")
            elif record["same_message"]:
                verdict=self.t("Original message recovered","تم استرجاع الرسالة الأصلية")
            elif record["message_intact"]:
                verdict=self.t("Contains a different message","تحتوي النسخة على رسالة مختلفة")
            else:
                verdict=self.t("Message could not be recovered","تعذّر استرجاع الرسالة")
            self.delivery_status.setText(verdict+"  ·  "+record["file"])

    def inspect_change(self,x,y):
        if "embed" in self.results:
            self.pixel_change.setText(pixel(self.image,x,y)+" → "+pixel(self.results["embed"],x,y))
