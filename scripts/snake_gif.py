import datetime as dt
import io
import random
from collections import deque
from PIL import Image, ImageDraw, ImageFont
from profile_svg import COLORS, grid

PALETTE = ["#202020", "#3a3a3a", "#eeeeee", "#a5a5a5", *COLORS,
           "#d3b37e", "#c6a674", "#b99a69", "#a88b60", "#997d57", "#89704c", "#f7d68b"]
BG, BORDER, INK, MUTED = range(4)
HEAD = 15

def rounds(cols, active, rng, count=4):
    steps = [(1,0),(-1,0),(0,1),(0,-1)]
    start = rng.choice(sorted(active)) if active else (cols//2,3)
    x = max(6,start[0])
    tail = [(x-i,start[1]) for i in range(7)]
    def near(p):
        x,y=p
        dirs=steps[:]
        rng.shuffle(dirs)
        return [(x+dx,y+dy) for dx,dy in dirs if 0<=x+dx<cols and 0<=y+dy<7]
    def path(target):
        head=tail[0]
        blocked=set(tail[1:-1])
        todo=deque([head])
        prev={head:None}
        while todo:
            p=todo.popleft()
            if p==target:
                route=[]
                while prev[p] is not None:
                    route.append(p)
                    p=prev[p]
                return route[::-1]
            for n in near(p):
                if n not in prev and n not in blocked:
                    prev[n]=p
                    todo.append(n)
        return None
    def move(p):
        tail.insert(0,p)
        tail.pop()
    for _ in range(count):
        left=set(active)
        eaten=set()
        if tail[0] in left:
            left.remove(tail[0])
            eaten.add(tail[0])
        yield tuple(tail),set(eaten)
        for _ in range(max(45,len(active)*10)):
            head=tail[0]
            choices=sorted(left,key=lambda p:(abs(p[0]-head[0])+abs(p[1]-head[1]),p))
            candidates=choices[:5]
            rng.shuffle(candidates)
            route=None
            for target in candidates+choices[5:]:
                route=path(target)
                if route:
                    break
            if not route:
                if not left and active: break
                safe=[p for p in near(head) if p not in tail[1:-1]]
                if not safe: break
                route=[rng.choice(safe)]
            for p in route:
                move(p)
                if p in left:
                    left.remove(p)
                    eaten.add(p)
                yield tuple(tail),set(eaten)
            if not left and active: break

def best_rounds(cols, active, rng):
    best=[]
    score=(-1,-1,-1)
    for _ in range(48):
        frames=list(rounds(cols,active,rng))
        full=sum(len(e)==len(active) for _,e in frames) if active else len(frames)
        resets=sum(len(frames[i][1])<len(frames[i-1][1]) for i in range(1,len(frames)))
        current=(min(full,4),resets,len(frames))
        if current>score:
            best,score=frames,current
        if full>=4 and resets>=3:
            return frames
    return best

def render(data, seed=None):
    cols, cells = grid(data)
    rng=random.Random(seed)
    w,h=940,242
    img=Image.new("P",(w,h),BG)
    palette=bytes(int(c[i:i+2],16) for c in PALETTE for i in (1,3,5))
    img.putpalette(palette+bytes(768-len(palette)))
    d=ImageDraw.Draw(img)
    font=ImageFont.load_default(size=13)
    title=ImageFont.load_default(size=20)
    d.rounded_rectangle((0,0,w-1,h-1),radius=12,outline=BORDER)
    d.text((24,16),"GitLab contribution snake",font=title,fill=INK)
    d.text((40,215),f"{data['events']:,} public GitLab events - last 365 days",font=font,fill=MUTED)
    prev=None
    active={}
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
    for tail,eaten in best_rounds(cols,active,rng):
        frame=img.copy()
        draw=ImageDraw.Draw(frame)
        for x,y in eaten:
            px,py=point(x,y)
            draw.rounded_rectangle((px,py,px+11,py+11),radius=3,fill=4)
        for j in range(6,-1,-1):
            x,y=tail[j]
            px,py=point(x,y)
            draw.rounded_rectangle((px,py,px+11,py+11),radius=4,fill=HEAD if j==0 else 8+j)
            if j==0:
                dx,dy=x-tail[1][0],y-tail[1][1]
                eyes=((8,3),(8,8)) if dx>0 else ((3,3),(3,8)) if dx<0 else ((3,8),(8,8)) if dy>0 else ((3,3),(8,3))
                for ex,ey in eyes:
                    draw.ellipse((px+ex-1,py+ey-1,px+ex+1,py+ey+1),fill=BG)
        frames.append(frame)
    buf=io.BytesIO()
    frames[0].save(buf,format="GIF",save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=True,disposal=1)
    return buf.getvalue()
