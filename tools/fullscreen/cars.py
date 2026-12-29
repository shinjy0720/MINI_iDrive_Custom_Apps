from PIL import Image, ImageFilter
import numpy as np, json, os
HERE=os.path.dirname(os.path.abspath(__file__))
from scipy import ndimage as ndi
src=np.array(Image.open(os.path.join(HERE,'art','mini_topviews_v3.png')).convert('L'))
bands={'f56':(266,604),'f55':(663,1000),'f57':(1058,1395),'f54':(1451,1791),'f60':(1852,2228)}   # the finer drawing (the user, 12/30)
K=2
PAINTS=json.load(open(os.path.join(HERE,'art','hud_colors.json')))
BODY={}
def whole(m):
    """the car as drawn (both sides, nothing mirrored - the user, 12/30), front to the left, x2; the body's axis on the middle row"""
    y0,y1=bands[m]; a=src[y0:y1,300:1530]; dark=a<140
    xs=np.nonzero(dark.any(0))[0]; x0,x1=xs.min(),xs.max()
    span=np.array([ (np.ptp(np.nonzero(r[x0:x1+1])[0]) if r[x0:x1+1].any() else 0) for r in dark])
    body=np.where(span>0.5*(x1-x0))[0]; top,bot=body.min(),body.max()      # the body's edges (the mirrors stand outside them)
    ys=np.nonzero(dark.any(1))[0]; axis=(top+bot)/2.0
    hh=int(max(axis-ys.min(),ys.max()-axis))+3; c=int(round(axis))
    pad=np.full((a.shape[0]+2*hh,a.shape[1]),255,np.uint8); pad[hh:hh+a.shape[0]]=a
    h=pad[c:c+2*hh+1, max(0,x0-4):x1+5]
    BODY[m]=((top-c+hh)/float(h.shape[0]),(bot-c+hh)/float(h.shape[0]))     # the body's side edges, as fractions of the height
    return np.array(Image.fromarray(h).resize((h.shape[1]*K,h.shape[0]*K),Image.LANCZOS))
def half(m): return whole(m)
def shade(c,f): return tuple(int(max(0,min(255,v*f))) for v in c)
ROOFS={'black':(20,21,24),'white':(236,236,232),'silver':(176,180,186),'red':(214,22,38)}
STRIPES={'white':(240,240,236),'black':(22,23,26),'silver':(176,180,186),'red':(214,22,38)}
INTERIOR=False   # the finer drawing shows the cabin through the glass by itself
CABIN='dark'     # the cabin is left as the drawing, only the body takes colour (the user, 12/30): 'dark' smoked glass with light lines, 'paper' as drawn, None = painted parts
_TPL=None
def interior_template():
    global _TPL
    if _TPL is None:
        global LAST
        keep=LAST if 'LAST' in globals() else None
        paint('f57',(34,34,37)); f=LAST['flat']; g=LAST['green']
        seat=(np.abs(f-np.array((52,48,46),np.float32)).sum(2)<2)
        f=f.copy(); f[seat]=(96,88,80)            # seats a little lighter, to read through the glass
        _TPL=(f,g)
        if keep is not None: LAST=keep
    return _TPL
