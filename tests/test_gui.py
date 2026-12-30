import os
import pytest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QApplication,QFileDialog
from ui.main_window import Studio
from core.image_processor import sample
from core.steganography import embed_file
from PySide6.QtCore import QSettings, Qt


def settle(window):
    loop=QEventLoop()
    window.worker.finished.connect(loop.quit)
    QTimer.singleShot(30000,loop.quit)
    loop.exec()
    QApplication.processEvents()
    assert window.worker is None


def test_gui_roundtrip(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    window=Studio()
    errors=[]
    monkeypatch.setattr(window,"error",errors.append)
    window.show()
    app.processEvents()
    window.new_sample()
    window.nav.setCurrentRow(1)
    window.message.setPlainText("أهلًا 🌿")
    path=str(tmp_path/"out.png")
    monkeypatch.setattr(window,"destination",lambda *args:path)
    window.save_message()
    settle(window)
    window.verify_delivery(path)
    settle(window)
    assert window.details["delivery"]["same_message"]
    window.pref=QSettings(str(tmp_path/"settings.ini"),QSettings.Format.IniFormat)
    for arabic in (False,True):
        window.set_language(arabic)
        assert window.nav.item(1).text()==("كتابة رسالة" if arabic else "Write message")
        assert window.message.toPlainText()=="أهلًا 🌿" and window.check_received.isEnabled()
        assert window.isRightToLeft()==arabic
    window.receive_file(path)
    settle(window)
    assert window.decoded.toPlainText()=="أهلًا 🌿"
    out=tmp_path/"recovered.txt"
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *args:(str(out),""))
    window.export_message()
    assert out.read_text(encoding="utf8")=="أهلًا 🌿"
    for index in range(3,8):
        window.nav.setCurrentRow(index)
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *args:(path,""))
    window.compare_file()
    settle(window)
    assert window.details["comparison"]["byte_identical"]
    window.apply_transform()
    settle(window)
    assert "transform" in window.results
    assert not errors
    window.close()


def test_gui_attached_pdf_extracts_exact_bytes(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    window=Studio()
    window.error=pytest.fail
    window.new_sample()
    source=tmp_path/"course.pdf"
    payload=b"%PDF-1.4\n"+bytes(range(256))*11
    source.write_bytes(payload)
    carrier=tmp_path/"carrier.png"
    output=tmp_path/"output"
    output.mkdir()
    window.attachment_path=str(source)
    window.mode.setCurrentIndex(0)
    monkeypatch.setattr(window,"destination",lambda *args:str(carrier))
    window.save_message()
    settle(window)
    window.receive_file(str(carrier))
    settle(window)
    assert window.file_name==source.name
    monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *args:str(output))
    window.extract_attachment()
    assert (output/source.name).read_bytes()==payload
    window.close()
