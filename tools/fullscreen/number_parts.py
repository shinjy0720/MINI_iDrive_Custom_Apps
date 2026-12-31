import sys, json, numpy as np; sys.path.insert(0,'/tmp/deck/tools/fullscreen')
import cars
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
m, out, x0f = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv)>3 else 0.0
g = cars.whole(m); H, W = g.shape; line = g < 150
line[int(H*0.455):int(H*0.545), int(W*0.028):int(W*0.068)] = False
lab, n = ndi.label(~line)
outside = np.zeros(n+1, bool); outside[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True
idx = np.arange(1, n+1); area = ndi.sum(np.ones_like(lab), lab, idx); com = ndi.center_of_mass(np.ones_like(lab), lab, idx)
p = cars.PAINTS[m]['paints'][3]; cars.INTERIOR=False; car = cars.paint(m, tuple(p['rgb'])); im = Image.alpha_composite(Image.new('RGBA', car.size, (9, 10, 13, 255)), car)
Z=2.0; X0=int(W*x0f); crop=im.crop((X0,0,W,H)).resize((int((W-X0)*Z),int(H*Z)),Image.LANCZOS)
d=ImageDraw.Draw(crop); f=ImageFont.truetype('/tmp/ci/wv/fonts/Pretendard-ExtraBold.otf',15); table={}
for i in range(n):
    if outside[i+1] or area[i]<150: continue
    cx,cy=com[i][1]/W,com[i][0]/H
    if cx<x0f: continue
    ys,xs=np.nonzero(lab==i+1); k=np.argmin((ys-com[i][0])**2+(xs-com[i][1])**2)
    X=(xs[k]-X0)*Z; Y=ys[k]*Z
    d.ellipse((X-11,Y-11,X+11,Y+11),fill=(255,220,0,255),outline=(0,0,0,255)); d.text((X,Y),str(i),font=f,fill=(0,0,0,255),anchor='mm')
    table[i]={'cx':round(cx,3),'cy':round(cy,3),'area':int(area[i])}
crop.convert('RGB').save(out); json.dump(table,open(out.replace('.png','.json'),'w')); print(crop.size)
