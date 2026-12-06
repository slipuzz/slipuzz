import os
import json
import urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "slipuzz")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

req = urllib.request.Request(
    "https://github.com",
    data=json.dumps({"query": query, "variables": {"login": USER}}).encode("utf-8"),
    headers={
        "Authorization": f"bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "slipuzz-cat-contrib",
    },
)

weeks = []
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-26:]
except Exception:
    weeks = [[{"contributionCount": (w + d) % 4} for d in range(7)] for w in range(26)]

cell = 14
gap = 4
step = cell + gap
pad_x = 16
pad_y = 34
width = pad_x * 2 + len(weeks) * step
height = pad_y + 7 * step + 14

palette = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
active_days = []
rects = []

for wi, week in enumerate(weeks):
    for di, day in enumerate(week.get("contributionDays", [])):
        cnt = day.get("contributionCount", 0)
        lvl = 0 if cnt == 0 else (1 if cnt < 3 else (2 if cnt < 6 else (3 if cnt < 10 else 4)))
        x = pad_x + wi * step
        y = pad_y + di * step
        rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[lvl]}" />')
        if cnt > 0:
            active_days.append((x, y))

if not active_days:
    active_days = [(pad_x + i * step, pad_y + (i % 7) * step) for i in range(0, len(weeks), 2)]

path_points = active_days[:24]
path_d = "M " + " L ".join(f"{x + 2} {y - 12}" for x, y in path_points)
dur = max(6, len(path_points) * 0.45)

highlights = []
for idx, (x, y) in enumerate(path_points):
    begin = round(idx * (dur / len(path_points)), 2)
    highlights.append(
        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="#58a6ff" opacity="0">'
        f'<animate attributeName="opacity" values="0;0.95;0.25" keyTimes="0;0.2;1" dur="1.6s" begin="{begin}s" repeatCount="indefinite" />'
        f'</rect>'
    )

cat_sprite = """
<g>
  <animateMotion dur="{dur}s" repeatCount="indefinite" path="{path_d}" />
  <polygon points="2,6 4,0 7,5" fill="#f0f6fc" />
  <polygon points="11,5 14,0 16,6" fill="#f0f6fc" />
  <rect x="2" y="5" width="14" height="10" rx="4" fill="#f0f6fc" />
  <circle cx="6" cy="10" r="1.4" fill="#58a6ff" />
  <circle cx="12" cy="10" r="1.4" fill="#58a6ff" />
  <path d="M 15 12 Q 20 8 19 4" stroke="#f0f6fc" stroke-width="2" fill="none" stroke-linecap="round" />
</g>
""".format(dur=round(dur, 2), path_d=path_d)

svg = f'''<svg xmlns="http://w3.org" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" rx="10" fill="#0d1117" />
  {''.join(rects)}
  {''.join(highlights)}
  {cat_sprite}
</svg>
'''

os.makedirs("dist", exist_ok=True)
with open("dist/cat-contrib.svg", "w", encoding="utf-8") as f:
    f.write(svg)
