from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import math
S=3; W,H=1280,480
F="/tmp/ci/wv/fonts/"
def num(sz): return ImageFont.truetype(F+"chakra-petch-latin-700-normal.woff", int(sz*S))
def ko(sz,x=False): return ImageFont.truetype(F+("Pretendard-ExtraBold.otf" if x else "Pretendard-Bold.otf"), int(sz*S))
RED=(232,18,40); INK=(255,255,255); SUB=(176,181,189); DIM=(112,117,126); FILL=(19,20,24); LINE=(66,70,78); OFF=(50,53,60)
OKC=(64,214,128); AMB=(255,168,36); BLUE=(96,176,255); GREY=(92,97,104); SILV=(198,202,208); CARB=(26,27,30); SKY=(110,200,255)
TABS=["실시간","변속","런치","고장 코드","타이어","정비","테마"]   # 12/31: 일곱 번째 탭(테마) — 간격 64 → 56
# the left column's cells for each screen: (name, unit). Screens 0 and 1 show gear, speed and revs large, so they get others.
_C=[("기어",""),("속도","km/h"),("RPM",""),("냉각수","°C"),("오일","°C")]
SIDE=[[("RPM",""),("토크","Nm"),("가속 페달","%"),("냉각수","°C"),("오일","°C")],
      [("토크","Nm"),("가속 페달","%"),("냉각수","°C"),("오일","°C")],_C,_C,_C,_C,_C]
class Scr:
    def __init__(s, tab):
        s.im=Image.new("RGB",(W*S,H*S),(7,8,10)); s.d=ImageDraw.Draw(s.im)
        # vignette + carbon weave
        g=Image.new("L",(W,H),0); gd=ImageDraw.Draw(g)
        for r in range(40,0,-1): gd.ellipse((W/2-r*26,H/2-r*13,W/2+r*26,H/2+r*13),fill=int(26*(1-r/40)))
        s.im.paste(Image.merge("RGB",[g.resize((W*S,H*S))]*3).point(lambda v:int(v*1.0)),(0,0)); s.d=ImageDraw.Draw(s.im)
        for i in range(-H,W,12):
            s.d.line(s.P(i,H,i+H,0),fill=(13,14,17),width=2*S)
        for i in range(0,W+H,12):
            s.d.line(s.P(i,0,i-H,H),fill=(10,11,13),width=S)
        if tab<0: return                                # the start screen: no side tabs
        # 12/31: the side tabs are gone (on the car the realtime screen would not give the controller to them); one home
        # button at the top of the left column. Screens are opened from the start screen.
        s.cell(14,12,112,48,12,fill=(25,27,31),outline=LINE,wd=1,tab=False)
        s.text(70,36,"◀ 홈",ko(16,True),INK,"mm")
        # under it (owner: "남는 화면은 알차게 채워 넣어봐"): the car's own live values, the ones this screen does not show large
        # already. The numbers are drawn by the program (native/src/fullscreen/fs_scenes.c kSide - the same order).
        for i,(name,unit) in enumerate(SIDE[tab] if 0<=tab<len(SIDE) else SIDE[-1]):
            y=72+i*78
            s.cell(14,y,112,70,10,fill=(19,20,24),outline=(44,47,54),wd=1,tab=False)
            s.text(24,y+15,name,ko(12),SUB,"lm"); s.text(116,y+15,unit,ko(11),DIM,"rm")
    def P(s,*a): return [v*S for v in a]
    def poly(s,pts,**k):
        if "width" in k: k["width"]=int(k["width"])
        s.d.polygon([(a*S,b*S) for a,b in pts],**k)
    def text(s,x,y,t,f,fill=INK,anchor="la"): s.d.text((x*S,y*S),t,font=f,fill=fill,anchor=anchor)
    def tw(s,t,f): return s.d.textlength(t,font=f)/S
    def cell(s,x,y,w,h,c=14,fill=FILL,outline=LINE,wd=1,tab=True,hl=True):
        pts=[(x,y),(x+w,y),(x+w,y+h-c),(x+w-c,y+h),(x,y+h)]
        s.poly(pts,fill=fill,outline=outline,width=wd*S)
        if hl: s.d.line(s.P(x+2,y+2,x+w-2,y+2),fill=tuple(min(255,v+22) for v in fill),width=S)
        if tab: s.poly([(x+10,y-3),(x+62,y-3),(x+56,y+4),(x+4,y+4)],fill=RED)
    def segbar(s,x,y,w,h,n,on,col,cols=None):
        g=w/n
        for i in range(n):
            x0=x+i*g; c=(cols[i] if cols else col) if i<on else OFF
            k=min(h*0.35,g*0.3); s.poly([(x0+k,y),(x0+g-2,y),(x0+g-2-k,y+h),(x0,y+h)],fill=c)
    def octo(s,cx,cy,ow,oh,c):
        x0,y0=cx-ow/2,cy-oh/2
        return [(x0+c,y0),(x0+ow-c,y0),(x0+ow,y0+c),(x0+ow,y0+oh-c),(x0+ow-c,y0+oh),(x0+c,y0+oh),(x0,y0+oh-c),(x0,y0+c)]
    def edge_segs(s,a,b,cx,cy,cols,inset=6,depth=10):
        (ax,ay),(bx,by)=a,b; L=math.hypot(bx-ax,by-ay); ux,uy=(bx-ax)/L,(by-ay)/L; nx,ny=-uy,ux
        if (cx-ax)*nx+(cy-ay)*ny<0: nx,ny=-nx,-ny
        n=len(cols)
        for i,c in enumerate(cols):
            s0=L*i/n+3; s1=L*(i+1)/n-3
            s.poly([(ax+ux*s0+nx*inset,ay+uy*s0+ny*inset),(ax+ux*s1+nx*inset,ay+uy*s1+ny*inset),
                    (ax+ux*(s1-4)+nx*(inset+depth),ay+uy*(s1-4)+ny*(inset+depth)),(ax+ux*(s0-4)+nx*(inset+depth),ay+uy*(s0-4)+ny*(inset+depth))],fill=c)
    def button(s,x,y,w,h,t,on=False,f=None):
        s.cell(x,y,w,h,10,fill=(52,10,16) if on else (27,29,33),outline=RED if on else LINE,wd=2 if on else 1,tab=False)
        s.text(x+w/2,y+h/2,t,f or ko(15,on),INK if on else SUB,"mm")
    def save(s,name):
        im=s.im
        # bloom: bright, saturated pixels glow
        r,g,b=im.split(); mx=ImageChops.lighter(ImageChops.lighter(r,g),b); mn=ImageChops.darker(ImageChops.darker(r,g),b)
        sat=ImageChops.subtract(mx,mn).point(lambda v:255 if v>90 else 0)
        glow=Image.composite(im,Image.new("RGB",im.size,(0,0,0)),sat).filter(ImageFilter.GaussianBlur(7*S)).point(lambda v:int(v*0.55))
        im=ImageChops.screen(im,glow)
        im.resize((W*2,H*2),Image.LANCZOS).save(name); return name
