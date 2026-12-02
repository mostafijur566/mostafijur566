"""Build assets/top-langs.svg from the languages in the user's public repos.

Each non-fork repo counts once, split by its language mix and weighted by
how recently it was pushed.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. No third-party service.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = os.environ.get("GH_USER", "mostafijur566")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT", "assets/top-langs.svg")
TOP = 8
# A repo counts fully if pushed recently; its weight halves every HALF_LIFE years
# of inactivity, so the card reflects what is used now, not years ago.
HALF_LIFE = 2.0

# Repos whose latest push was housekeeping, not real work: use the date of the
# last real change instead (YYYY-MM-DD).
LAST_ACTIVE = {
    "coffee_app_system": "2022-06-18",  # Dec 2026 push only removed a committed virtualenv
}

# Build tooling and Flutter platform scaffolding (desktop runners, iOS pods),
# which would otherwise crowd out the languages actually written by hand.
EXCLUDE = {
    "CMake", "C++", "Makefile", "Batchfile", "Dockerfile", "Procfile",
    "Objective-C", "Ruby", "PowerShell", "Shell", "Inno Setup",
    "PureBasic",  # TensorFlow .pb model files, misdetected by GitHub
}

COLORS = {
    "Dart": "#00B4AB", "C#": "#178600", "Python": "#3572A5", "Kotlin": "#A97BFF",
    "Swift": "#F05138", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "HTML": "#e34c26", "CSS": "#663399", "Java": "#b07219", "C": "#555555",
    "Go": "#00ADD8", "PHP": "#4F5D95", "SCSS": "#c6538c", "Vue": "#41b883",
    "Jupyter Notebook": "#DA5B0B", "TSQL": "#e38c00", "PLpgSQL": "#336790",
}


def get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "top-langs-card",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    totals, page = {}, 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
        if not repos:
            break
        for repo in repos:
            if repo.get("fork"):
                continue
            # Every repo gets one equal vote, split by its own language mix.
            # Raw byte counts let one repo with a committed virtualenv or a
            # notebook full of outputs outweigh dozens of normal projects.
            langs = {k: v for k, v in get(repo["languages_url"]).items() if k not in EXCLUDE}
            size = sum(langs.values())
            if not size:
                continue
            when = LAST_ACTIVE.get(repo["name"], repo["pushed_at"]).replace("Z", "+00:00")
            pushed = datetime.fromisoformat(when if "T" in when else when + "T00:00:00+00:00")
            age = (datetime.now(timezone.utc) - pushed).days / 365.25
            weight = 0.5 ** (age / HALF_LIFE)
            print(f'{repo["name"]}: pushed {pushed:%Y-%m}, weight {weight:.2f}, ' + ", ".join(sorted(langs, key=langs.get, reverse=True)[:3]))
            for lang, n in langs.items():
                totals[lang] = totals.get(lang, 0) + weight * n / size
        page += 1
    return totals


def render(totals):
    total = sum(totals.values()) or 1
    langs = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:TOP]
    shown = sum(v for _, v in langs) or 1
    w, h, pad, bar_w = 350, 195, 25, 300
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">',
        '<title id="t">Most used languages</title>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="#13161c" stroke="#2a2d36"/>',
        '<style>.h{font:700 17px "Segoe UI",Ubuntu,sans-serif;fill:#f4f4f6}'
        '.l{font:400 11.5px "Segoe UI",Ubuntu,sans-serif;fill:#c9cbd3}'
        '.p{fill:#9497a3}</style>',
        f'<rect x="{pad}" y="22" width="4" height="16" rx="2" fill="#ffb020"/>',
        f'<text x="{pad + 12}" y="35" class="h">Most Used Languages</text>',
        f'<rect x="{pad}" y="55" width="{bar_w}" height="8" rx="4" fill="#23262f"/>',
        f'<mask id="m"><rect x="{pad}" y="55" width="{bar_w}" height="8" rx="4" fill="#fff"/></mask>',
        '<g mask="url(#m)">',
    ]
    x = pad
    for lang, size in langs:
        seg = bar_w * size / shown
        parts.append(f'<rect x="{x:.2f}" y="55" width="{seg + 0.5:.2f}" height="8" fill="{COLORS.get(lang, "#8b8b8b")}"/>')
        x += seg
    parts.append("</g>")
    for i, (lang, size) in enumerate(langs):
        col, row = i % 2, i // 2
        lx, ly = pad + col * 150, 88 + row * 25
        pct = 100 * size / total
        parts.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{COLORS.get(lang, "#8b8b8b")}"/>')
        parts.append(f'<text x="{lx + 15}" y="{ly}" class="l">{escape(lang)} <tspan class="p">{pct:.1f}%</tspan></text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else collect()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(render(data))
    print(f"wrote {OUT}: {', '.join(sorted(data, key=data.get, reverse=True)[:TOP])}")
