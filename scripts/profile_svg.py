import datetime as dt
import math
from html import escape

COLORS = ["#303030", "#31543b", "#47764a", "#70a36c", "#a2ce8a"]
INK = "#ededed"
MUTED = "#a5a5a5"


def text(x, y, value, size=14, color=INK, **attrs):
    extra = " ".join(f'{k.replace("_", "-")}="{escape(str(v), quote=True)}"' for k, v in attrs.items())
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{escape(str(value))}</text>'


def svg(width, height, title, content):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">'
        f'<title id="title">{escape(title)}</title>'
        '<style>text{font-family:"Segoe UI",Arial,sans-serif}</style>'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" '
        'rx="8" fill="#202020" stroke="#3a3a3a"/>' + content + '</svg>\n'
    )


def streak_card(data):
    body = text(24, 34, "GitHub activity streak", 20, "#eeeeee", font_weight=700)
    for x, value, label in [
        (78, data["events"], "Contributions"),
        (225, data["current_streak"], "Current streak"),
        (372, data["longest_streak"], "Longest streak"),
    ]:
        body += text(x, 101, f"{value:,}", 32, "#eeeeee", text_anchor="middle", font_weight=600)
        body += text(x, 128, label, 13, MUTED, text_anchor="middle")
        body += text(x, 150, "last 365 days" if x == 78 else "days", 11, MUTED, text_anchor="middle")
    body += '<path d="M24 174H426" stroke="#3a3a3a"/>'
    body += '<circle cx="420" cy="191" r="3" fill="#83aa80"><animate attributeName="opacity" values=".5;1;.5" dur="3s" repeatCount="indefinite"/></circle>'
    body += text(24, 191, f"Public repositories · {data['timezone']}", 11, MUTED)
    body += text(24, 208, f"Updated {data['date']}", 10, MUTED)
    return svg(450, 220, f"{data['username']} GitHub contribution streak", body)


def language_card(data):
    body = text(24, 34, "Projects by primary language", 20, "#eeeeee", font_weight=700)
    langs = list(data["languages"].items())
    if len(langs) > 5:
        langs = langs[:4] + [("Other", sum(n for _, n in langs[4:]))]
    total = sum(data["languages"].values())
    palette = ["#c1a47b", "#83aa80", "#b0b0b0", "#d1b36e", "#8a9caa"]
    for i, (lang, count) in enumerate(langs):
        y = 66 + i * 25
        body += text(24, y, lang, 13)
        body += f'<rect x="172" y="{y - 10}" width="180" height="8" rx="4" fill="#333333"/><rect x="172" y="{y - 10}" width="{max(2, round(180 * count / total, 2))}" height="8" rx="4" fill="{palette[i]}"><animate attributeName="width" from="0" to="{max(2, round(180 * count / total, 2))}" dur=".7s" begin="{i*.08}s" fill="freeze"/></rect>'
        body += text(420, y, str(count), 13, MUTED, text_anchor="end")
    if not langs:
        body += text(24, 92, "No language data yet", 14, MUTED)
    body += text(24, 208, "Repository count · public GitHub projects", 11, MUTED)
    return svg(450, 220, f"{data['username']} GitHub project languages", body)


def grid(data):
    start = dt.date.fromisoformat(min(data["daily"]))
    end = dt.date.fromisoformat(max(data["daily"]))
    first = start - dt.timedelta(days=start.weekday())
    cols = math.ceil(((end - first).days + 1) / 7)
    cells = []
    for x in range(cols):
        for y in range(7):
            day = first + dt.timedelta(days=x * 7 + y)
            count = data["daily"].get(str(day), 0)
            level = 0 if count == 0 else 1 if count < 5 else 2 if count < 10 else 3 if count < 20 else 4
            cells.append((x, y, str(day), count, level, start <= day <= end))
    return cols, cells


