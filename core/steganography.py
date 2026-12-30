"""Public, versioned UTF-8 frames. CRC detects damage. Neither mode encrypts."""
import struct
import zlib
import hashlib
import numpy as np
from PIL import Image

HEADER = struct.Struct(">4sII")
GRID = 96
COMPACT_GRID = 48
LAYOUTS = {
    GRID: (b"SVR1", np.random.default_rng(2601).permutation(GRID * GRID)),
    COMPACT_GRID: (b"SVC1", np.random.default_rng(2602).permutation(COMPACT_GRID * COMPACT_GRID)),
}
COMPACT_BYTES = COMPACT_GRID * COMPACT_GRID // 3 // 8 - HEADER.size


class MessageError(ValueError):
    pass


def capacity(image, robust):
    return max(0, (GRID * GRID // 3 if robust else image.width * image.height * 3) // 8 - HEADER.size)


def packet(message, magic):
    payload = message.encode("utf-8")
    if not payload:
        raise MessageError("Empty message")
    return HEADER.pack(magic, len(payload), zlib.crc32(payload)) + payload


def read_frame(bits, magic):
    if bits.size < HEADER.size * 8:
        raise MessageError("No valid message")
    tag, size, checksum = HEADER.unpack(np.packbits(bits[:HEADER.size*8]).tobytes())
    end = (HEADER.size + size) * 8
    if tag != magic or size == 0 or end > bits.size:
        raise MessageError("No valid message")
    data = np.packbits(bits[HEADER.size*8:end]).tobytes()
    if zlib.crc32(data) != checksum:
        raise MessageError("Message checksum mismatch")
    return data.decode("utf-8")


# Difference between two low-frequency cosine basis functions over each tile.
axis = np.cos(np.pi * (np.arange(8) + 0.5) / 8)
BASIS = ((axis[None, :] - axis[:, None]) / np.sqrt(32)).astype(np.float32)


def field(image, grid):
    side = grid * 8
    gray = image.convert("L").resize((side, side), Image.Resampling.BILINEAR)
    small = np.asarray(gray, dtype=np.float32)
    tiles = small.reshape(grid, 8, grid, 8).transpose(0, 2, 1, 3)
    return (tiles * BASIS).sum(axis=(2, 3)).ravel()


def embed(image, message, robust=False):
    image = image.convert("RGB")
    grid = COMPACT_GRID if len(message.encode("utf-8")) <= COMPACT_BYTES else GRID
    magic, order = LAYOUTS[grid]
    data = packet(message, magic if robust else b"SVL1")
    if len(data) - HEADER.size > capacity(image, robust):
        raise MessageError("Message exceeds capacity")
    bits = np.unpackbits(np.frombuffer(data, np.uint8))
    rgb = np.array(image)
    if robust:
        if min(image.size) < 512:
            raise MessageError("Robust mode requires at least 512 pixels on each side")
        indices = order[:3*len(bits)].reshape(-1, 3)
        target = np.where(bits == 1, 1., -1.)[:, None]
        values = field(image, grid)[indices]
        shifts = np.zeros(grid*grid, np.float32)
        shifts[indices] = target * np.maximum(0, 80 - target * values) / (BASIS**2).sum()
        tiles = shifts.reshape(grid, grid, 1, 1) * BASIS
        delta = tiles.transpose(0, 2, 1, 3).reshape(grid*8, grid*8)
        delta = np.asarray(Image.fromarray(delta).resize(image.size, Image.Resampling.BILINEAR))
        for channel in range(3):
            rgb[:, :, channel] = np.clip(rgb[:, :, channel] + delta, 0, 255)
    else:
        flat = rgb.reshape(-1)
        flat[:bits.size] = (flat[:bits.size] & 254) | bits
    result = Image.fromarray(rgb)
    if extract(result)[0] != message:
        raise MessageError("Verification failed")
    return result


def extract(image):
    rgb = np.asarray(image if image.mode == "RGB" else image.convert("RGB")).reshape(-1)
    header_bits = HEADER.size * 8
    if rgb.size >= header_bits:
        header = np.packbits(rgb[:header_bits] & 1).tobytes()
        tag, size, _ = HEADER.unpack(header)
        if tag == b"SVL1":
            end = header_bits + 8 * size
            if end > rgb.size:
                raise MessageError("Invalid message length")
            return read_frame(rgb[:end] & 1, tag), "LSB"
    for grid in (COMPACT_GRID, GRID):
        magic, order = LAYOUTS[grid]
        groups = field(image, grid)[order].reshape(-1, 3)
        for bits in ((groups > 0).sum(axis=1) >= 2, groups.sum(axis=1) > 0):
            try:
                return read_frame(bits, magic), "Robust"
            except MessageError:
                continue
    raise MessageError("No valid message")


def embed_file(image, path):
    """Attach an arbitrary file to an image using lossless PNG capacity."""
    from pathlib import Path
    from PIL import Image

    path = Path(path)
    name = path.name.encode("utf-8")
    if path.suffix.lower() == ".exe":
        raise MessageError("Executable attachments are not supported. Attach documents or data files only.")
    if path.stat().st_size > image.width * image.height * 3 // 8:
        raise MessageError("File exceeds PNG image capacity")
    payload = path.read_bytes()
    if not name or len(name) > 4096:
        raise MessageError("Filename is too long")
    frame = b"SVF1" + struct.pack(">HI", len(name), len(payload)) + hashlib.sha256(payload).digest() + name + payload
    bits = np.unpackbits(np.frombuffer(frame, dtype=np.uint8))
    rgb = np.array(image.convert("RGB"))
    if bits.size > rgb.size:
        raise MessageError("File exceeds PNG image capacity")
    flat = rgb.reshape(-1)
    flat[:bits.size] = (flat[:bits.size] & 254) | bits
    result = Image.fromarray(rgb)
    restored, _ = extract_file(result)
    if restored != frame:
        raise MessageError("Attached file verification failed")
    return result


def extract_file(image):
    """Return the verified SVF1 frame. The caller chooses a save location."""
    rgb = np.asarray(image.convert("RGB")).reshape(-1)
    header_size = 4 + 2 + 4 + 32
    if rgb.size < header_size * 8:
        raise MessageError("No attached file")
    header = np.packbits(rgb[:header_size * 8] & 1).tobytes()
    magic, name_size, file_size = struct.unpack(">4sHI", header[:10])
    if magic != b"SVF1" or not name_size or name_size > 4096:
        raise MessageError("No attached file")
    end = header_size + name_size + file_size
    if end * 8 > rgb.size:
        raise MessageError("Attached file is truncated")
    frame = np.packbits(rgb[:end * 8] & 1).tobytes()
    digest = frame[10:42]
    if hashlib.sha256(frame[header_size + name_size:]).digest() != digest:
        raise MessageError("Attached file checksum mismatch")
    return frame, frame[header_size:header_size + name_size].decode("utf-8")