def paint(m,rgb,roof=None,stripe=None,spoiler=None):
    g=whole(m); H,W=g.shape; line=g<150
    # no emblem: the bonnet's badge area cleared
    bx0,bx1,by0,by1=int(W*0.028),int(W*0.068),int(H*0.455),int(H*0.545); line[by0:by1,bx0:bx1]=False
    if m=='f55':                                          # the lower tail lamp's outline has a gap in the drawing: closed here
        box=np.zeros_like(line); box[int(H*0.70):,int(W*0.88):]=True; line=line|(ndi.binary_dilation(line,iterations=1)&box)
    lab,n=ndi.label(~line)
    outside=np.zeros(n+1,bool); outside[np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]]))]=True; outside[0]=False
    sil=ndi.binary_fill_holes(~outside[lab] | line) & ~ndi.binary_dilation(outside[lab],iterations=1) | (line & ~outside[lab])
    sil=ndi.binary_fill_holes(~outside[lab])
    lum=0.3*rgb[0]+0.59*rgb[1]+0.11*rgb[2]
    roofc=(236,236,232) if lum<70 else (20,21,24)
    if roof=='body': roofc=tuple(rgb)
    elif isinstance(roof,tuple): roofc=roof
    elif roof: roofc=ROOFS[roof]
    GLASS=(50,62,78); LAMP=(244,242,226); TAIL=(255,36,48); DARK=(18,19,22); SEAT=(52,48,46)
    out=np.zeros((H,W,3),np.float32); out[:]=rgb
    idx=np.arange(1,n+1); area=ndi.sum(np.ones_like(lab),lab,idx); com=ndi.center_of_mass(np.ones_like(lab),lab,idx)
    cx=np.array([c[1]/W for c in com]); cy=np.array([c[0]/H for c in com])
    PILLAR=(16,17,20)
    out_d=ndi.binary_dilation(outside[lab],iterations=14)
    edge=np.zeros(n+1,bool); edge[np.unique(lab[out_d])]=True            # regions at the car's outline: body
    inner=[i for i in range(n) if not outside[i+1] and not edge[i+1]]
    def touching(mask,it=14):
        t=np.zeros(n+1,bool); t[np.unique(lab[ndi.binary_dilation(mask,iterations=it)])]=True; return t
    roofz=[i for i in inner if 0.48<cx[i]<0.78 and abs(cy[i]-0.5)<0.08]
    roof=max(roofz,key=lambda i:area[i]) if roofz and m!='f57' else None
    wsz=[i for i in inner if 0.27<cx[i]<0.42 and abs(cy[i]-0.5)<0.1]
    ws=max(wsz,key=lambda i:area[i]) if wsz else None
    green=set()
    if roof is not None:
        t=touching(lab==roof+1); green|={i for i in inner if t[i+1] and i!=roof}
        ry,rx=np.nonzero(lab==roof+1); bx0,bx1,by0,by1=rx.min()/W,rx.max()/W,ry.min()/H,ry.max()/H
        green|={i for i in inner if i!=roof and bx0<cx[i]<bx1 and by0<cy[i]<by1}
    if ws is not None:
        t=touching(lab==ws+1); green|={i for i in inner if t[i+1] and cx[i]<0.45 and i!=roof}; green.add(ws)
    if m=='f57': green|={i for i in inner if 0.27<cx[i]<0.90 and 0.16<cy[i]<0.84}
    special={}; roof2=None
    if roof is not None:
        ctr=sorted([i for i in inner if i!=roof and cx[i]>cx[roof]+0.12 and abs(cy[i]-0.5)<0.03 and area[i]>0.005*H*W],key=lambda i:cx[i])
        for i in ctr: green.discard(i)
        roof2=None
        if m=='f60' and len(ctr)>1: roof2=ctr[0]; ctr=ctr[1:]      # Countryman: the panel with the aerial is roof, the spoiler comes after it
        if ctr:                                        # the roof spoiler: black, or the body's / the roof's colour (the user, 12/30)
            special[ctr[0]]=PILLAR if spoiler in (None,'black') else tuple(rgb) if spoiler=='body' else roofc if spoiler=='roof' else tuple(spoiler)
        if ctr:                                        # behind the spoiler: the rear window's panes, small pieces by it are trim
            t=touching(lab==ctr[0]+1)
            for i in inner:
                if t[i+1] and i not in (roof,ctr[0]) and cx[i]>cx[ctr[0]]-0.02:
                    green.discard(i); special[i]=GLASS if area[i]>0.003*H*W else PILLAR
        if m=='f54':                                   # Clubman (the user, 12/30, by the numbered picture)
            for i in inner:
                sd=min(cy[i],1-cy[i])
                if 0.76<cx[i]<0.85 and 0.14<sd<0.26 and area[i]>0.0015*H*W: special[i]=GLASS      # third side window (pane in its frame)
                if 0.72<cx[i]<0.76 and 0.15<sd<0.21 and area[i]>0.0008*H*W: special[i]=GLASS      # the pane ahead of it
                if 0.86<cx[i]<0.885 and 0.19<sd<0.23 and area[i]>0.001*H*W: special[i]=PILLAR      # no. 15: the rear pillar
                if 0.89<cx[i]<0.915 and 0.21<sd<0.26 and area[i]<0.003*H*W: special[i]=GLASS      # no. 21: glass by the lamp
        if m=='f55':                                   # 5-door (the user, 12/30, by the numbered picture)
            for i in inner:
                sd=min(cy[i],1-cy[i])
                if 0.78<cx[i]<0.82 and 0.175<sd<0.21 and area[i]>1200: special[i]=GLASS            # nos. 20, 21: rear side glass
                if 0.735<cx[i]<0.765 and 0.15<sd<0.18 and area[i]<900: special[i]=PILLAR           # no. 17: the pillar
                if 0.835<cx[i]<0.86 and 0.25<sd<0.275 and area[i]<400: special[i]=PILLAR            # the small corner by the rear window
        if m=='f60':                                   # Countryman (same)
            for i in inner:
                sd=min(cy[i],1-cy[i])
                if 0.785<cx[i]<0.825 and 0.165<sd<0.20 and area[i]>3000: special[i]=GLASS          # no. 20: rear side glass
                if 0.86<cx[i]<0.90 and 0.195<sd<0.235 and area[i]<2500: special[i]=PILLAR          # nos. 23, 24: the rear pillar
    elif m=='f57':
        st=[i for i in inner if cx[i]>0.82 and abs(cy[i]-0.5)<0.03 and area[i]>0.02*H*W]
        if st: special[max(st,key=lambda i:area[i])]=PILLAR   # the folded soft top
    for i in range(n):
        if outside[i+1]: continue
        side=min(cy[i],1-cy[i])
        if area[i]<700 and side<0.095 and 0.45<cx[i]<0.78: special[i]=PILLAR                       # door handles
        if 600<area[i]<3200 and side<0.13 and 0.74<cx[i]<0.88:
            ys_,xs_=np.nonzero(lab==i+1)
            if np.ptp(xs_)<4.5*max(1,np.ptp(ys_)): special[i]=PILLAR                                 # fuel filler flap (where the drawing has it)
    if m=='f60':                                       # Countryman, the other side: nos. 202, 213 are body, only the handle itself is black
        for i in range(n):
            if not outside[i+1] and cy[i]>0.9 and 0.745<cx[i]<0.775: special.pop(i,None)
    if m=='f57':                                       # Convertible: the strip inside the door top (no. 33, both sides) is glass
        for i in inner:
            if 0.48<cx[i]<0.53 and 0.14<min(cy[i],1-cy[i])<0.175 and area[i]>4000: special[i]=GLASS
    if m=='f60':                                       # Countryman (the user, 12/30, by the numbered picture)
        for i in range(n):
            if outside[i+1] or cy[i]>0.13: continue
            if 0.74<cx[i]<0.762 and cy[i]<0.06: special.pop(i,None)                                  # no. 4: body
            if 0.775<cx[i]<0.80 and 0.065<cy[i]<0.09: special.pop(i,None)                            # no. 16: not the flap
            if 0.812<cx[i]<0.842 and 0.075<cy[i]<0.118 and area[i]>300: special[i]=PILLAR             # nos. 18, 24: the fuel filler flap
    # whatever lies inside the cabin's outline and is still unnamed (wipers, cowl, slivers between two lines): dark trim
    gm=np.isin(lab,[i+1 for i in green]+[i+1 for i in special]+([roof+1] if roof is not None else []))
    hull=ndi.binary_fill_holes(ndi.binary_closing(gm,iterations=8))
    inhull=ndi.sum(hull,lab,idx)
    for i in inner:
        if i not in green and i not in special and i!=roof and inhull[i]>0.6*area[i] and area[i]<0.004*H*W: special[i]=PILLAR
    if m=='f60' and roof is not None:                  # Countryman: behind the sunroof the roof is one panel
        for i in list(green):
            if 0.655<cx[i]<bx1+0.2 and by0<cy[i]<by1 and (roof2 is None or cx[i]<cx[roof2]+0.06) and area[i]<0.004*H*W: special[i]=roofc
    if roof is not None:                               # roof rails: long thin pieces on the roof
        for i in list(green):
            if bx0<cx[i]<bx1 and by0<cy[i]<by1:
                ys_,xs_=np.nonzero(lab==i+1)
                if np.ptp(xs_)>8*max(1,np.ptp(ys_)): special[i]=PILLAR
    cabin=sorted(green)
    hl,hn=ndi.label(hull); HULL=hl==(1+int(np.argmax(ndi.sum(hull,hl,np.arange(1,hn+1))))) if hn else hull   # the cabin itself, not the handles
    tc=[i for i in range(n) if not outside[i+1] and cx[i]>0.895 and 0.23<abs(cy[i]-0.5)<0.40 and area[i]<0.006*H*W]
    tmaxx=max([cx[i] for i in tc if area[i]>=300]) if tc else 0
    tails={i for i in tc if cx[i]>=tmaxx-0.036}           # the rear-most pieces: the lamp itself, not the trim by the rear window
    if m=='f60':                                          # Countryman: the outer corner pieces (nos. 30, 166) are body (the user, 12/30)
        for i in [i for i in tails if cx[i]>0.957]: tails.discard(i)
    if m=='f54':                                          # Clubman: only the rear-most pieces are the lamps; the arc by the rear window is trim
        for i in [i for i in tails if cx[i]<tmaxx-0.015]: tails.discard(i); special[i]=PILLAR
    if m in ('f55','f56'):                                # the thin strip by the rear window is trim, not a lamp (the user, 12/30)
        for i in [i for i in tails if abs(cy[i]-0.5)<0.30]: tails.discard(i); special[i]=PILLAR
    b0,b1=BODY[m]; rows=np.arange(H)[:,None]/float(H)
    beyond=ndi.sum(((rows<b0+0.004)|(rows>b1-0.004))&np.ones((H,W),bool),lab,idx)
    caps={i for i in range(n) if not outside[i+1] and 0.3<cx[i]<0.48 and 150<area[i]<4000 and (cy[i]<b0+0.03 or cy[i]>b1-0.03)}   # the mirrors stand at the body's side edge
    col=np.zeros((n+1,3),np.float32); col[:]=rgb
    for i in range(n):
        if outside[i+1]: continue
        c=rgb
        if i in green:
            big=area[i]>(0.0022 if m=='f54' else 0.006)*H*W   # Clubman: the third side windows are small pieces
            c=(SEAT if m=='f57' and 0.40<cx[i]<0.80 else GLASS) if big else PILLAR
        if i==roof or (roof is not None and i==roof2): c=roofc
        if i in special: c=special[i]
        if 0.07<cx[i]<0.15 and abs(cy[i]-0.5)>0.22 and area[i]<0.03*H*W: c=LAMP   # the lamp itself; the corner under it and the nose are body (the user, 12/30)
        if i in tails: c=TAIL
        if i in caps: c=PILLAR                                             # door mirrors: black on every car (the user, 12/30)
        col[i+1]=c
    global LAST
    LAST={'tail':(col[lab]==np.array(TAIL,np.float32)).all(2)&~line, 'head':(col[lab]==np.array(LAMP,np.float32)).all(2)&~line}
    out=col[lab]
    glassm=(col[lab]==np.array(GLASS,np.float32)).all(2)&~line
    greenm=np.isin(lab,[i+1 for i in green])
    if m!='f57' and INTERIOR and roof is not None:
        tpl,tg=interior_template()
        ty,tx=np.nonzero(tg); ty0,ty1=ty.min(),ty.max(); TH,TW=tg.shape
        gy,gx=np.nonzero(greenm); ry,rx=np.nonzero(lab==roof+1)
        # template: front seats begin .. rear seats end  ->  this car: roof front .. roof rear; across: cabin width to cabin width
        ax=(0.86-0.42)*TW/float(rx.max()-rx.min()); bx=0.42*TW-ax*rx.min()
        ay=(ty1-ty0)/float(gy.max()-gy.min()); by=ty0-ay*gy.min()
        yy_,xx_=np.nonzero(glassm)
        sx=np.clip((ax*xx_+bx).astype(int),0,TW-1); sy=np.clip((ay*yy_+by).astype(int),0,TH-1)
        inside=tpl[sy,sx]
        tint=np.array((70,96,122),np.float32)
        out[yy_,xx_]=inside*0.78+tint*0.22
        # a soft reflection across the glass
        refl=np.clip(1-np.abs(((xx_*0.8+yy_)%(W*0.22))/(W*0.22)-0.5)*5,0,1)*0.10
        out[yy_,xx_]=out[yy_,xx_]*(1-refl[:,None])+255*refl[:,None]
    LAST.update(flat=out.copy(),green=greenm)
    tmk=LAST['tail']; ring=ndi.binary_dilation(tmk,iterations=9)&~tmk&~outside[lab]
    out[ring]=PILLAR                                   # the tail lamps' surround: black
    LAST['tailring']=ring
    if stripe:
        ws=[i for i in cabin if cx[i]<0.42]
        wx=np.nonzero((lab==max(ws,key=lambda i:area[i])+1).any(0))[0].min() if ws else int(W*0.27)
        yy_,xx_=np.mgrid[0:H,0:W]
        band=(np.abs(np.abs(yy_-H/2.0)-H*0.085)<H*0.034)&(xx_>W*0.012)&(xx_<wx+int(W*0.02))
        bodym=(np.abs(out-np.array(rgb,np.float32)).sum(2)<2)&~outside[lab]
        bodym=ndi.binary_closing(bodym|(line&ndi.binary_dilation(bodym,iterations=2)),iterations=3)
        out[band&bodym]=stripe if isinstance(stripe,tuple) else STRIPES[stripe]
    # lines take a darker tone of what they border (nearest region colour)
    near=ndi.distance_transform_edt(line|outside[lab],return_distances=False,return_indices=True)
    base=out[near[0],near[1]]
    out=np.where(line[...,None],base*0.42,out)
    # soft body shading: lighter along the centre line, darker to the sides
    yy=np.abs(np.linspace(-1,1,H))[:,None]; sh=1.10-0.30*yy**2.2
    xx=np.linspace(0,1,W)[None,:]; sh=sh*(1.0+0.06*np.cos(xx*np.pi))
    out=np.clip(out*sh[...,None],0,255)
    if CABIN:
        keep=HULL&~LAST['tail']&~LAST['tailring']
        v=np.clip((235.0-g.astype(np.float32))/170.0,0,1)[...,None]          # the drawing's own line, with its soft edge
        if CABIN=='dark':                                 # glass: a blue tint that deepens to the rear, the cabin's lines seen through it, light sliding across
            yy_,xx_=np.mgrid[0:H,0:W].astype(np.float32)
            depth=np.clip((xx_/W-0.25)/0.7,0,1)[...,None]
            tintc=np.array((34,52,74),np.float32)*(1-depth)+np.array((14,22,34),np.float32)*depth
            cab=tintc*(1-v*0.62)+np.array((150,172,200),np.float32)*v*0.62
            d=(xx_*0.55+yy_)/float(H)
            refl=np.clip(1-np.abs(((d+0.18)%0.62)/0.62-0.5)*7.0,0,1)**1.5*0.20+np.clip(1-np.abs(((d+0.31)%0.62)/0.62-0.5)*22.0,0,1)*0.12
            rim=np.clip(1-ndi.distance_transform_edt(HULL)/(0.03*H),0,1)**2*0.16       # the glass catches light along its edge
            a_=np.clip(refl+rim,0,0.4)[...,None]
            cab=cab*(1-a_)+np.array((225,236,250),np.float32)*a_
        else: cab=np.repeat(g.astype(np.float32)[...,None],3,2)
        out=np.where(keep[...,None],cab,out)
    rgba=np.dstack([out,np.where(sil,255,0)]).astype(np.uint8)
    im=Image.fromarray(rgba,'RGBA')
    a=im.split()[3].filter(ImageFilter.GaussianBlur(1.2)); im.putalpha(a)
    return im
