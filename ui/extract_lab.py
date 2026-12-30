from pathlib import Path
from PySide6.QtWidgets import QApplication, QFileDialog
from config import FILTER
from core.steganography import extract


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
            return data,read_message(data[0])
        def show(pair):
            data,result=pair
            self.nav.setCurrentRow(2)
            self.loaded(data)
            self.show_message(result)
        self.work(self.t("Reading image…","جارٍ قراءة الصورة…"),read,show)

    def show_message(self,data):
        self.save_text.setEnabled(data is not None)
        self.copy_text.setEnabled(data is not None)
        if data is None:
            self.decoded.clear()
            self.read_status.setText(self.t("No intact message found. Try the original attachment.","تعذّرت قراءة رسالة سليمة. جرّب المرفق الأصلي."))
            self.details["extraction"]=dict(CRC32_verified=False)
        else:
            self.decoded.setPlainText(data[0])
            self.read_status.setText(self.t("Message checksum verified", "تم التحقق من سلامة نص الرسالة") + " · " + data[1])
            self.details["extraction"]=dict(mode=data[1],CRC32_verified=True)

    def decode(self):
        if self.ready():
            self.work(self.t("Checking message","التحقق من الرسالة"),lambda:read_message(self.image),self.show_message)
