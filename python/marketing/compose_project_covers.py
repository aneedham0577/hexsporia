"""Compose marketing art exclusively from project fonts, logo and colors."""
from pathlib import Path
import io, math
from PIL import Image, ImageDraw, ImageFont
import resvg_py

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/marketing'
ASSETS=ROOT/'godot/assets'
S=3
CYAN='#4cd9ff'
WHITE='#e8f0fe'

def font(size,body=False):
    path=ASSETS/'fonts'/('Rajdhani/Rajdhani-SemiBold.ttf' if body else 'Orbitron/Orbitron-VariableFont_wght.ttf')
    f=ImageFont.truetype(str(path),round(size*S))
    if not body: f.set_variation_by_axes([700])
    return f

def logo(im,x,y,size):
    src=ROOT/'python/assets/templates/ui_logo_hexsporia.svg'
    icon=Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_path=str(src),width=round(size*S),height=round(size*S)))).convert('RGBA')
    im.alpha_composite(icon,(round((x-size/2)*S),round((y-size/2)*S)))

def line(d,points,color,width=1): d.line([(round(x*S),round(y*S)) for x,y in points],fill=color,width=round(width*S))

def text(im,label,x,y,size,color=WHITE,body=False,max_width=None):
    d=ImageDraw.Draw(im);f=font(size,body)
    while max_width and d.textlength(label,font=f)>max_width*S:
        size-=1;f=font(size,body)
    d.text((round(x*S),round(y*S)),label,font=f,fill=color,anchor='mt')

def grid(im,cx,cy,radius,extent=5,bright=False):
    d=ImageDraw.Draw(im)
    for q in range(-extent,extent+1):
        for r in range(-extent,extent+1):
            if abs(q+r)>extent:continue
            x=cx+radius*math.sqrt(3)*(q+r/2);y=cy+radius*1.5*r
            pts=[(x+radius*math.cos(math.radians(30+60*i)),y+radius*math.sin(math.radians(30+60*i))) for i in range(6)]
            pts=[(round(a*S),round(b*S)) for a,b in pts]
            d.polygon(pts,fill='#161e2e' if bright else '#101827',outline='#24364a' if bright else '#172638',width=S)

def render(direction,w,h):
    im=Image.new('RGBA',(w*S,h*S),'#0b0f19');d=ImageDraw.Draw(im)
    wide=w>h*2
    cinematic=abs(w/h-16/9)<.001
    grid(im,w*.65,h*.5,48*h/500 if cinematic else 48,14 if cinematic else 10)
    if cinematic:
        # Compose for the new aspect ratio; never stretch the existing cover.
        if direction=='signal':
            logo(im,w*.5,h*.39,h*.44)
            text(im,'HEXSPORIA',w*.5,h*.69,h*.09,CYAN,max_width=w*.76)
            line(d,[(w*.25,h*.84),(w*.75,h*.84)],'#22d3ee',2)
        elif direction=='frontline':
            text(im,'HEXSPORIA',w*.5,h*.16,h*.09,CYAN,max_width=w*.76)
            logo(im,w*.5,h*.59,h*.50)
        else:
            logo(im,w*.235,h*.5,h*.48)
            text(im,'HEXSPORIA',w*.665,h*.455,h*.085,CYAN,max_width=w*.51)
    elif direction=='signal':
        if wide:
            logo(im,240,230,215);text(im,'HEXSPORIA',790,190,64,CYAN,max_width=760)
            line(d,[(430,305),(1140,305)],'#22d3ee',2)
        else:
            logo(im,w/2,213,255);text(im,'HEXSPORIA',w/2,374,48,CYAN,max_width=w-72)
            line(d,[(100,450),(530,450)],'#22d3ee',2)
    elif direction=='frontline':
        if wide:
            logo(im,945,250,310)
            text(im,'HEXSPORIA',360,215,57,CYAN,max_width=590)
        else:
            logo(im,315,300,260)
            text(im,'HEXSPORIA',315,64,48,CYAN,max_width=550)
            line(d,[(100,139),(530,139)],'#22d3ee',1)
    else:
        if wide:
            logo(im,230,250,240)
            text(im,'HEXSPORIA',785,220,60,CYAN,max_width=750)
        else:
            logo(im,315,215,270)
            text(im,'HEXSPORIA',315,388,47,CYAN,max_width=560)
    # Restrained UI-style corner brackets, using the theme cyan.
    for x,y,sx,sy in [(20,20,1,1),(w-20,20,-1,1),(20,h-20,1,-1),(w-20,h-20,-1,-1)]:
        line(d,[(x,y+20*sy),(x,y),(x+20*sx,y)],'#22d3ee',2)
    path=OUT/f'{direction}_{w}x{h}.png'
    im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS).save(path)
    return path

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    cards=[]
    for direction,label in [('signal','Signal / Logo'),('frontline','Title First'),('arsenal','Centered Emblem')]:
        files=[render(direction,*size) for size in [(630,500),(1260,500),(1920,1080)]]
        cards.append('<article><h2>'+label+'</h2>'+''.join(f'<a href="{p.name}" download>Download {Image.open(p).width} x {Image.open(p).height}</a><img src="{p.name}" alt="{label}">' for p in files)+'</article>')
    page='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hexsporia / Project artwork</title><style>@font-face{font-family:Rajdhani;src:url(../../godot/assets/fonts/Rajdhani/Rajdhani-Medium.ttf)}body{background:#0b0f19;color:#e8f0fe;font:20px Rajdhani,system-ui;max-width:1400px;margin:30px auto;padding:20px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}article{padding:20px;background:#161e2e}img{width:100%;height:auto}a{display:block;color:#4cd9ff;margin:20px 0 8px}</style><h1>HEXSPORIA / PROJECT ARTWORK</h1><p>Original Orbitron font, original hex logo, live UI colors. Only the main icon and title appear over the hex background. Three compositions, each as a 630 x 500 cover, 1260 x 500 banner and 1920 x 1080 (16:9) image.</p><main>'+''.join(cards)+'</main></html>'
    (OUT/'index.html').write_text(page,encoding='utf-8')
    (ROOT/'docs/marketing/cover_variations.html').write_text('<!doctype html><meta http-equiv="refresh" content="0;url=index.html"><a href="index.html">Open project artwork</a>',encoding='utf-8')
    (OUT/'README.md').write_text('# Project artwork\n\nThese compositions use only project assets, with no diffusion-generated imagery.\n\nTypography: Orbitron 700 from godot/assets/fonts/Orbitron. Gallery body: Rajdhani. Title cyan #4cd9ff matches the main-menu title Color(0.3, 0.85, 1.0). Background #0b0f19 and tile surface #161e2e follow the project palette. The logo is rendered directly from python/assets/templates/ui_logo_hexsporia.svg. All compositions contain only the main icon and title over a subtle hex background. No core, defense parts or slime sprites are included.\n\nExports: 630x500 cover, 1260x500 banner, and 1920x1080 (16:9). The 16:9 layouts are composed directly at the new aspect ratio.\n\nRegenerate: .venv/Scripts/python.exe python/marketing/compose_project_covers.py\n',encoding='utf-8')
    print('Exported nine project-asset compositions to',OUT)

if __name__=='__main__':main()
