"""Figurative vs abstract and medium (formulas doc §32)."""
import numpy as np, cv2
from PIL import Image
from skimage.color import rgb2lab

YUNET = "/home/claude/models/yunet.onnx"


def faces(img, n=800):
    img = img.convert("RGB"); s = n / max(img.size)
    im = np.asarray(img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS))[:, :, ::-1].copy()
    H, W = im.shape[:2]
    det = cv2.FaceDetectorYN.create(YUNET, "", (W, H), score_threshold=0.6)
    _, f = det.detect(im)
    if f is None:
        return 0, 0.0
    f = [x for x in f if x[2] * x[3] >= (0.02 * min(H, W)) ** 2]
    return len(f), float(sum(x[2] * x[3] for x in f) / (H * W))


def photo_share(img, n=400, b=16):
    """Share of 16px blocks (at 400px) that look photographic: moderate L* spread, many distinct colours, few hard edges."""
    img = img.convert("RGB"); s = n / max(img.size)
    rgb = np.asarray(img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS), float) / 255
    L = rgb2lab(rgb)[..., 0]
    gx, gy = np.gradient(L)
    g = np.hypot(gx, gy)
    q = (rgb * 31).astype(int); key = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
    H, W = L.shape; tot = ph = 0
    for y in range(0, H - b + 1, b):
        for x in range(0, W - b + 1, b):
            l = L[y:y + b, x:x + b]; tot += 1
            if 3 < l.std() < 25 and len(np.unique(key[y:y + b, x:x + b])) > 40 and (g[y:y + b, x:x + b] > 12).mean() < 0.15:
                ph += 1
    return ph / tot if tot else 0.0


def measure(img):
    nf, fa = faces(img)
    return dict(Z_faces=nf, Z_face_area=fa, Z_photo=photo_share(img))