def heatmap(data, top, animated=False, route=None, duration=0):
    cols, cells = grid(data)
    body = ""
    last_month = None
    for x, y, day, count, level, valid in cells:
        date = dt.date.fromisoformat(day)
        if y == 0 and date.month != last_month:
            body += text(40 + x * 16, top - 10, date.strftime("%b"), 10, MUTED)
            last_month = date.month
        title = escape(f"{day}: {count} contributions")
        pos = f'x="{40 + x * 16}" y="{top + y * 16}" width="12" height="12" rx="3"'
        body += f'<rect {pos} fill="{COLORS[0]}" opacity="{1 if valid else .3}"><title>{title}</title></rect>'
        if level:
            style = ""
            if animated:
                at = route.index((x, y)) / (len(route) - 1) * 100
                name = f"eat{x}_{y}"
                body += f'<style>@keyframes {name}{{0%,{at:.4f}%{{opacity:1}}{at + .001:.4f}%,99.9%{{opacity:0}}100%{{opacity:1}}}}</style>'
                style = f'class="food" style="animation:{name} {duration:.3f}s linear infinite"'
            body += f'<rect {pos} fill="{COLORS[level]}" {style}><title>{title}</title></rect>'
    return body


def activity_card(data):
    body = text(24, 34, f"{data['username']} · GitHub", 20, "#eeeeee", font_weight=700)
    values = [("Public projects", data["projects"]), ("Stars", data["stars"]), ("Forks", data["forks"]), ("Active days", data["active_days"])]
    for i, (label, value) in enumerate(values):
        body += text(40 + i * 225, 71, f"{label}: {value:,}", 14)
    body += heatmap(data, 112)
    body += '<circle cx="915" cy="28" r="3" fill="#83aa80"><animate attributeName="opacity" values=".5;1;.5" dur="3s" repeatCount="indefinite"/></circle>'
    body += text(40, 246, f"{data['events']:,} contributions in 365 days · {data['timezone']} · {data['date']}", 11, MUTED)
    return svg(940, 264, f"{data['username']} public GitHub activity", body)


def snake_route(cols):
    route = [(cols + 1, 0), (cols, 0)]
    for i, x in enumerate(range(cols - 1, -1, -1)):
        route.extend((x, y) for y in (range(7) if i % 2 == 0 else range(6, -1, -1)))
    x, y = route[-1]
    route.extend([(-1, y), (-2, y)])
    while y < 8:
        y += 1
        route.append((-2, y))
    route.extend((x, 8) for x in range(-1, cols + 2))
    route.extend((cols + 1, y) for y in range(7, -1, -1))
    return route


def snake_card(data):
    cols, _ = grid(data)
    route = snake_route(cols)
    duration = (len(route) - 1) * .07
    frames = "".join(f'{i / (len(route) - 1) * 100:.4f}%{{transform:translate({40 + x * 16}px,{66 + y * 16}px)}}' for i, (x, y) in enumerate(route))
    body = '<style>@keyframes walk{' + frames + '}.seg{animation:walk ' + f'{duration:.3f}s linear infinite' + '}@media(prefers-reduced-motion:reduce){.seg{display:none}.food{animation:none!important}}</style>'
    body += text(24, 30, "GitHub contribution snake", 19, "#eeeeee", font_weight=700)
    body += heatmap(data, 66, True, route, duration)
    for i in range(6, -1, -1):
        delay = 0 if i == 0 else -(duration - i * .07)
        fill = "#dfbc79" if i == 0 else "#a2ce8a"
        body += f'<g class="seg" style="animation-delay:{delay:.3f}s"><rect width="12" height="12" rx="4" fill="{fill}" opacity="{1 - i * .065:.3f}"/>'
        if i == 0:
            body += '<circle cx="3" cy="3" r="1.2" fill="#202020"/><circle cx="9" cy="3" r="1.2" fill="#202020"/>'
        body += '</g>'
    body += text(40, 224, f"{data['events']:,} GitHub contributions · last 365 days", 11, MUTED)
    return svg(940, 242, f"Snake animation of {data['username']} public GitHub contributions", body)
