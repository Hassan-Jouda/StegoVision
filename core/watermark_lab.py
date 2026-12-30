from PIL import Image, ImageDraw, ImageFont


def watermark(image, text, logo, size, color, opacity, angle, position):
    if logo:
        mark = logo.convert("RGBA")
        mark.thumbnail((size*5,size*5), Image.Resampling.LANCZOS)
    else:
        if not text.strip():
            raise ValueError("Empty watermark")
        try:
            font = ImageFont.truetype("arial.ttf",size)
        except OSError:
            font = ImageFont.load_default(size=size)
        box = font.getbbox(text)
        mark = Image.new("RGBA",(max(1,box[2]-box[0]+4), max(1,box[3]-box[1]+4)))
        ImageDraw.Draw(mark).text((2-box[0],2-box[1]), text,font=font,fill=color)
    mark = mark.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    mark.thumbnail(image.size,Image.Resampling.LANCZOS)
    mark.putalpha(mark.getchannel("A").point(lambda a: round(a*opacity/100)))
    dx,dy = image.width-mark.width,image.height-mark.height
    pad = min(12,dx//2,dy//2)
    xy = [(dx-pad,dy-pad),(pad,dy-pad),(dx-pad,pad),(pad,pad),(dx//2,dy//2)][position]
    result=image.copy()
    result.paste(mark,xy,mark)
    return result
