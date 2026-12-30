import cv2
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity


def compare(a, b):
    if a.size != b.size:
        raise ValueError("Equal dimensions required")
    av, bv = np.asarray(a), np.asarray(b)
    diff = cv2.absdiff(av, bv)
    mse = float(np.mean(np.square(diff, dtype=np.float32), dtype=np.float64))
    changed = int(np.any(diff, axis=2).sum())
    width = min(7, min(a.size))
    # Process channels separately in float32 to bound SSIM working memory.
    scores = [structural_similarity(av[:,:,i].astype(np.float32), bv[:,:,i].astype(np.float32),
               data_range=255, win_size=width if width%2 else width-1) for i in range(3)] if width >= 3 else []
    stats = dict(MSE=mse, PSNR_dB=float(10*np.log10(255**2/mse)) if mse else "∞",
                 MAE=float(diff.mean()), SSIM=float(np.mean(scores)) if scores else None,
                 changed_pixels=changed, changed_percent=100*changed/(a.width*a.height))
    heat = cv2.applyColorMap(diff.max(axis=2), cv2.COLORMAP_INFERNO)
    return stats, Image.fromarray(diff), Image.fromarray(cv2.cvtColor(heat, cv2.COLOR_BGR2RGB))
