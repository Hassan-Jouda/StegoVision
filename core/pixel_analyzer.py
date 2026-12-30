import numpy as np
from PIL import Image


def histograms(image):
    return {k: np.bincount(np.asarray(ch).ravel(), minlength=256).tolist()
            for k, ch in zip(("R","G","B","L"), (*image.split(), image.convert("L")))}


def pixel(image, x, y):
    rgb = image.getpixel((x, y))
    return f"({x}, {y})   RGB {rgb}   L {round(sum(a*b for a,b in zip(rgb,(0.299,0.587,0.114))))}   " + "  ".join(format(v,"08b") for v in rgb)


def plane(image, channel, bit=None):
    layer = image.getchannel(channel) if channel in ("R","G","B") else image.convert("L")
    if bit is None:
        return layer
    return Image.fromarray(((np.asarray(layer) >> bit) & 1) * 255)
