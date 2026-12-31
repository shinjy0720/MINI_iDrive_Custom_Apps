import sys; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from PIL import ImageDraw
from gp import *
def rpm_cols(n, shift_frac=0.86):
    out=[]
    for i in range(n):
        f=i/(n-1); out.append(SKY if f<0.42 else BLUE if f<0.7 else AMB if f<shift_frac else RED)
    return out
# ---------- 1 실시간 ----------
def boost():
    s=Scr(0); cx,cy=708,238
    O=s.octo(cx,cy,330,404,74); s.poly(O,fill=(13,14,17),outline=LINE,width=S)
    rpm=4350; n_edge=[8,5,8,5,8,5,8,5]; total=sum(n_edge); cols=rpm_cols(total); lit=round(total*rpm/7000)
    # start bottom-left corner going clockwise: edges 6(left),7,0(top),1,2(right),3,4(bottom),5
    order=[5,6,7,0,1,2,3,4]; k=0
    for e in order:
        a,b=O[e],O[(e+1)%8]; n=n_edge[e]
        cs=[cols[k+i] if k+i<lit else (38,41,47) for i in range(n)]; k+=n
        s.edge_segs(a,b,cx,cy,cs,inset=6,depth=12)
    s.text(cx,cy-112,"RPM",num(16),DIM,"mm")
    s.text(cx,cy-52,"4350",num(84),INK,"mm")
    s.d.line(s.P(cx-92,cy+6,cx+92,cy+6),fill=(48,51,58),width=S)
    s.text(cx-70,cy+30,"기어",ko(13),DIM,"mm"); s.text(cx-70,cy+70,"S3",num(46),RED,"mm")
    s.text(cx+62,cy+30,"속도",ko(13),DIM,"mm"); s.text(cx+62,cy+66,"87",num(46),INK,"mm"); s.text(cx+62,cy+100,"km/h",ko(12),DIM,"mm")
    s.text(cx,cy+142,"● 모든 값 정상",ko(14),OKC,"mm")
    cells=[("터보 부스트","0.82","bar",.55,RED),("공기 연료 비율","13.9","",.5,RED),("엔진 오일 온도","98","°C",.62,RED),("냉각수 온도","92","°C",.58,RED),
           ("점화시기","14.5","deg",.48,RED),("흡기 온도","34","°C",.3,RED),("유압","4.1","bar",.52,RED),("배터리 전압","14.4","V",.74,RED)]
    xs=[150,344,885,1079]; ys=[44,240]
    for i,(nm,v,u,fr,col) in enumerate(cells):
        x=xs[(i%2)+(0 if i<4 else 2)]; y=ys[(i//2)%2]; w,h=186,186
        s.cell(x,y,w,h,16)
        s.text(x+14,y+16,nm,ko(15),SUB)
        s.text(x+14,y+62,v,num(54),INK); 
        if u: s.text(x+w-14,y+136,u,ko(15),DIM,"rs")
        s.segbar(x+14,y+150,w-28,16,10,round(10*fr),col)
    s.text(150,452,"OPTION  게이지 구성 · 단위 · 경고 기준",ko(13),DIM)
    return s.save("gp_boost.png")
# ---------- 2 변속 ----------
def shift():
    s=Scr(1)
    # shift lights row
    n=15; x0=150; w=1116; g=w/n; rpm=6150; lim=6500
    for i in range(n):
        f=i/(n-1); c=(240,240,240) if f<0.4 else AMB if f<0.74 else RED
        on=i<12
        s.poly([(x0+i*g+10,34),(x0+(i+1)*g-4,34),(x0+(i+1)*g-12,56),(x0+i*g+2,56)],fill=c if on else (34,36,42))
    # tach bar 0-7
    N=42; cols=rpm_cols(N,lim/7000); s.cell(150,74,1116,104,18,tab=True)
    s.segbar(168,96,1080,44,N,round(N*rpm/7000),RED,cols)
    for k in range(8):
        x=168+1080*k/7; s.text(x,158,str(k),num(15),DIM if k*1000<lim else RED,"mm")
    xa=168+1080*lim/7000; s.poly([(xa-7,84),(xa+7,84),(xa,96)],fill=INK); s.text(xa,80,"",num(1))
    s.text(1250,92,"×1000 rpm",ko(11),DIM,"rs")
    # hero gear octagon
    cx,cy=708,316; O=s.octo(cx,cy,210,232,48); s.poly(O,fill=(40,9,14),outline=RED,width=2*S)
    s.text(cx,cy-86,"기어",ko(14),SUB,"mm"); s.text(cx,cy+6,"3",num(150),INK,"mm"); s.text(cx,cy+92,"SPORT",num(15),RED,"mm")
    # speed (left), rpm (right)
    s.cell(150,200,430,232,18); s.text(168,216,"속도",ko(16),SUB); s.text(168,250,"112",num(118),INK); s.text(168+s.tw("112",num(118))+12,358,"km/h",ko(20),DIM)
    s.segbar(168,398,394,16,16,7,RED)
    s.cell(836,200,430,232,18); s.text(854,216,"RPM",num(17),SUB); s.text(854,250,"6150",num(104),INK)
    s.text(854,378,"변속 알림",ko(14),DIM)
    for i,v in enumerate(["5000","5500","6000","6500","7000"]):
        s.button(930+i*66,366,60,34,v,on=v=="6500",f=num(15))
    s.text(1248,418,"350 rpm 남음",ko(13),AMB,"rs")
    return s.save("gp_shift.png")
# ---------- 3 런치 ----------
def launch():
    s=Scr(2)
    s.button(150,40,150,44,"0 – 100 km/h",on=True); s.button(310,40,150,44,"100 – 200 km/h"); s.button(1116,40,150,44,"기록 초기화")
    s.text(708,62,"● 측정 중",ko(18,True),AMB,"mm")
    cx,cy=708,250; O=s.octo(cx,cy,470,292,60); s.poly(O,fill=(13,14,17),outline=LINE,width=S)
    for e,cnt in ((0,14),(4,14)):
        a,b=O[e],O[(e+1)%8]; cs=[AMB if (i<9 if e==0 else i>=5) else (38,41,47) for i in range(cnt)]
        s.edge_segs(a,b,cx,cy,cs,inset=7,depth=12)
    s.text(cx-20,cy-8,"4.26",num(150),INK,"mm"); s.text(cx+196,cy+34,"초",ko(30,True),SUB,"mm")
    s.text(cx,cy+92,"최고 기록까지  −0.31 초",ko(15),OKC,"mm")
    # left: speed + trace
    s.cell(150,104,290,292,18); s.text(168,120,"지금 속도",ko(16),SUB); s.text(168,150,"68",num(96),INK); s.text(168+s.tw("68",num(96))+10,236,"km/h",ko(18),DIM)
    gx,gy,gw,gh=168,286,254,92; s.d.rectangle(s.P(gx,gy,gx+gw,gy+gh),outline=(44,47,54),width=S)
    for k in (0.25,.5,.75): s.d.line(s.P(gx,gy+gh*k,gx+gw,gy+gh*k),fill=(30,32,38),width=S)
    pts=[(gx+gw*t/60,gy+gh-gh*0.95*(1-math.exp(-t/22))*0.76) for t in range(0,44)]
    best=[(gx+gw*t/60,gy+gh-gh*0.95*(1-math.exp(-t/19))) for t in range(0,61)]
    s.d.line([(a*S,b*S) for a,b in best],fill=(70,74,82),width=2*S); s.d.line([(a*S,b*S) for a,b in pts],fill=RED,width=3*S)
    s.d.ellipse(s.P(pts[-1][0]-5,pts[-1][1]-5,pts[-1][0]+5,pts[-1][1]+5),fill=INK)
    s.text(gx+gw,gy-6,"회색: 최고 기록",ko(11),DIM,"rs")
    # right: records
    s.cell(976,104,290,292,18); s.text(994,120,"기록",ko(16),SUB)
    s.text(994,150,"최고",ko(14),(255,200,60)); s.text(1248,184,"5.82",num(44),(255,200,60),"rs")
    for i,(a,b) in enumerate([("기록 1","6.04"),("기록 2","5.82"),("기록 3","6.31")]):
        y=214+i*56; s.d.line(s.P(994,y-8,1248,y-8),fill=(44,47,54),width=S); s.text(994,y+6,a,ko(15),SUB); s.text(1248,y+34,b,num(30),INK,"rs")
    # bottom progress 0..100
    s.segbar(150,416,1116,24,40,27,RED,[AMB]*40)
    s.text(150,452,"0",num(14),DIM); s.text(1266,452,"100 km/h",num(14),DIM,"ra"); s.text(708,452,"평평하고 안전한 곳에서만 사용하세요",ko(12),DIM,"ma")
    return s.save("gp_launch.png")
# ---------- 4 고장 코드 ----------
def codes():
    s=Scr(3)
    s.cell(150,44,236,386,18); s.text(168,60,"엔진 고장 코드",ko(17),SUB)
    s.text(168,96,"3",num(110),RED); s.text(168+s.tw("3",num(110))+12,186,"건",ko(24,True),SUB)
    for i,(a,b,c) in enumerate([("현재","1",RED),("대기","1",AMB),("저장됨","1",SUB)]):
        y=236+i*40; s.d.line(s.P(168,y-8,368,y-8),fill=(44,47,54),width=S); s.d.ellipse(s.P(168,y+4,180,y+16),fill=c); s.text(190,y,a,ko(15),SUB); s.text(368,y+22,b,num(22),INK,"rs")
    s.text(168,366,"배터리",ko(14),DIM); s.text(368,402,"12.4 V",num(24),INK,"rs"); s.text(168,392,"읽은 시각 18:49",ko(12),DIM)
    rows=[("120308","과급압 제어: 압력이 너무 낮음","현재",RED),("130108","흡기 VANOS: 위치에 도달하지 못함","대기",AMB),("1B9308","연료 고압: 시동 직후 압력이 낮음","저장됨",SUB),("","","",None)]
    for i,(c,t,st,col) in enumerate(rows):
        y=44+i*80; x=398; w=868
        s.cell(x,y,w,70,14,fill=(46,10,15) if col==RED else FILL,outline=RED if col==RED else LINE,wd=2 if col==RED else 1,tab=bool(c))
        if not c: s.text(x+w/2,y+35,"—",ko(18),(60,64,72),"mm"); continue
        s.text(x+18,y+35,c,num(30),INK,"lm"); s.text(x+170,y+35,t,ko(18),INK,"lm")
        bw=s.tw(st,ko(14,True))+28; s.poly([(x+w-bw-16,y+20),(x+w-16,y+20),(x+w-16,y+44),(x+w-22,y+50),(x+w-bw-16,y+50)],fill=(30,32,37),outline=col,width=2*S)
        s.text(x+w-16-bw/2,y+35,st,ko(14,True),col,"mm")
    s.button(398,378,210,52,"엔진 코드 읽기",on=True); s.button(618,378,150,52,"다음 쪽"); s.text(790,404,"1 / 1 쪽",ko(14),DIM,"lm"); s.button(1086,378,180,52,"코드 지우기")
    return s.save("gp_codes.png")
# ---------- 5 타이어 ----------
def tyres(model='f56',pi=0,out='gp_tyres.png',roof=None,stripe=None):
    s=Scr(4); cx,cy=600,236
    O=s.octo(cx,cy,330,404,74); s.poly(O,fill=(13,14,17),outline=LINE,width=S)
    vals={"FL":("2.4",31,OKC,"앞 왼쪽"),"FR":("2.4",32,OKC,"앞 오른쪽"),"RL":("1.7",30,RED,"뒤 왼쪽"),"RR":("2.3",30,OKC,"뒤 오른쪽")}
    mid=lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2)
    T,Rm,Bm,Lm=mid(O[0],O[1]),mid(O[2],O[3]),mid(O[4],O[5]),mid(O[6],O[7])
    for k,path in (("FR",[T,O[1],O[2],Rm]),("RR",[Rm,O[3],O[4],Bm]),("RL",[Bm,O[5],O[6],Lm]),("FL",[Lm,O[7],O[0],T])):
        for a,b in zip(path,path[1:]):
            s.edge_segs(a,b,cx,cy,[vals[k][2]]*max(2,int(math.hypot(b[0]-a[0],b[1]-a[1])/22)),inset=6,depth=10)
    import cars
    p=cars.PAINTS[model]['paints'][pi]; under,topl=cars.lit(model,tuple(p['rgb']),roof=roof,stripe=stripe)
    k=300*S/1416.0; pad=150*k; cw,chh=(under.height-300)*k/S,(under.width-300)*k/S; top=cy-chh/2+4
    def put(layer):
        l=cars.upright(layer); l=l.resize((int(l.width*k),int(l.height*k)),Image.LANCZOS)
        s.im.paste(l,(int((cx-cw/2)*S-pad),int(top*S-pad)),l); s.d=ImageDraw.Draw(s.im)
    put(under)
    for key,(sx,fy) in (("FL",(-1,0.19)),("FR",(1,0.19)),("RL",(-1,0.80)),("RR",(1,0.80))):
        tx=cx+sx*(cw/2-9); ty=top+chh*fy; col=vals[key][2]
        s.d.rounded_rectangle(s.P(tx-12,ty-27,tx+12,ty+27),radius=7*S,fill=(10,11,13),outline=col,width=3*S)
        for g in range(-18,20,9): s.d.line(s.P(tx-8,ty+g,tx+8,ty+g),fill=(58,62,70),width=S)
    put(topl)
    NAMES={"f56":"3도어 (F56)","f55":"5도어 (F55)","f57":"컨버터블 (F57)","f54":"클럽맨 (F54)","f60":"컨트리맨 (F60)"}
    s.text(1050,452,NAMES[model]+" · "+p["ko"],ko(13),DIM,"ra")
    pos={"FL":(150,44),"RL":(150,250),"FR":(790,44),"RR":(790,250)}
    for k,(x,y) in pos.items():
        v,t,col,name=vals[k]; w,h=262,180; low=col==RED
        s.cell(x,y,w,h,18,fill=(46,10,15) if low else FILL,outline=RED if low else LINE,wd=2 if low else 1)
        s.text(x+16,y+16,name,ko(17),SUB)
        if low: s.text(x+w-16,y+16,"낮음",ko(17,True),RED,"ra")
        s.text(x+16,y+44,v,num(78),INK); s.text(x+22+s.tw(v,num(78)),y+100,"bar",ko(19),SUB)
        s.text(x+w-16,y+100,"%d°C"%t,num(24),BLUE if t<25 else INK,"ra")
        s.segbar(x+16,y+142,w-32,16,12,round(12*(float(v)-1.5)/2.0),col)
        z0=x+16+(w-32)*(2.2-1.5)/2; z1=x+16+(w-32)*(2.8-1.5)/2; s.d.rectangle(s.P(z0,y+162,z1,y+165),fill=(40,120,78))
    sx=1072; s.cell(sx,44,194,386,18); s.text(sx+16,62,"상태",ko(17),SUB)
    s.text(sx+16,92,"뒤 왼쪽",ko(20,True),RED); s.text(sx+16,120,"공기압 낮음",ko(20,True),RED)
    for i,(a,b,cc) in enumerate([("가장 낮음","1.7",RED),("앞뒤 차이","0.7",AMB),("좌우 차이","0.6",AMB),("평균 온도","31°C",INK)]):
        y=170+i*56; s.d.line(s.P(sx+16,y-8,sx+178,y-8),fill=(44,47,54),width=S); s.text(sx+16,y,a,ko(14),SUB); s.text(sx+178,y+32,b,num(26),cc,"rs")
    s.text(sx+16,402,"기준 2.2–2.8 bar",ko(13),SUB); s.text(150,452,"OPTION  단위 · 기준 공기압 · 차 모양 (차종 · 색 · 지붕 · 줄무늬)",ko(13),DIM)
    return s.save(out)
names=[boost(),shift(),launch(),codes(),tyres()]
tyres('f56',1,'gp_tyres_options.png',roof='white',stripe='white')
tyres('f60',3,'gp_tyres_f60.png',roof='black',stripe='white')
import cars
mods=[('f56',0),('f55',4),('f57',0),('f54',0),('f60',3)]
ts=[Image.open(tyres(m,i,'gp_tyres_%s.png'%m)) for m,i in mods]
sh=Image.new('RGB',(1280,(480+12)*5),(40,42,46))
for n,i in enumerate(ts): sh.paste(i.resize((1280,480),Image.LANCZOS),(0,n*492))
sh.save('gp_tyres_models.png')
ims=[Image.open(n) for n in names]; g=24
sheet=Image.new("RGB",(ims[0].width,sum(i.height for i in ims)+g*4),(40,42,46))
y=0
for i in ims: sheet.paste(i,(0,y)); y+=i.height+g
sheet.save("gp_all.png"); print(sheet.size)
