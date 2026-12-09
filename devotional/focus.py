"""Find where the face is, so crops/zooms keep it in view.

Haar cascades (bundled with opencv 4.x) work on many painted faces, front and side.
If nothing is found we assume the face sits in the upper third (typical for deity art),
so tall pictures are never cropped down to just neck and chest.
"""
import cv2
import numpy as np

_CASCADES = None
DEFAULT_FOCUS = (0.5, 0.30)


def _load():
    global _CASCADES
    if _CASCADES is None:
        d = cv2.data.haarcascades
        _CASCADES = [cv2.CascadeClassifier(d + n) for n in
                     ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml",
                      "haarcascade_profileface.xml")]
    return _CASCADES


def find_focus(im):
    """Return (fx, fy, found, size) - focus point as fractions of the image, and face width fraction."""
    g = np.asarray(im.convert("L"))
    sc = 700 / max(g.shape)
    if sc < 1:
        g = cv2.resize(g, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    g = cv2.equalizeHist(g)
    h, w = g.shape
    min_sz = max(24, int(min(h, w) * 0.07))
    boxes = []
    for i, c in enumerate(_load()):
        for flip in ((False, True) if i == 2 else (False,)):   # profile cascade only sees one direction
            src = cv2.flip(g, 1) if flip else g
            for (x, y, fw, fh) in c.detectMultiScale(src, 1.1, 4, minSize=(min_sz, min_sz)):
                if flip:
                    x = w - x - fw
                boxes.append((x, y, fw, fh))
    # ignore faces in the bottom 40%: usually a false hit on jewellery/hands/feet
    boxes = [b for b in boxes if (b[1] + b[3] / 2) / h < 0.6]
    if not boxes:
        return (*DEFAULT_FOCUS, False, 0.0)
    x, y, fw, fh = max(boxes, key=lambda b: b[2] * b[3])
    return (float((x + fw / 2) / w), float((y + fh / 2) / h), True, float(fw / w))
