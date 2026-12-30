import hashlib
from pathlib import Path


def checksum(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def identical(a, b):
    if Path(a).stat().st_size != Path(b).stat().st_size:
        return False
    with open(a, "rb") as left, open(b, "rb") as right:
        while chunk := left.read(1024*1024):
            if chunk != right.read(len(chunk)):
                return False
        return not right.read(1)
