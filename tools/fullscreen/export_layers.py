"""Car layers for the simulator / the on-car renderer: per model body, roof, stripe (grey shade + coverage), fixed parts, glows.
    python3 export_layers.py <out dir>     (front up, 600 px for the 3-door's length)"""
import sys, os, json, numpy as np
from PIL import Image
import cars
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
K=600/1400.0; P=150; G=1.2
def arr(im): return np.asarray(im).astype(np.float32)
meta={}
for m in cars.bands:
    hi,lo=(200,200,200),(100,100,100); R0=(90,90,90)
    A=arr(cars.paint(m,hi,roof=R0)); B=arr(cars.paint(m,lo,roof=R0))
    alpha=A[...,3]
    bshade=(A[...,0]-B[...,0])/100.0                       # body: shade x coverage
    R1=arr(cars.paint(m,lo,roof=(190,190,190))); rshade=(R1[...,0]-B[...,0])/100.0
    S1=arr(cars.paint(m,lo,roof=R0,stripe=(220,220,220))); S0=arr(cars.paint(m,lo,roof=R0,stripe=(120,120,120)))
    sshade=(S1[...,0]-S0[...,0])/100.0
    P1=arr(cars.paint(m,lo,roof=R0,spoiler=(190,190,190))); P0=arr(cars.paint(m,lo,roof=R0,spoiler=(90,90,90))); pshade=(P1[...,0]-P0[...,0])/100.0
    fixed=P0[...,:3]-np.array(lo,np.float32)*bshade[...,None]-np.array(R0,np.float32)*rshade[...,None]-90.0*pshade[...,None]
    def tint(shade):
        cov=np.clip(shade*4,0,1)*alpha/255.0
        g=np.clip(shade/G*255,0,255)
        return Image.fromarray(np.dstack([g,g,g,cov*255]).astype(np.uint8),'RGBA')
    fcov=np.clip(1-np.clip((bshade+rshade+pshade)*4,0,1),0,1)*alpha/255.0
    layers={'body':tint(bshade),'stripe':tint(sshade),     # only the body takes colour: no roof or spoiler layer
            
            'fixed':Image.fromarray(np.dstack([np.clip(fixed,0,255),fcov*255]).astype(np.uint8),'RGBA')}
    under,top=cars.lit(m,lo,roof=R0,under=(255,255,255),glow_only=True)
    W,H=A.shape[1],A.shape[0]
    for n,im in layers.items():
        c=Image.new('RGBA',(W+2*P,H+2*P),(0,0,0,0)); c.paste(im,(P,P)); layers[n]=c
    layers['under']=under; layers['top']=top
    for n,im in layers.items():
        im=cars.upright(im); im=im.resize((round(im.width*K),round(im.height*K)),Image.LANCZOS)
        im.save(os.path.join(out,'%s_%s.png'%(m,n)),optimize=True)
    meta[m]={'w':round((H+2*P)*K),'h':round((W+2*P)*K),'pad':round(P*K),'len':round(W*K),'wid':round(H*K),'bw':round(H*(cars.BODY[m][1]-cars.BODY[m][0])*K)}
    print(m,meta[m])
json.dump({'gain':G,'cars':meta,'paints':json.load(open(os.path.join(cars.HERE,'all_paints.json')))},open(os.path.join(out,'cars.json'),'w'),ensure_ascii=False)
