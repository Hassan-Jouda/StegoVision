from io import BytesIO
from math import ceil, cos, radians, sin
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from core.image_loader import MAX_PIXELS


def transform(image, operation, value):
    if operation in ("JPEG", "PNG"):
        buf = BytesIO()
        image.save(buf, format=operation, quality=value)
        buf.seek(0)
        return Image.open(buf).convert("RGB"), len(buf.getvalue())
    if operation == "resize":
        size = tuple(max(1, round(side * value / 100)) for side in image.size)
        result = image.resize(size, Image.Resampling.LANCZOS)
    elif operation == "crop":
        size = tuple(max(1, round(side * value / 100)) for side in image.size)
        x, y = ((old-new)//2 for old,new in zip(image.size, size))
        result = image.crop((x,y,x+size[0],y+size[1]))
    elif operation == "rotate":
        angle = radians(value)
        width = ceil(abs(image.width*cos(angle)) + abs(image.height*sin(angle)))
        height = ceil(abs(image.width*sin(angle)) + abs(image.height*cos(angle)))
        if width*height > MAX_PIXELS:
            raise ValueError("Rotated canvas exceeds 16 megapixels")
        result = image.rotate(value, Image.Resampling.BICUBIC, expand=True)
    elif operation == "gray":
        result = ImageOps.grayscale(image).convert("RGB")
    elif operation == "blur":
        result = image.filter(ImageFilter.GaussianBlur(value))
    elif operation == "noise":
        arr = np.array(image)
        rng = np.random.default_rng(37)
        for i in range(3):
            arr[:,:,i] = np.clip(arr[:,:,i] + rng.normal(0,value,(image.height,image.width)),0,255)
        result = Image.fromarray(arr)
    else:
        raise ValueError(operation)
    buf = BytesIO()
    result.save(buf, format="PNG")
    return result, buf.tell()
