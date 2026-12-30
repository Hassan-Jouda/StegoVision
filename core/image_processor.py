import numpy as np
from PIL import Image


def contour_sample():
    """A deterministic colour field with fine contours for pixel inspection."""
    y, x = np.mgrid[-1:1:640j, -2:2:1440j]
    field = np.sin(2*x + 1.7*y + np.sin(2*y)) + .6*np.cos(3*y-x) + .22*np.sin(5*x+y)
    level = (field - field.min()) / np.ptp(field)
    palette = np.array([[7,22,45],[22,50,92],[35,95,142],[29,157,162],[122,216,188],[227,235,170]])
    positions = np.linspace(0,1,len(palette))
    rgb = np.stack([np.interp(level,positions,palette[:,i]) for i in range(3)],axis=2)
    lines = np.exp(-((np.sin(level*95) / .18)**2))
    return Image.fromarray(np.uint8(np.clip(rgb+lines[:,:,None]*30,0,255)))


def sample():
    y,x = np.mgrid[:768,:1024]
    return Image.fromarray(np.uint8(np.stack((75+55*np.sin(x/140), 126+80*np.cos((y+x)/195),
                                             145+85*np.sin(y/155)),axis=2)))
