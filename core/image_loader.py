from pathlib import Path
from PIL import Image, ImageOps

FORMATS = {"PNG", "JPEG", "BMP", "WEBP", "TIFF"}
MAX_PIXELS = 16_000_000


def load_image(path):
    with Image.open(path) as source:
        if source.format not in FORMATS or source.width * source.height > MAX_PIXELS:
            raise ValueError("Unsupported image or image exceeds 16 megapixels.")
        if getattr(source, "n_frames", 1) != 1:
            raise ValueError("Choose a single-frame image.")
        meta = {k: str(v)[:512] for k, v in source.info.items() if not isinstance(v, bytes)}
        meta.update({f"EXIF {k}": str(v)[:512] for k, v in source.getexif().items() if not isinstance(v, bytes)})
        info = dict(name=Path(path).name, format=source.format, file_bytes=Path(path).stat().st_size,
                    source_mode=source.mode, source_dimensions=source.size,
                    source_channels=list(source.getbands()), metadata=meta)
        if source.format == "PNG":
            with open(path, "rb") as stream:
                stream.seek(24)
                info["source_bits_per_sample"] = int.from_bytes(stream.read(1), "big")
        elif source.format == "TIFF":
            info["source_bits_per_sample"] = source.tag_v2.get(258, 1)
        elif source.format in ("JPEG", "WEBP"):
            info["source_bits_per_sample"] = getattr(source, "bits", 8)
        elif source.format == "BMP":
            with open(path, "rb") as stream:
                stream.seek(14)
                core_header = int.from_bytes(stream.read(4), "little") == 12
                stream.seek(24 if core_header else 28)
                info["source_bits_per_pixel"] = int.from_bytes(stream.read(2), "little")
        image = ImageOps.exif_transpose(source).convert("RGBA")
        background = Image.new("RGB", image.size, "white")
        background.paste(image, mask=image.getchannel("A"))
        info.update(width=background.width, height=background.height, pixels=background.width*background.height,
                    working_channels="RGB", working_bits_per_channel=8)
        return background, info
