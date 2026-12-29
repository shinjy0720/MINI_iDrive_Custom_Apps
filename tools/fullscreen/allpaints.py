import cars, json
from PIL import Image, ImageDraw, ImageFont
# the HUD's own paints first (their RGB as they are), each name once
seen={}; 
for m in cars.PAINTS:
    for p in cars.PAINTS[m]['paints']:
        seen.setdefault(p['ko'],(p['ko'],p.get('code',''),tuple(p['rgb']),'HUD'))
ADD=[("미드나잇 블랙","A94",(18,19,22)),("미드나잇 블랙 II","",(14,15,18)),("앱솔루트 블랙","B11",(10,10,11)),("에니그매틱 블랙","",(30,26,38)),
("블레이징 레드","B83",(172,22,36)),("코랄 레드","",(196,50,46)),
("딥 블루","B69",(22,36,80)),("스타라이트 블루","B62",(30,52,112)),("라피스럭셔리 블루","C24",(22,28,86)),("코스믹 블루","B13",(20,32,60)),
("라이트닝 블루","A63",(38,60,142)),("트루 블루","B14",(30,72,152)),("카이트 블루","B48",(58,122,192)),("아이스 블루","B28",(172,206,222)),
("정글 그린","C15",(72,86,52)),("옥스포드 그린","B26",(38,60,46)),
("스파이스 오렌지","B23",(202,92,30)),("브릴리언트 코퍼","B60",(162,102,72)),("아이스드 초콜릿","B49",(88,76,68)),("라이트 커피","B19",(178,162,136)),
("레이싱 그레이","",(98,103,110)),("하이클래스 그레이","B43",(72,76,82)),("이클립스 그레이","B24",(58,60,66)),("로열 그레이","A48",(64,68,74)),
("미드나잇 그레이","C12",(48,52,60)),("얼 그레이","C2F",(152,152,148)),("크리스탈 실버","B12",(202,206,210)),
("브리티시 레이싱 그린 II","B22",(24,62,44)),
("칠리 레드 II","",(202,24,34)),("블레이징 블루","C6K",(36,73,128)),("아이시 선샤인 블루","C6L",(150,200,226)),("인디고 선셋 블루","C6F",(44,50,112)),("슬레이트 블루","C70",(96,116,140)),("오션 웨이브 그린","C6M",(58,130,120)),("스모키 그린","",(96,110,96)),("써니 사이드 옐로우","",(250,205,40)),("레전드 그레이","",(120,124,128))]
NEW={'칠리 레드 II','블레이징 블루','아이시 선샤인 블루','인디고 선셋 블루','슬레이트 블루','오션 웨이브 그린','스모키 그린','써니 사이드 옐로우','레전드 그레이'}
ALL=list(seen.values())+[(n,c,r,'신형' if n in NEW else '추가') for n,c,r in ADD if n not in seen]
json.dump([{"ko":n,"code":c,"rgb":list(r),"src":s} for n,c,r,s in ALL],open('all_paints.json','w'),ensure_ascii=False,indent=1)
if __name__=='__main__':
    F='/tmp/ci/wv/fonts/'; f=ImageFont.truetype(F+'Pretendard-Bold.otf',13); f2=ImageFont.truetype(F+'Pretendard-ExtraBold.otf',20)
    cols=11; cw,ch=150,318; rows=(len(ALL)+cols-1)//cols
    sh=Image.new('RGB',(cols*cw+20,rows*ch+50),(10,11,13)); d=ImageDraw.Draw(sh)
    d.text((14,12),"전체 색상 %d종 — 흰색: 기존 HUD 색 / 주황: 추가(2014~2023) / 하늘색: 신형(2024~) 색"%len(ALL),font=f2,fill=(255,255,255))
    for i,(n,c,r,s) in enumerate(ALL):
        im=cars.upright(cars.paint('f56',r)); k=262/im.height; im=im.resize((int(im.width*k),262),Image.LANCZOS)
        x=10+(i%cols)*cw; y=50+(i//cols)*ch
        sh.paste(im,(x+(cw-im.width)//2,y+6),im)
        d.text((x+cw//2,y+284),n,font=f,fill=(255,255,255) if s=='HUD' else (255,190,90) if s=='추가' else (120,200,255),anchor='mm')
        if c: d.text((x+cw//2,y+302),c,font=f,fill=(112,117,126),anchor='mm')
    sh.save('mini_all_colours.png'); print(len(ALL),sh.size)
