"""Self-contained, script-free Contribution Arcade for GitHub profile READMEs."""
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import json
from pathlib import Path
import re
import time

from toolkit import OWNER

DAY = timedelta(days=1)
BLUE, INK, PAPER, GOLD = '#253FF4', '#191B21', '#F7F6F1', '#FFCE77'


class Calendar(HTMLParser):
    """Join GitHub's public date cells with their accessible contribution counts."""
    def __init__(self):
        super().__init__()
        self.dates = {}
        self.counts = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'data-date' in a and 'data-level' in a:
            self.dates[a['id']] = date.fromisoformat(a['data-date'])
        if tag == 'tool-tip':
            self.target = a.get('for')

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.target = None

    def handle_data(self, text):
        m = re.match(r'(No|[0-9,]+) contributions? on ', text.strip())
        if self.target and m:
            self.counts[self.target] = 0 if m[1]=='No' else int(m[1].replace(',',''))

    def days(self, end):
        start = end-364*DAY
        result = {d:self.counts[k] for k,d in self.dates.items() if start<=d<=end}
        if len(result)!=365:
            raise ValueError('Incomplete public calendar')
        return result


def fetch(end):
    url = f'https://github.com/users/{OWNER}/contributions?from={end-364*DAY}&to={end}'
    for attempt in range(3):
        try:
            parser = Calendar()
            with urlopen(Request(url,headers={'Accept-Language':'en-US','User-Agent':'CodeHolic-Profile'}),timeout=20) as response:
                parser.feed(response.read().decode())
            return parser.days(end)
        except (OSError, KeyError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def board(days):
    first = min(days)
    offset = first - ((first.weekday()+1)%7)*DAY
    return {divmod((d-offset).days,7):n for d,n in days.items()}


def route(grid):
    """Sweep active weeks once. Enter the final partial week from Sunday."""
    active = {x for (x,y),n in grid.items() if n}
    sweeps = (active | {6,12,19,26,33,40,47}) - {0,52}
    # Starting at the bottom requires an odd number of direction changes.
    if len(sweeps)%2 == 0:
        sweeps.add(next(x for x in range(1,52) if x not in sweeps))
    path = [(0,y) for y in range(7) if (0,y) in grid]
    y = 6
    for x in range(1,53):
        path.append((x,y))
        if x in sweeps or x==52:
            step = 1 if y==0 else -1
            while (x,y+step) in grid:
                y += step
                path.append((x,y))
    return path


def render(days):
    grid = board(days)
    path = route(grid)
    total = sum(grid.values())
    active = sum(n>0 for n in grid.values())
    tick = min(.154, 24/len(path))
    duration = len(path)*tick+2.7
    end = len(path)
    css = []
    parts = []
    def pct(i):
        return f'{100*i*tick/duration:.5f}%'

    def show(start,stop,body):
        # Discrete windows share the same clock, including the end-of-stage hold.
        key = f'w{len(css)}'
        frames = '0%{opacity:0}' if start else ''
        frames += pct(start)+'{opacity:1}'
        if stop is not None:
            frames += pct(stop)+'{opacity:0}'
        css.append('@keyframes '+key+'{'+frames+'}')
        return f'<g class="anim" opacity="0" style="animation-name:{key}">{body}</g>'

    def rect(x,y,w,h,color):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'

    def text(x,y,s,size=13,color=INK,anchor='start'):
        return f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-size="{size}">{s}</text>'

    def tile(x,y):
        return 84+16*x,206+16*y

    def stamp(symbol,x,y):
        return f'<use xlink:href="#{symbol}" x="{x}" y="{y}"/>'

    def segment(i,x,y):
        piece = stamp('piece',x,y)
        if i+1 == end:
            return piece
        nx,ny = tile(*path[i+1])
        if ny == y:
            return piece+rect(x+6,y-4,4,8,BLUE)
        return piece+rect(x-4,min(y,ny)+6,8,4,BLUE)

    def digits(score,length,count):
        return (text(603,134,f'{score:03}',31,BLUE,'middle')+
                text(741,134,f'{length:02}',31,INK,'middle')+
                text(681,355,f'{count} / {active} DAYS',12)+
                ''.join(rect(151+i*13.7,344,11,11,BLUE)
                        for i in range(round(count*36/max(active,1)))))

    parts.append(f'''<rect width="1000" height="457" fill="#E9E6D8"/>
<rect x="30" y="29" width="946" height="407" fill="{INK}"/>
<g stroke="{INK}" stroke-width="2" fill="{PAPER}">
<rect x="23" y="22" width="946" height="407"/><path d="M39 36h15v15H39zM23 65H969"/></g>''')
    for y in range(36,53,4):
        parts.append(f'<path d="M68 {y}H338M653 {y}H952" stroke="{INK}"/>')
    parts += [text(496,49,'Snake OS — Contribution Arcade',15,INK,'middle'),
              '<text x="49" y="120" style="font:bold 48px Arial,sans-serif" fill="#191B21">SNAKE</text>',
              '<text x="220" y="120" style="font:italic 42px Georgia,serif" fill="#253FF4">.exe</text>',
              text(51,148,f'GURINDERPREET / {min(days):%d %b %Y} – {max(days):%d %b %Y}'.upper(),12),
              text(877,134,f'{total:03}',31,INK,'middle'),
              '<path d="M674 89v51M807 89v51M48 329H943" stroke="#deddd4" stroke-width="2"/>']
    for x,label in [(603,'SCORE'),(741,'LENGTH'),(877,'TARGET')]:
        parts.append(text(x,97,label,12,'#494C55','middle'))
    first = min(days)
    sunday = first-((first.weekday()+1)%7)*DAY
    for x in range(53):
        d = sunday+x*7*DAY
        if d.day<=7 and x<52:
            parts.append(text(78+16*x,185,d.strftime('%b'),12,'#494C55'))
    for y,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        parts.append(text(66,211+16*y,label,11,'#494C55','end'))
    parts.extend(stamp('empty',*tile(*cell)) for cell in grid)
    parts.extend([text(50,355,'STAGE 01',12),rect(803,344,11,11,GOLD),
                  text(823,355,'CONTRIBUTIONS',12),rect(24,378,944,50,BLUE),
                  text(45,409,'GB—01',14,PAPER),text(944,409,'CODEHOLIC',14,PAPER,'end')])
    parts.extend(rect(151+i*13.7,344,11,11,'#e5e4db') for i in range(36))
    parts.append(show(0,end,text(496,409,'▶  AUTOPLAY',15,PAPER,'middle')))
    score = count = 0
    events = [(0,0,5,0)]
    foods, bursts, heads = [], [], []
    tail = []
    for i,cell in enumerate(path):
        x,y = tile(*cell)
        value = grid[cell]
        if value:
            count += 1
            score += value
            events.append((i,score,5+count,count))
            color = '#f5a72e' if value>=15 else GOLD
            food = rect(x-6,y-6,12,12,color)
            if value>=15:
                food += rect(x-2,y-2,4,4,PAPER)
            foods.append(food)
            if i:
                parts.append(show(0,i,food))
            burst = ''.join(f'<path d="M0 -11v-6" transform="rotate({a})"/>' for a in range(0,360,45))
            key = f'pop{i}'
            css.append('@keyframes '+key+'{0%{opacity:0}'+pct(i)+'{opacity:1;transform:translateY(0)}'+pct(i+.55/tick)+'{opacity:0;transform:translateY(-16px)}100%{opacity:0}}')
            bursts.append(f'<g transform="translate({x} {y})"><g opacity="0" class="pop" style="animation-name:{key}"><g stroke="#db7800" stroke-width="2">{burst}</g>{text(-16,-11,"+"+str(value),14,INK,"middle")}</g></g>')
        tail.append((i,x,y))
        if len(tail)>5+count:
            start,tx,ty = tail.pop(0)
            parts.append(show(start+1,i,segment(start,tx,ty)))
            parts.append(show(i,None,stamp('trail',tx,ty)))
        nx,ny = path[min(i+1,end-1)]
        angle = 90 if ny>cell[1] else -90 if ny<cell[1] else 0
        heads.append(pct(i)+f'{{transform:translate({x}px,{y}px) rotate({angle}deg)}}')
    for start,x,y in tail:
        parts.append(show(min(end,start+1),None,segment(start,x,y)))
    for j,(i,s,l,n) in enumerate(events):
        stop = events[j+1][0] if j+1<len(events) else None
        if stop!=i:
            parts.append(show(i,stop,digits(s,l,n)))
    css.append('@keyframes head{'+''.join(heads)+'}')
    parts.append('<g class="anim" style="animation-name:head"><use xlink:href="#face"/></g>')
    parts.extend(bursts)
    parts.append(show(end,None,
        text(496,409,'★  STAGE CLEAR  ★',15,PAPER,'middle')+
        '<rect x="326" y="211" width="340" height="78" fill="#F7F6F1" stroke="#191B21" stroke-width="2"/>'+
        text(496,245,'STAGE CLEAR!',25,BLUE,'middle')+
        text(496,270,f'{score} CONTRIBUTIONS COLLECTED',12,INK,'middle')))
    parts.append('<g class="static">'+''.join(foods)+digits(total,5+active,active)+
                 text(496,409,'CONTRIBUTION MAP',15,PAPER,'middle')+'</g>')
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1000" height="457" viewBox="0 0 1000 457">
<title>Contribution Arcade · {total} contributions across {active} days</title>
<style>
text{{font-family:monospace;font-weight:600}}
.anim,.pop{{animation-duration:{duration:.4f}s;animation-iteration-count:infinite}}
.anim{{animation-timing-function:steps(1,end)}}
.pop{{animation-timing-function:ease-out}}
.static{{display:none}}
{chr(10).join(css)}
@media(prefers-reduced-motion:reduce){{.anim,.pop{{animation:none;display:none}}.static{{display:inline}}}}
</style>
<defs>
<rect id="empty" x="-6" y="-6" width="12" height="12" fill="#e5e4db"/>
<rect id="trail" x="-6" y="-6" width="12" height="12" fill="#d8dcff"/>
<g id="piece"><path d="M-6 -6H6V6H-6Z" fill="#253FF4"/><path d="M-4 -4h3v3h-3z" fill="#F7F6F1"/></g>
<g id="face"><path d="M-9 -9H9V9H-9Z" fill="#1222B5"/><path d="M1 -7h4v4H1zM1 3h4v4H1z" fill="#F7F6F1"/><path d="M9 0h6l3 -3M15 0l3 3" fill="none" stroke="#e38820" stroke-width="2"/></g>
</defs>
{chr(10).join(parts)}
</svg>'''
    ElementTree.fromstring(svg)
    return svg


def export_calendar(days):
    # Daily mode keeps the first successful snapshot of the UTC day.
    path = Path('assets/arcade.json')
    values = [days[d] for d in sorted(days)]
    end = max(days).isoformat()
    previous = json.loads(path.read_text()) if path.exists() else {}
    frozen = previous['daily'] if previous.get('end') == end else values
    path.write_text(json.dumps(dict(end=end, arcade=values, daily=frozen))+'\n')


def snake():
    end = datetime.now(timezone.utc).date()
    days = fetch(end)
    total = sum(days.values())
    active = sum(n>0 for n in days.values())
    print(f'Arcade: {total} contributions, {active} active days')
    label = f'{total} contributions across {active} active days'
    section = (f'<img width="100%" src="assets/snake.svg" alt="Snake OS · {label}">\n\n'
               f'<p align="center"><sub>{label} · {min(days):%d %b %Y} – {end:%d %b %Y}</sub></p>')
    art = render(days)
    export_calendar(days)
    return {'snake':art}, {'snake':section}
