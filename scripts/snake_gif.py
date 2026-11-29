import datetime as dt
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from profile_svg import COLORS, grid, snake_route

PALETTE = ["#151821", "#303447", "#e5dcff", "#aab1c6", *COLORS,
           "#b38af8", "#9f78e6", "#8e69d3", "#805ac0", "#7150ae", "#66479c", "#f7d68b"]
BG, BORDER, INK, MUTED = range(4)
HEAD = 15

def render(data):
    cols, cells = grid(data)
    route = snake_route(cols)
    route = route[2:] + [route[1]]
    if route[-1] == route[0]:
        route.pop()
    w, h = 940, 242
    img = Image.new("P", (w, h), BG)
    palette = bytes(int(c[i:i+2],16) for c in PALETTE for i in (1,3,5))
    img.putpalette(palette + bytes(768-len(palette)))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=13)
    title = ImageFont.load_default(size=20)
    d.rounded_rectangle((0,0,w-1,h-1),radius=12,outline=BORDER)
    d.text((24,16),"GitLab contribution snake",font=title,fill=INK)
    d.text((40,215),f"{data['events']:,} public GitLab events - last 365 days",font=font,fill=MUTED)
    prev = None
    active = {}
    def point(x,y): return 40+x*16,66+y*16
    for x,y,day,count,level,valid in cells:
        date=dt.date.fromisoformat(day)
        if y==0 and date.month!=prev and date.day<=7:
            d.text((40+x*16,47),date.strftime("%b"),font=font,fill=MUTED)
            prev=date.month
        px,py=point(x,y)
        d.rounded_rectangle((px,py,px+11,py+11),radius=3,fill=4+level)
        if level: active[(x,y)]=level
    frames=[]
    eaten=set()
    for i,(x,y) in enumerate(route):
        if (x,y) in active:
            eaten.add((x,y))
        frame=img.copy()
        draw=ImageDraw.Draw(frame)
        for cx,cy in eaten:
            px,py=point(cx,cy)
            draw.rounded_rectangle((px,py,px+11,py+11),radius=3,fill=4)
        for j in range(6,-1,-1):
            sx,sy=route[(i-j)%len(route)]
            px,py=point(sx,sy)
            draw.rounded_rectangle((px,py,px+11,py+11),radius=4,fill=HEAD if j==0 else 8+j)
            if j==0:
                draw.ellipse((px+2,py+2,px+4,py+4),fill=BG)
                draw.ellipse((px+7,py+2,px+9,py+4),fill=BG)
        frames.append(frame)
    buf=io.BytesIO()
    frames[0].save(buf,format="GIF",save_all=True,append_images=frames[1:],duration=70,loop=0,optimize=False,disposal=1)
    return buf.getvalue()
