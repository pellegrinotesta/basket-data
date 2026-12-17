import sys,os,glob
from PIL import Image, ImageDraw
REPO=sys.argv[1];RES=os.path.join(REPO,'android/app/src/main/res');ICO=os.path.join(REPO,'docs/icons')
GREEN=(11,59,39,255);ORANGE=(242,96,30,255);WHITE=(255,255,255,255)
def mark(d,cx,cy,s):
    # la T del segnale di timeout, disegnata in un quadrato di lato s centrato in (cx,cy)
    u=s/56;x0=cx-28*u;y0=cy-27*u
    d.rounded_rectangle([x0,y0,x0+56*u,y0+14*u],radius=7*u,fill=WHITE)
    d.rounded_rectangle([x0+21*u,y0,x0+35*u,y0+54*u],radius=7*u,fill=WHITE)
    d.ellipse([cx-5*u,y0+2*u,cx+5*u,y0+12*u],fill=ORANGE)
def icon(size,shape,frac):
    S=size*4;im=Image.new('RGBA',(S,S),(0,0,0,0));d=ImageDraw.Draw(im)
    if shape=='round': d.ellipse([0,0,S-1,S-1],fill=GREEN)
    elif shape=='square': d.rounded_rectangle([0,0,S-1,S-1],radius=int(S*.22),fill=GREEN)
    elif shape=='full': d.rectangle([0,0,S-1,S-1],fill=GREEN)
    mark(d,S/2,S/2,S*frac)
    return im.resize((size,size),Image.LANCZOS)
LEG={'mdpi':48,'hdpi':72,'xhdpi':96,'xxhdpi':144,'xxxhdpi':192}
for dens,px in LEG.items():
    d=os.path.join(RES,'mipmap-'+dens)
    icon(px,'square',.58).save(os.path.join(d,'ic_launcher.png'))
    icon(px,'round',.54).save(os.path.join(d,'ic_launcher_round.png'))
    icon(int(px*108/48),'fg',.38).save(os.path.join(d,'ic_launcher_foreground.png'))
for p in glob.glob(os.path.join(RES,'drawable*','splash.png')):
    w,h=Image.open(p).size;S=2;im=Image.new('RGBA',(w*S,h*S),GREEN);d=ImageDraw.Draw(im)
    mark(d,w*S/2,h*S/2,min(w,h)*S*.26);im.resize((w,h),Image.LANCZOS).convert('RGB').save(p)
# web: icone piene (iOS e Android arrotondano da soli), maskable con margine
icon(180,'full',.58).convert('RGB').save(os.path.join(ICO,'apple-touch-icon.png'))
icon(192,'full',.58).save(os.path.join(ICO,'icon-192.png'))
icon(512,'full',.58).save(os.path.join(ICO,'icon-512.png'))
icon(512,'full',.44).save(os.path.join(ICO,'icon-maskable-512.png'))
icon(32,'square',.66).save(os.path.join(ICO,'favicon-32.png'))
print('ok')
