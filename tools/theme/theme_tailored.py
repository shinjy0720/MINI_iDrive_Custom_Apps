"""The tailored theme's background (owner 12/31 14:12-14:19): navy herringbone cloth, the hem turned back at the right with
   its stitches, a striped silk lining showing behind it. Our own drawing. Sport: the same at night."""
import numpy as np
from PIL import Image, ImageFilter
W, H = 1440, 540
def background(sport):
    rng = np.random.default_rng(1231)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    def herring(ox=0.0, col=15):
        c = np.floor((xx + ox) / col).astype(int); d = np.where(c % 2 == 0, 1.0, -1.0)
        return (((yy + d * (xx + ox)) % 5) < 2.5).astype(np.float32)
    noise = np.array(Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), dtype=np.float32) / 255 - 0.5
    def cloth(h, base, lift):
        v = base + h * lift + noise * 9
        return np.dstack([v * 0.78, v * 0.90, v * 1.28])                    # navy
    img = cloth(herring(), 25.0, 17.0)
    # the turned hem: its inner edge (toward the cloth) and the lining's edge, both leaning the same way
    e_lin = W - (70 + 300 * (yy / H) ** 1.12)                             # right of this: the lining
    e_hem = e_lin - (120 + 24 * (yy / H))                                  # between the two: the hem
    hem = np.clip((xx - e_hem) / 1.5, 0, 1) * np.clip((e_lin - xx) / 1.5, 0, 1)
    hemc = cloth(herring(7.0, 13), 31.0, 18.0) * (0.92 + 0.10 * np.clip((xx - e_hem) / 180.0, 0, 1))[..., None]
    img = img * (1 - hem[..., None]) + hemc * hem[..., None]
    sh = np.exp(-np.clip(e_hem - xx, 0, None) / 26.0) * (xx < e_hem) * 0.42   # the hem's shadow on the cloth
    img *= (1 - sh)[..., None]
    st = np.abs(xx - (e_hem + 22)) < 1.3; dash = ((yy * 1.0 + xx * 0.5) % 13) < 8.5      # the stitches
    img[st & dash] = np.array([196, 160, 112], np.float32)
    # the lining: stripes that run along its edge; d = how far in from the edge
    d = xx - e_lin; lin = np.clip(d / 1.5, 0, 1)
    seq = [(30, (104, 44, 62)), (5, (214, 176, 126)), (40, (52, 142, 136)), (5, (214, 176, 126)), (46, (196, 96, 66)), (5, (236, 214, 176)),
           (9, (150, 62, 48)), (58, (44, 66, 132)), (22, (206, 162, 104)), (6, (206, 104, 60)), (50, (58, 84, 150)), (5, (236, 214, 176)),
           (38, (188, 88, 62)), (6, (214, 176, 126)), (44, (48, 128, 126)), (8, (104, 44, 62))]
    total = sum(w for w, _ in seq); dm = np.mod(np.clip(d, 0, None), total); col = np.zeros((H, W, 3), np.float32); a = 0
    first = np.clip(d, 0, None) < seq[0][0]
    for w, c in seq:
        m = (dm >= a) & (dm < a + w); col[m] = np.array(c, np.float32); a += w
    col[first] = np.array(seq[0][1], np.float32)
    sheen = 0.72 + 0.40 * np.exp(-((yy - 0.55 * xx + 520) / 150.0) ** 2) + 0.16 * np.sin((yy + xx * 0.3) / 60.0)   # silk: light and fold
    col *= sheen[..., None]; col += ((xx + yy) % 3 < 1)[..., None] * 5.0
    col *= (1 - 0.35 * np.exp(-np.clip(d, 0, None) / 18.0))[..., None]        # the hem's edge shades the lining
    st2 = (np.abs(d - 24) < 1.2) & (((yy + xx * 0.5) % 11) < 7)
    col[st2] = np.array([224, 190, 140], np.float32)
    img = img * (1 - lin[..., None]) + col * lin[..., None]
    vig = 1.0 - 0.42 * (((xx - W * 0.46) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.8)) ** 2)
    img *= np.clip(vig, 0.35, 1)[..., None]
    if sport:                                                               # at night: the cloth nearly black, the lining low
        k = 0.50 + 0.30 * np.exp(-(((xx - W * 0.5) / (W * 0.34)) ** 2 + ((yy - H * 0.4) / (H * 0.8)) ** 2))
        img *= k[..., None]; img[..., 2] += 3
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
