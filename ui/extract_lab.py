from pathlib import Path
import os
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from config import FILTER
from core.steganography import extract, extract_file, MessageError


def read_message(image):
    try:
        return extract(image)
    except ValueError:
        return None


class ExtractLab:
    def build_read(self,read):
        self.button(read,"Open and read a received image…","فتح صورة مستلمة وقراءة رسالتها…",self.receive_file).setObjectName("primary")
        self.readview=self.preview(read)
        self.button(read,"Read current image","قراءة الصورة الحالية",self.decode)
        self.decoded=self.plain(read)
        self.read_status=self.label(read,"","")
        actions=self.row(read)
        self.copy_text=self.button(actions,"Copy text","نسخ النص",lambda: QApplication.clipboard().setText(self.decoded.toPlainText()))
        self.save_text=self.button(actions,"Save text…","حفظ النص…",self.export_message)
        self.copy_text.setEnabled(False)
        self.save_text.setEnabled(False)
        self.save_attachment=self.button(actions,"Extract attached file…","استخراج الملف المرفق…",self.extract_attachment)
        self.save_attachment.setEnabled(False)
        self.open_attachment_button=self.button(actions,"Open extracted file…","فتح الملف المستخرج…",self.open_extracted_attachment)
        self.open_attachment_button.setEnabled(False)

    def export_message(self):
        path=QFileDialog.getSaveFileName(self,self.t("Save message","حفظ الرسالة"),str(Path(self.directory())/"message.txt"),"Text (*.txt)")[0]
        if path:
            try:
                Path(path).write_bytes(self.decoded.toPlainText().encode("utf-8"))
            except OSError as e:
                self.error(e)

    def receive_file(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Received image","الصورة المستلمة"),"",FILTER)[0]
        if not path:
            return
        def read():
            data=self.source_data(path)
            return data,read_message(data[0]),self.file_message(data[0])
        def show(pair):
            data,result,file_result=pair
            self.nav.setCurrentRow(2)
            self.loaded(data)
            self.show_message(result)
            self.show_attachment(file_result)
        self.work(self.t("Reading image…","جارٍ قراءة الصورة…"),read,show)

    def receive_attachment(self,path=None):
        path=path or QFileDialog.getOpenFileName(self,self.t("Open PNG attachment","فتح صورة PNG مرفق بها ملف"),"", "PNG (*.png)")[0]
        if path:
            self.receive_file(path)

    def show_message(self,data):
        self.save_text.setEnabled(data is not None)
        self.copy_text.setEnabled(data is not None)
        if data is None:
            self.decoded.clear()
            if not self.file_payload:
                self.read_status.setText(self.t("No intact message found.","لم تُعثر على رسالة سليمة."))
                self.details["extraction"]=dict(CRC32_verified=False)
        else:
            self.decoded.setPlainText(data[0])
            self.read_status.setText(self.t("Message checksum verified", "تم التحقق من سلامة نص الرسالة") + " · " + data[1])
            self.details["extraction"]=dict(mode=data[1],CRC32_verified=True)

    @staticmethod
    def file_message(image):
        try:
            return extract_file(image)
        except MessageError:
            return None

    def show_attachment(self,result):
        self.file_payload,self.file_name=result if result else (None,None)
        self.save_attachment.setEnabled(result is not None)
        self.open_attachment_button.setEnabled(False)
        self.extracted_path=None
        if result:
            self.decoded.clear()
            self.save_text.setEnabled(False)
            self.copy_text.setEnabled(False)
            self.read_status.setText(self.t("Verified attached file: ","تم التحقق من الملف المرفق: ")+self.file_name)

    def extract_attachment(self):
        if self.file_payload:
            destination=QFileDialog.getExistingDirectory(self,self.t("Choose extraction folder","اختر مجلد حفظ الملف"),self.directory())
            if destination:
                try:
                    safe_name=Path(self.file_name.replace("\\", "/")).name
                    if safe_name in ("", ".", ".."):
                        raise ValueError("Invalid filename")
                    target=Path(destination)/safe_name
                    if target.exists():
                        self.error(self.t("A file with this name already exists in the selected folder.","يوجد ملف بهذا الاسم في المجلد المحدد."))
                        return
                    file_header=4+2+4+32
                    payload_start=file_header+len(self.file_name.encode("utf-8"))
                    target.write_bytes(self.file_payload[payload_start:])
                    self.read_status.setText(self.t("File extracted and verified. Open it manually below.","تم استخراج الملف والتحقق منه. يمكنك فتحه يدويًا أدناه."))
                    self.open_attachment_button.setEnabled(True)
                    self.extracted_path=target
                except (OSError, ValueError) as e:
                    self.error(e)

    def open_extracted_attachment(self):
        path=getattr(self,"extracted_path",None)
        if not path or not path.exists():
            self.error(self.t("Extract the attachment first.","استخرج الملف المرفق أولًا."))
            return
        if path.suffix.lower()==".exe":
            self.error(self.t("Executable files cannot be opened from StegoVision.","لا يمكن فتح الملفات التنفيذية من داخل StegoVision."))
            return
        answer=QMessageBox.question(self,self.t("Open extracted file?","فتح الملف المستخرج؟"),
            self.t("Open the verified file with its registered Windows application?","فتح الملف الذي تم التحقق منه بالتطبيق المسجل في Windows؟"),
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        if answer==QMessageBox.StandardButton.Yes:
            os.startfile(str(path))

    def decode(self):
        if self.ready():
            self.work(self.t("Checking message","التحقق من الرسالة"),lambda:read_message(self.image),self.show_message)
