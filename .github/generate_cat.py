"""
Contribution Cat — анимированный котик на графике контрибуций GitHub.

Генерирует `dist/cat-contrib.svg`:
  • график коммитов пользователя (7×N, как на профиле GitHub);
  • анимированного пиксельного котика, который гуляет по активным дням;
  • подсветку активных дней.

Эстетика: Vanilla из аниме Nekopara — холодные бело-голубые и тёмные тона.

Использует только стандартную библиотеку Python.
Данные берёт из GitHub GraphQL API; при отсутствии токена или ошибке сети
генерирует корректную демонстрационную анимацию (ничего не падает).
"""

from __future__ import annotations

import json
import os
import urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "slipuzz")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

GRAPHQL_URL = "https://api.github.com/graphql"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            weekday
          }
        }
      }
    }
  }
}
"""

# ── Vanilla / Nekopara: холодные бело-голубые и тёмные тона ──────────────
BG = "#0d1117"
PALETTE = ["#1f2a36", "#2a4a66", "#4a7ea6", "#6fa6cf", "#a3d5ff"]  # пусто → 4
CAT_FUR = "#f5faff"   # белый мех котика
CAT_ACCENT = "#88c0d0"  # холодный голубой акцент
CAT_NOSE = "#a3d5ff"
CAT_EYE = "#1f3a5f"


def level(count: int) -> int:
    """Переводит количество контрибуций в уровень 0–4."""
    if count <= 0:
        return 0
    if count < 3:
        return 1
    if count < 6:
        return 2
    if count < 10:
        return 3
    return 4


def fetch_weeks() -> list | None:
    """Запрашивает недели календаря контрибуций через GitHub GraphQL."""
    if not TOKEN:
        print("GITHUB_TOKEN не задан — генерирую демо-анимацию.")
        return None

    payload = json.dumps(
        {"query": QUERY, "variables": {"login": USER}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "slipuzz-contribution-cat",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("errors"):
            print("GraphQL вернул ошибки:", data["errors"])
            return None
        calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        print(f"Получено контрибуций: {calendar.get('totalContributions', '?')}")
        return calendar["weeks"]
    except Exception as exc:  # noqa: BLE001 — любая ошибка → демо-анимация
        print(f"Не удалось получить контрибуции: {exc}")
        return None


def demo_weeks() -> list:
    """Корректный фолбэк: 26 недель по 7 дней."""
    return [
        {
            "contributionDays": [
                {"contributionCount": (w + d) % 4, "date": "", "weekday": d}
                for d in range(7)
            ]
        }
        for w in range(26)
    ]


def cat_sprite(dur: float, path_d: str) -> str:
    """Анимированный пиксельный котик Vanilla."""
    return f"""
  <g class="cat">
    <animateMotion dur="{dur:.2f}s" repeatCount="indefinite" rotate="0" path="{path_d}" />
    <!-- уши -->
    <polygon points="2,6 4,0 7,5" fill="{CAT_FUR}"/>
    <polygon points="11,5 14,0 16,6" fill="{CAT_FUR}"/>
    <polygon points="3,5 4,1 6,4" fill="{CAT_ACCENT}"/>
    <polygon points="12,4 13,1 15,5" fill="{CAT_ACCENT}"/>
    <!-- голова + тело -->
    <rect x="2" y="5" width="14" height="10" rx="4" fill="{CAT_FUR}"/>
    <!-- глаза -->
    <circle cx="6" cy="10" r="1.5" fill="{CAT_EYE}"/>
    <circle cx="12" cy="10" r="1.5" fill="{CAT_EYE}"/>
    <circle cx="6.4" cy="9.5" r="0.5" fill="{CAT_FUR}"/>
    <circle cx="12.4" cy="9.5" r="0.5" fill="{CAT_FUR}"/>
    <!-- нос -->
    <path d="M 9 12 L 8 13.2 L 10 13.2 Z" fill="{CAT_NOSE}"/>
    <!-- усы -->
    <path d="M 1 12 L 5 12.5" stroke="{CAT_ACCENT}" stroke-width="0.6" stroke-linecap="round"/>
    <path d="M 13 12.5 L 17 12" stroke="{CAT_ACCENT}" stroke-width="0.6" stroke-linecap="round"/>
    <!-- хвост -->
    <path class="tail" d="M 15 12 Q 21 8 19 3" stroke="{CAT_FUR}" stroke-width="2.4" fill="none" stroke-linecap="round"/>
    <!-- лапки -->
    <g class="leg leg-a"><rect x="4" y="14" width="3" height="3" rx="1" fill="{CAT_FUR}"/></g>
    <g class="leg leg-b"><rect x="11" y="14" width="3" height="3" rx="1" fill="{CAT_FUR}"/></g>
  </g>"""


def main() -> None:
    weeks = fetch_weeks() or demo_weeks()
    weeks = [w for w in weeks if w.get("contributionDays")]
    if not weeks:
        weeks = demo_weeks()

    cell = 14
    gap = 4
    step = cell + gap
    pad_x = 16
    pad_y = 34
    width = pad_x * 2 + len(weeks) * step
    height = pad_y + 7 * step + 18

    rects: list[str] = []
    active: list[tuple[int, int]] = []

    for wi, week in enumerate(weeks):
        days = sorted(
            week.get("contributionDays", []),
            key=lambda d: d.get("weekday", 0) or 0,
        )
        for di, day in enumerate(days):
            count = int(day.get("contributionCount", 0) or 0)
            lvl = level(count)
            x = pad_x + wi * step
            y = pad_y + di * step
            rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                f'rx="3" fill="{PALETTE[lvl]}"/>'
            )
            if count > 0:
                active.append((x, y))

    # путь для котика по активным дням
    points = active[:24]
    if not points:
        points = [
            (pad_x + i * step, pad_y + (i % 7) * step)
            for i in range(0, len(weeks), 2)
        ]
    if len(points) < 2:  # гарантируем анимацию
        x0, y0 = points[0]
        points = points + [(width - pad_x - cell, y0)]

    path_d = "M " + " L ".join(f"{x + cell // 2} {y - 10}" for x, y in points)
    dur = max(6.0, len(points) * 0.45)

    # подсветка активных дней по очереди
    highlights: list[str] = []
    for idx, (x, y) in enumerate(points):
        begin = round(idx * (dur / len(points)), 2)
        highlights.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" '
            f'fill="{CAT_ACCENT}" opacity="0">'
            f'<animate attributeName="opacity" values="0;0.9;0.25" '
            f'keyTimes="0;0.2;1" dur="1.6s" begin="{begin}s" repeatCount="indefinite"/>'
            f'</rect>'
        )

    style = """
    .leg-a { animation: legA 0.45s ease-in-out infinite; transform-origin: center; }
    .leg-b { animation: legB 0.45s ease-in-out infinite; transform-origin: center; }
    .tail  { animation: tail 1.2s ease-in-out infinite; transform-origin: 15px 12px; }
    @keyframes legA { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-2px); } }
    @keyframes legB { 0%,100% { transform: translateY(-2px); } 50% { transform: translateY(0); } }
    @keyframes tail { 0%,100% { transform: rotate(0deg); } 50% { transform: rotate(14deg); } }
    """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
  viewBox="0 0 {width} {height}" role="img" aria-label="Contribution Cat — анимированный котик на графике коммитов">
  <style>{style}</style>
  <rect width="100%" height="100%" rx="10" fill="{BG}"/>
  <text x="{pad_x}" y="22" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13"
        fill="#8a9bb0">Котик гуляет по контрибуциям · slipuzz</text>
  {''.join(rects)}
  {''.join(highlights)}
  {cat_sprite(dur, path_d)}
</svg>
"""

    os.makedirs("dist", exist_ok=True)
    out = os.path.join("dist", "cat-contrib.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Сохранено: {out} ({width}×{height})")


if __name__ == "__main__":
    main()