def gp_car(s,cx,cy,tyrecol):
    bw,bh=124,250; bx,by=cx-bw/2,cy-bh/2+4; d=s.d; P=s.P
    for (tx,ty),k in (((bx-6,cy-70),"FL"),((bx+bw+6,cy-70),"FR"),((bx-6,cy+84),"RL"),((bx+bw+6,cy+84),"RR")):
        d.rounded_rectangle(P(tx-15,ty-33,tx+15,ty+33),radius=6*S,fill=CARB,outline=(48,50,56),width=S)
        d.rounded_rectangle(P(tx-11,ty-27,tx+11,ty+27),radius=7*S,fill=(10,11,13),outline=tyrecol[k],width=3*S)
        for g in range(-18,20,9): d.line(P(tx-7,ty+g,tx+7,ty+g),fill=(58,62,70),width=S)
    d.rounded_rectangle(P(bx,by,bx+bw,by+bh),radius=38*S,fill=GREY,outline=(52,56,62),width=2*S)
    d.pieslice(P(bx+6,by-2,bx+bw-6,by+68),180,360,fill=GREY)
    d.rounded_rectangle(P(bx+8,by+10,bx+30,by+bh-14),radius=10*S,fill=(104,109,116))   # side highlight
    for sx in (-16,16): d.rounded_rectangle(P(cx+sx-6,by+8,cx+sx+6,by+70),radius=2*S,fill=(196,16,34))
    d.rounded_rectangle(P(bx+12,by+70,bx+bw-12,by+bh-24),radius=20*S,fill=(12,13,16))
    d.rounded_rectangle(P(bx+20,by+100,bx+bw-20,by+bh-52),radius=12*S,fill=SILV)
    d.rectangle(P(cx-3,by+100,cx+3,by+bh-52),fill=(196,16,34))
    for sx in (bx+19,bx+bw-19): d.ellipse(P(sx-12,by+10,sx+12,by+34),fill=(236,234,222),outline=SILV,width=2*S)
    for sx in (bx-9,bx+bw+9): d.ellipse(P(sx-9,by+82,sx+9,by+96),fill=(196,16,34))
    d.rounded_rectangle(P(bx-4,by+bh-30,bx+bw+4,by+bh-18),radius=3*S,fill=CARB,outline=(60,62,68),width=S)
    d.rectangle(P(bx-4,by+bh-30,bx+6,by+bh-18),fill=(196,16,34)); d.rectangle(P(bx+bw-6,by+bh-30,bx+bw+4,by+bh-18),fill=(196,16,34))
    for sx in (bx+10,bx+bw-30): d.rounded_rectangle(P(sx,by+bh-12,sx+20,by+bh-3),radius=3*S,fill=(150,10,22),outline=(220,60,70),width=S)