def upright(im,px_per_src=None,length=None):
    im=im.rotate(-90,expand=True,resample=Image.BICUBIC)      # front (left) -> up
    return im
if __name__=='__main__':
    for m in bands:
        g=whole(m); print(m,g.shape)
    cols=15; cw,ch=150,330
    rows=list(PAINTS)
    sheet=Image.new('RGB',(cols*cw+90,len(rows)*ch+20),(10,11,13))
    from PIL import ImageDraw, ImageFont
    d=ImageDraw.Draw(sheet); f=ImageFont.truetype('/tmp/ci/wv/fonts/Pretendard-Bold.otf',13); f2=ImageFont.truetype('/tmp/ci/wv/fonts/Pretendard-ExtraBold.otf',18)
    for r,m in enumerate(rows):
        d.text((10,r*ch+150),m.upper(),font=f2,fill=(255,255,255))
        for c,p in enumerate(PAINTS[m]['paints']):
            im=upright(paint(m,tuple(p['rgb']))); s=250/ (1432.0) ; im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
            x=90+c*cw+(cw-im.width)//2; y=r*ch+6+(296-im.height)//2
            sheet.paste(im,(x,y),im); d.text((90+c*cw+cw//2,r*ch+314),p['ko'],font=f,fill=(176,181,189),anchor='mm')
    sheet.save('cars_sheet.png'); print(sheet.size)

def lit(m,rgb,roof=None,stripe=None,under=(150,190,255),glow_only=False):
    """the painted car with headlamps glowing, tail lamps lit red and a soft light under the car; front to the left, padded"""
    car=paint(m,rgb,roof=roof,stripe=stripe); W,H=car.size; P=150
    cv=Image.new('RGBA',(W+2*P,H+2*P),(0,0,0,0))
    a=Image.new('L',cv.size,0); a.paste(car.split()[3],(P,P))
    def layer(mask,col,gain):
        m_=mask.point(lambda v:int(min(255,v*gain))); l=Image.new('RGBA',cv.size,col+(0,)); l.putalpha(m_); return l
    # light under the car: the outline spread out, strongest right at the body
    u1=a.filter(ImageFilter.GaussianBlur(46)); u2=a.filter(ImageFilter.GaussianBlur(16))
    cv=Image.alpha_composite(cv,layer(u1,under,0.75)); cv=Image.alpha_composite(cv,layer(u2,under,0.55))
    under_=cv; cv=Image.new('RGBA',cv.size,(0,0,0,0))
    if not glow_only: cv.paste(car,(P,P),car)
    from PIL import ImageDraw
    def blobs(pts,col,r,blur,gain,stretch=1.0):
        g=Image.new('L',cv.size,0); d=ImageDraw.Draw(g)
        for x,y in pts: d.ellipse((P+x-r*stretch,P+y-r,P+x+r*stretch,P+y+r),fill=255)
        return layer(g.filter(ImageFilter.GaussianBlur(blur)),col,gain)
    def from_mask(mk,col,blur,gain,grow=0):
        g=Image.new('L',cv.size,0); mm=Image.fromarray((mk*255).astype(np.uint8))
        if grow: mm=mm.filter(ImageFilter.MaxFilter(grow))
        g.paste(mm,(P,P)); return layer(g.filter(ImageFilter.GaussianBlur(blur)),col,gain)
    hm,tm=LAST['head'],LAST['tail']
    # the light comes out of the lamps themselves: wide soft halo, tighter glow, bright core
    cv=Image.alpha_composite(cv,from_mask(hm,(255,248,215),30,1.15,7))
    cv=Image.alpha_composite(cv,from_mask(hm,(255,252,232),10,1.1,3))
    cv=Image.alpha_composite(cv,from_mask(hm,(255,255,255),3,0.85))
    cv=Image.alpha_composite(cv,from_mask(tm,(255,24,36),34,2.0,9))
    cv=Image.alpha_composite(cv,from_mask(tm,(255,40,52),12,1.8,5))
    cv=Image.alpha_composite(cv,from_mask(tm,(255,150,150),3,0.9))
    rg=Image.new('L',cv.size,0); rg.paste(Image.fromarray((LAST['tailring']*235).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),(P,P))
    blk=Image.new('RGBA',cv.size,(12,13,15,0)); blk.putalpha(rg); cv=Image.alpha_composite(cv,blk)   # the black surround stays visible over the glow
    return under_,cv
