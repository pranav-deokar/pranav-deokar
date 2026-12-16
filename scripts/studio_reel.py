"""Render a real animated GIF of original repository project screenshots."""
from pathlib import Path
import base64, io, re
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"studio"/"art"
OUT=ROOT/"assets"/"studio"
W,H,FPS=800,400,12
BLACK=(5,5,5)
GOLD=(200,155,60)
IVORY=(242,239,232)
DIM=(167,162,154)

def media(name):
    s=(ART/name).read_text(encoding="utf-8")
    uri=re.search(r'href="data:image/[^;]+;base64,([^"]+)"',s)
    if not uri: raise ValueError("Missing media "+name)
    img=Image.open(io.BytesIO(base64.b64decode(uri.group(1)))).convert("RGB")
    return ImageOps.colorize(ImageOps.grayscale(img),(9,8,6),(233,213,164))

def font(size,mono=False,bold=False):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf" if mono else ("/usr/share/fonts/truetype/lato/Lato-Black.ttf" if bold else "/usr/share/fonts/truetype/lato/Lato-Regular.ttf")
    try: return ImageFont.truetype(p,size)
    except OSError: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)

def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def shot(img,crop,title,sub,number,progress,seconds):
    t=smooth(progress)
    bg=Image.new("RGB",(W,H),BLACK)
    d=ImageDraw.Draw(bg)
    d.text((30,15),"PRANAV DEOKAR / SELECTED WORK",font=font(11,True),fill=GOLD)
    d.text((770,15),f"{number} / 02",font=font(11,True),fill=GOLD,anchor="ra")
    d.line((30,37,770,37),fill=(72,55,28))
    x0,y0,x1,y1=crop
    cw,ch=x1-x0,y1-y0
    scale=1+.06*t
    nw,nh=cw/scale,ch/scale
    cx=(x0+x1)/2+(t-.5)*cw*.025
    cy=(y0+y1)/2
    box=(round(cx-nw/2),round(cy-nh/2),round(cx+nw/2),round(cy+nh/2))
    image=ImageOps.contain(img.crop(box),(740,256),Image.Resampling.LANCZOS)
    bg.paste(image,(30+(740-image.width)//2,47+(256-image.height)//2))
    d=ImageDraw.Draw(bg)
    d.rectangle((29,46,770,304),outline=(150,112,42))
    d.text((30,315),title,fill=IVORY,font=font(28,bold=True))
    d.text((30,353),sub,fill=DIM,font=font(12))
    d.text((770,353),"ACTUAL CAPTURE / COLOR GRADED",fill=GOLD,font=font(9,True),anchor="ra")
    d.line((30,382,770,382),fill=(55,45,28),width=2)
    d.line((30,382,30+int(740*seconds/12),382),fill=GOLD,width=2)
    return bg

def render():
    plant=media("plant.svg")
    report=media("data.svg")
    frames=[]
    count=FPS*12
    for n in range(count):
        sec=n/FPS
        if sec<6:
            img=shot(plant,(65,8,1660,808),"Plant Disease AI","Classification and explainability","01",sec/6,sec)
        else:
            img=shot(report,(50,198,1385,946),"Food Delivery Analytics","Validated data pipeline and Power BI","02",(sec-6)/6,sec)
        phase=sec%6
        f=min(1,phase/.38,(6-phase)/.38)
        if f<1: img=Image.blend(Image.new("RGB",(W,H),BLACK),img,.3+.7*smooth(f))
        frames.append(img.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
    OUT.mkdir(parents=True,exist_ok=True)
    tmp=OUT/"reel.tmp.gif"
    frames[0].save(tmp,save_all=True,append_images=frames[1:],duration=round(1000/FPS),loop=0,optimize=True,disposal=2)
    tmp.replace(OUT/"reel.gif")
    print("Rendered",count,"frames from original captures.")

if __name__=="__main__": render()
