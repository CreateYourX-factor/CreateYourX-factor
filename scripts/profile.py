"""Update both profile languages using only public, owner-authored commits."""
import html
import json
import re
import subprocess
from pathlib import Path

OWNER = "CreateYourX-factor"
START, END = "<!-- public-log:start -->", "<!-- public-log:end -->"


def recent():
    data = subprocess.check_output([
        "gh", "api", "-X", "GET", "search/commits",
        "-f", f"q=author:{OWNER} is:public", "-f", "sort=author-date",
        "-f", "order=desc", "-f", "per_page=50",
    ])
    result = []
    for item in json.loads(data)["items"]:
        repo = item["repository"]
        full, sha = repo["full_name"], item["sha"]
        if repo.get("private") is not False or (item.get("author") or {}).get("login") != OWNER:
            continue
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", full) or not re.fullmatch("[0-9a-f]{40}", sha):
            continue
        commit = item["commit"]
        when = commit["author"]["date"][:10]
        subject = commit["message"].split("\n")[0][:75]
        subject = html.escape(subject).replace("@", "&#64;").replace(chr(96), "&#96;")
        result.append(f'<li><code>{when}</code> · <a href="https://github.com/{full}/commit/{sha}"><code>{full}@{sha[:7]}</code></a> — {subject}</li>')
        if len(result) == 5:
            break
    return result


def render(text, rows, cn):
    title = "最近公开提交" if cn else "Recent public commits"
    snake = "贡献贪吃蛇" if cn else "Contribution snake"
    recent_list = "<ul>\n" + "\n".join(rows) + "\n</ul>" if rows else ""
    block = f'''{START}
### {title}

{recent_list}

### {snake}

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/snake-dark.svg">
  <img src="assets/snake.svg" width="100%" alt="{snake}">
</picture>
{END}'''
    if START in text:
        left, tail = text.split(START, 1)
        return left + block + tail.split(END, 1)[1]
    return text.rstrip() + "\n\n" + block + "\n"


from datetime import date, timedelta

def calendar():
    query = """query { user(login:"CreateYourX-factor") {
      contributionsCollection { contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      } }
    } }"""
    data = json.loads(subprocess.check_output(["gh","api","graphql","-f","query="+query]))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def snake(days, dark):
    end = date.fromisoformat(max(days))
    start = end - timedelta(days=(end.weekday()+1)%7 + 52*7)
    palette = ("161b22","0e4429","006d32","26a641","39d353") if dark else ("ebedf0","9be9a8","40c463","30a14e","216e39")
    head = "ffb567" if dark else "c04416"
    path = []
    cells = []
    for y in range(7):
        for x in (range(52,-1,-1) if y%2==0 else range(53)):
            day = start + timedelta(days=7*x+y)
            a,b=8+x*16,8+y*16
            path.append(f"{a+6},{b+6}")
            if day>end:
                continue
            val = days.get(str(day),0)
            color = palette[sum(val>=n for n in (1,3,6,10))]
            t = (len(path)-1)/431.5
            anim = (f'<animate attributeName="fill" values="#{color};#{palette[0]};#{color}" keyTimes="0;{max(t,.001):.5f};1" calcMode="discrete" dur="24s" repeatCount="indefinite"/>' if val else "")
            cells.append(f'<rect x="{a}" y="{b}" width="12" height="12" rx="3" fill="#{color}">{anim}</rect>')
    track = 'M'+ ' L'.join(path) + ' L864,110 L864,1 L1,1 L1,14 Z'
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="-6 -6 880 132" width="880" height="132"><title>Contribution calendar through {end}</title><defs><path id="route" d="{track}"/></defs>'] + cells
    for i in range(6,-1,-1):
        parts.append(f'<g><rect x="-6" y="-6" width="12" height="12" rx="4" fill="#{head}" opacity="{1-i*.105:.2f}"/>')
        if i==0:
            parts.append('<circle cx="2" cy="-2.5" r="1.2"/><circle cx="2" cy="2.5" r="1.2"/>')
        parts.append(f'<animateMotion dur="24s" begin="{-24+i*.0556:.3f}s" rotate="auto" repeatCount="indefinite"><mpath xlink:href="#route"/></animateMotion></g>')
    return ''.join(parts)+'</svg>\n'

if __name__ == "__main__":
    days = calendar()
    for dark in (True, False):
        Path("assets/snake-dark.svg" if dark else "assets/snake.svg").write_text(snake(days, dark), encoding="utf-8")
    rows = recent()
    for file in ("README.md", "README.zh-CN.md"):
        path = Path(file)
        old = path.read_text(encoding="utf-8")
        if not rows and START in old:
            continue
        path.write_text(render(old, rows, "zh-CN" in file), encoding="utf-8")
