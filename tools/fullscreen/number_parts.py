"""A model's left half with a number on each piece, for pointing at parts: python3 number_parts.py <model> <out.png>"""
import sys, json, numpy as np, cars
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
m, out = sys.argv[1], sys.argv[2]
g = cars.whole(m); H, W = g.shape; line = g < 150
line[int(H*0.455):int(H*0.545), int(W*0.028):int(W*0.068)] = False
lab, n = ndi.label(~line)
outside = np.zeros(n+1, bool); outside[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True
idx = np.arange(1, n+1); area = ndi.sum(np.ones_like(lab), lab, idx); com = ndi.center_of_mass(np.ones_like(lab), lab, idx)
p = cars.PAINTS[m]['paints'][3]; car = cars.paint(m, tuple(p['rgb'])); im = Image.alpha_composite(Image.new('RGBA', car.size, (9, 10, 13, 255)), car)
X0, Y0 = int(W*0.26), int(H*0.44); picks = []
for i in range(n):
    if outside[i+1] or area[i] < 260: continue
    cx, cy = com[i][1]/W, com[i][0]/H
    if cx < 0.27 or cy < 0.47: continue
    ys, xs = np.nonzero(lab == i+1); k = np.argmin((ys-com[i][0])**2+(xs-com[i][1])**2); picks.append((cx, cy, int(xs[k]), int(ys[k]), i+1))
picks.sort(key=lambda t: (round(t[0]*16), t[1]))
Z = 1.5; crop = im.crop((X0, Y0, W, H)); crop = crop.resize((int(crop.width*Z), int(crop.height*Z)), Image.LANCZOS).rotate(-90, expand=True)
d = ImageDraw.Draw(crop); f = ImageFont.truetype('/tmp/ci/wv/fonts/Pretendard-ExtraBold.otf', 20); table = {}
for num, (cx, cy, px, py, rid) in enumerate(picks, 1):
    X = crop.width-(py-Y0)*Z; Y = (px-X0)*Z
    d.ellipse((X-14, Y-14, X+14, Y+14), fill=(255, 220, 0, 255), outline=(0, 0, 0, 255), width=2); d.text((X, Y), str(num), font=f, fill=(0, 0, 0, 255), anchor='mm')
    table[num] = {'region': rid, 'cx': round(cx, 3), 'side': round(min(cy, 1-cy), 3), 'area': int(area[rid-1])}
crop.convert('RGB').save(out); json.dump(table, open(out.replace('.png', '.json'), 'w'), indent=0); print(m, len(picks), crop.size)
