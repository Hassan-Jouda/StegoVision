import shutil
import numpy as np
import pytest
from PIL import Image
from core.compression_lab import transform
from core.image_loader import load_image
from core.image_processor import sample
from core.integrity_checker import checksum, identical
from core.pixel_analyzer import histograms, pixel, plane
from core.quality_metrics import compare
from core.steganography import capacity, embed, extract, embed_file, extract_file, MessageError
from core.watermark_lab import watermark
from core.reports import export

MSG = "صورة من الخليل 🌿 | hello"


@pytest.mark.parametrize("fmt", ["PNG","JPEG"])
def test_files(tmp_path,fmt):
    path=tmp_path/("original."+fmt)
    Image.new("L",(64,32),73).save(path,fmt)
    image,info=load_image(path)
    assert image.getpixel((2,3))==(73,73,73)
    assert info["source_mode"]=="L" and info["file_bytes"]==path.stat().st_size
    duplicate=tmp_path/"copy"
    shutil.copyfile(path,duplicate)
    assert checksum(path)==checksum(duplicate) and identical(path,duplicate)
    duplicate.write_bytes(duplicate.read_bytes()+b"X")
    assert not identical(path,duplicate) and checksum(path)!=checksum(duplicate)


@pytest.mark.parametrize("robust",[False,True])
def test_roundtrip(tmp_path,robust):
    image=sample()
    cap=capacity(image,robust)
    for msg in [MSG,"A"*cap]:
        result=embed(image,msg,robust)
        path=tmp_path/"message.png"
        result.save(path)
        assert extract(load_image(path)[0])[0]==msg
    with pytest.raises(MessageError):
        embed(image,"A"*(cap+1),robust)


@pytest.mark.parametrize("quality",[65,80,90])
@pytest.mark.parametrize("size",[(1024,768),(800,600)])
def test_resend(quality,size):
    image=embed(sample(),MSG,True).resize(size,Image.Resampling.LANCZOS)
    compressed,_=transform(image,"JPEG",quality)
    assert extract(compressed)[0]==MSG


def test_inputs(tmp_path):
    image=sample()
    with pytest.raises(MessageError):
        embed(image,"")
    with pytest.raises(MessageError):
        extract(image)
    with pytest.raises(MessageError):
        embed(image.resize((128,128)),"test",True)
    pixels=np.array(embed(image,MSG))
    pixels.reshape(-1)[100]^=1
    with pytest.raises(MessageError):
        extract(Image.fromarray(pixels))
    path=tmp_path/"bad.png"
    path.write_bytes(b"invalid")
    with pytest.raises(OSError):
        load_image(path)


def test_small_received_photo_and_old_format():
    image = embed(sample(), MSG, True)
    image.thumbnail((320,320), Image.Resampling.LANCZOS)
    compressed,_ = transform(image,"JPEG",50)
    assert extract(compressed)[0] == MSG
    legacy,_ = load_image("samples/message.png")
    assert extract(legacy)[0] == "وصلت الرسالة من الصورة 🌿"


def test_file_attachment_roundtrip_capacity_and_integrity(tmp_path):
    source=tmp_path/"notes.bin"
    contents=bytes(range(256))*30
    source.write_bytes(contents)
    carrier=sample()
    encoded=embed_file(carrier,source)
    encoded_path=tmp_path/"carrier.png"
    encoded.save(encoded_path)
    reopened,_=load_image(encoded_path)
    frame,name=extract_file(reopened)
    assert name=="notes.bin" and frame[-len(contents):]==contents
    damaged=np.asarray(reopened).copy()
    damaged.reshape(-1)[(42+len(name.encode()))*8] ^= 1
    with pytest.raises(MessageError):
        extract_file(Image.fromarray(damaged))
    large=tmp_path/"large.bin"
    large.write_bytes(b"x"*capacity(carrier,False))
    with pytest.raises(MessageError):
        embed_file(carrier,large)


def test_executable_attachments_are_rejected(tmp_path):
    executable=tmp_path/"sample.exe"
    executable.write_bytes(b"MZ"+b"study"*30)
    with pytest.raises(MessageError,match="Executable attachments"):
        embed_file(sample(),executable)


def test_analysis():
    image=Image.new("RGB",(8,8),(0,40,255))
    assert histograms(image)["G"][40]==64
    assert plane(image,"G",3).getpixel((0,0))==255
    assert "11111111" in pixel(image,1,1)
    assert compare(image,image)[0]["SSIM"]==pytest.approx(1)
    other=image.copy()
    other.putpixel((2,2),(1,40,255))
    stats,diff,heat=compare(image,other)
    assert stats["changed_pixels"]==1 and stats["MSE"]==pytest.approx(1/192)
    assert diff.getpixel((2,2))==(1,0,0) and heat.size==image.size


@pytest.mark.parametrize("op,value",[("JPEG",70),("PNG",0),("resize",50),("crop",75),("rotate",45),
                                      ("gray",0),("blur",2),("noise",5)])
def test_transform(op,value):
    result,size=transform(sample().resize((120,80)),op,value)
    assert result.mode=="RGB" and size>0


def test_watermark_reports(tmp_path):
    image=sample().resize((160,100))
    for logo in [None,Image.new("RGBA",(12,12),"red")]:
        result=watermark(image,"Studio",logo,18,"white",60,25,4)
        assert compare(result,image)[0]["changed_pixels"]>0
    for ext in ("json","csv","html"):
        dest=tmp_path/f"report.{ext}"
        export(dest,{"sample":"<image>","histograms":histograms(image)})
        assert dest.stat().st_size>500
        if ext=="html":
            assert "&lt;image&gt;" in dest.read_text()
