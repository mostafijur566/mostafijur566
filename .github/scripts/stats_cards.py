"""Build assets/stats.svg and assets/activity.svg from GitHub's GraphQL API.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. No third-party service.
Colours match mostafijur-rahman.com. Icons are from Hugeicons.
"""
import json
import os
import sys
import urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "mostafijur566")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
DAYS = 60  # activity graph window

BG, BORDER, TRACK = "#13161c", "#2a2d36", "#23262f"
TEXT, TEXT2, MUTED, ACCENT, ACCENT2 = "#f4f4f6", "#c9cbd3", "#9497a3", "#ffb020", "#ff7a45"
FONT = '"Segoe UI",Ubuntu,sans-serif'

ICONS = {
    "StarIcon": "<path d=\"M12.7972 2.90494C13.2554 3.57043 13.9479 4.70769 14.6514 6.04507C15.1942 7.07701 15.4657 7.59298 15.8551 7.86959C16.2444 8.14621 16.812 8.2313 17.9472 8.40149C19.5204 8.63736 20.6806 8.89214 21.3467 9.05516C21.735 9.15017 21.9976 9.50036 21.9976 9.9001C21.9976 10.1262 21.9127 10.344 21.7606 10.5113C21.0637 11.2777 20.3487 12.0836 19.4701 12.961C18.605 13.8249 18.1724 14.2569 18.0253 14.7261C17.8781 15.1954 17.9834 15.7792 18.1939 16.9469C18.3735 17.9433 18.5569 19.1306 18.6921 20.4219C18.7528 21.0024 18.2921 21.5 17.7085 21.5C17.6522 21.5 17.5967 21.4962 17.542 21.4824C17.0502 21.3578 15.919 20.7845 14.1246 19.7243C13.0722 19.1025 12.5461 18.7917 11.9993 18.7917C11.4526 18.7917 10.9265 19.1026 9.87427 19.7244C8.08025 20.7845 6.94977 21.3578 6.45797 21.4824C6.40334 21.4962 6.34784 21.5 6.29148 21.5C5.70788 21.5 5.24716 21.0024 5.30793 20.4219C5.44314 19.1306 5.6265 17.9433 5.80612 16.9469C6.01661 15.7792 6.12186 15.1954 5.97471 14.7261C5.82756 14.2569 5.395 13.8249 4.52987 12.961C3.65132 12.0836 2.93633 11.2777 2.23944 10.5113C2.08729 10.344 2.00244 10.1262 2.00244 9.9001C2.00244 9.50036 2.265 9.15017 2.65328 9.05516C3.31945 8.89214 4.4796 8.63736 6.05284 8.40149C7.18801 8.2313 7.75559 8.14621 8.14498 7.86958C8.53437 7.59295 8.80577 7.07698 9.34859 6.04505C10.0521 4.70768 10.7445 3.57044 11.2026 2.90495C11.3825 2.64364 11.6827 2.5 11.9999 2.5C12.3171 2.5 12.6173 2.64364 12.7972 2.90494Z\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/>",
    "GitCommitIcon": "<path d=\"M12 3L12 8.5M12 21L12 15\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><circle cx=\"12\" cy=\"12\" r=\"3\" stroke-width=\"1.5\"/>",
    "GitPullRequestIcon": "<path d=\"M6 8L6 16\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M18 16V12C18 9.17156 18 7.75735 17.1213 6.87867C16.2426 5.99999 14.8284 5.99999 12 5.99999L11 5.99999M11 5.99999C11 5.29976 12.9943 3.99152 13.5 3.49999M11 5.99999C11 6.70022 12.9943 8.00846 13.5 8.49999\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><circle cx=\"6\" cy=\"18\" r=\"2\" stroke-width=\"1.5\"/><circle cx=\"6\" cy=\"6\" r=\"2\" stroke-width=\"1.5\"/><circle cx=\"18\" cy=\"18\" r=\"2\" stroke-width=\"1.5\"/>",
    "AlertCircleIcon": "<circle cx=\"12\" cy=\"12\" r=\"10\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M12 8V12\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M12.125 15.75H12M12.25 15.75C12.25 15.8881 12.1381 16 12 16C11.8619 16 11.75 15.8881 11.75 15.75C11.75 15.6119 11.8619 15.5 12 15.5C12.1381 15.5 12.25 15.6119 12.25 15.75Z\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/>",
    "GitForkIcon": "<path d=\"M6 8C7.10457 8 8 7.10457 8 6C8 4.89543 7.10457 4 6 4C4.89543 4 4 4.89543 4 6C4 7.10457 4.89543 8 6 8Z\" stroke-width=\"1.5\"/><path d=\"M12 20C13.1046 20 14 19.1046 14 18C14 16.8954 13.1046 16 12 16C10.8954 16 10 16.8954 10 18C10 19.1046 10.8954 20 12 20Z\" stroke-width=\"1.5\"/><path d=\"M18 8C19.1046 8 20 7.10457 20 6C20 4.89543 19.1046 4 18 4C16.8954 4 16 4.89543 16 6C16 7.10457 16.8954 8 18 8Z\" stroke-width=\"1.5\"/><path d=\"M6.01734 8.74067C6.01734 10.4142 5.77537 12.1995 9.22051 11.9855H12.0053M17.9929 8.57617C18.1259 11.9855 16.9199 11.7648 15.7861 11.9855H12.0053M12.0053 15.7001V11.9855\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/>",
    "UserGroupIcon": "<path d=\"M18.4995 20.5C18.2663 17.5685 15.8417 15.2477 12.808 15.0521L11.9995 15C11.7107 15.0076 11.4416 15.0178 11.1877 15.0298C8.18075 15.1723 5.7304 17.5974 5.49951 20.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M15.2495 9.25C15.2495 11.0449 13.7944 12.5 11.9995 12.5C10.2046 12.5 8.74952 11.0449 8.74952 9.25C8.74952 7.45507 10.2046 6 11.9995 6C13.7944 6 15.2495 7.45507 15.2495 9.25Z\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M5.50249 8.5C5.17908 7.99485 4.99158 7.39432 4.99158 6.75C4.99158 4.95507 6.44665 3.5 8.24157 3.5C8.68752 3.5 9.1125 3.58982 9.49939 3.75235\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M18.4963 8.5C18.8197 7.99485 19.0072 7.39432 19.0072 6.75C19.0072 4.95507 17.5521 3.5 15.7572 3.5C15.3113 3.5 14.8863 3.58982 14.4994 3.75235\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M22.0007 17.9996C21.8208 15.7374 19.9995 13.5 17.9995 13\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/><path d=\"M1.99927 17.9996C2.17923 15.7374 4.00049 13.5 6.00049 13\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.5\"/>"
}

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY], includeUserRepositories: false) { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def gql(variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "stats-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def collect():
    user, after, stars = None, None, 0
    while True:
        page = gql({"login": USER, "after": after})
        user = user or page
        stars += sum(n["stargazerCount"] for n in page["repositories"]["nodes"])
        info = page["repositories"]["pageInfo"]
        if not info["hasNextPage"]:
            break
        after = info["endCursor"]
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "stars": stars,
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "contributed": user["repositoriesContributedTo"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "repos": user["repositories"]["totalCount"],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "days": [(d["date"], d["contributionCount"]) for d in days],
    }


def icon(name, x, y, size=16):
    s = size / 24
    return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{ACCENT}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def fmt(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 10000 else f"{n:,}"


def stats_svg(d):
    w, h = 350, 195
    rows = [
        ("StarIcon", "Total stars", d["stars"]),
        ("GitCommitIcon", "Commits (last year)", d["commits"]),
        ("GitPullRequestIcon", "Pull requests", d["prs"]),
        ("AlertCircleIcon", "Issues", d["issues"]),
        ("GitForkIcon", "Contributed to", d["contributed"]),
        ("UserGroupIcon", "Followers", d["followers"]),
    ]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">',
        '<title id="t">GitHub stats</title>',
        f'<style>.h{{font:700 17px {FONT};fill:{TEXT}}}.l{{font:400 12px {FONT};fill:{TEXT2}}}'
        f'.v{{font:700 12px {FONT};fill:{TEXT}}}.big{{font:800 26px {FONT};fill:{ACCENT}}}.cap{{font:400 10.5px {FONT};fill:{MUTED}}}</style>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<rect x="25" y="22" width="4" height="16" rx="2" fill="{ACCENT}"/>',
        f'<text x="37" y="35" class="h">GitHub Stats</text>',
    ]
    for i, (ic, label, val) in enumerate(rows):
        y = 62 + i * 22
        out.append(icon(ic, 25, y - 12, 15))
        out.append(f'<text x="48" y="{y}" class="l">{label}</text>')
        out.append(f'<text x="225" y="{y}" class="v" text-anchor="end">{fmt(val)}</text>')
    # headline: contributions in the last year, in a ring
    cx, cy, r = 290, 112, 40
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{TRACK}" stroke-width="6"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ACCENT}" stroke-width="6" stroke-linecap="round" '
               f'stroke-dasharray="{2 * 3.14159 * r * 0.75:.1f} 999" transform="rotate(-90 {cx} {cy})"/>')
    out.append(f'<text x="{cx}" y="{cy + 8}" class="big" text-anchor="middle">{fmt(d["contributions"])}</text>')
    out.append(f'<text x="{cx}" y="{cy + 62}" class="cap" text-anchor="middle">contributions · 1 yr</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def activity_svg(d):
    days = d["days"][-DAYS:]
    w, h = 850, 260
    left, right, top, bottom = 50, 25, 62, 40
    pw, ph = w - left - right, h - top - bottom
    peak = max([c for _, c in days] + [1])
    step = max(1, -(-peak // 4))  # 4 gridlines, rounded up
    ymax = step * 4
    xs = [left + pw * i / (len(days) - 1) for i in range(len(days))]
    ys = [top + ph - ph * c / ymax for _, c in days]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">',
        '<title id="t">Contribution activity</title>',
        f'<style>.h{{font:700 17px {FONT};fill:{TEXT}}}.s{{font:400 12px {FONT};fill:{MUTED}}}'
        f'.ax{{font:400 10.5px {FONT};fill:{MUTED}}}</style>',
        '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{ACCENT}" stop-opacity=".35"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>'
        '</linearGradient></defs>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<rect x="25" y="22" width="4" height="16" rx="2" fill="{ACCENT}"/>',
        f'<text x="37" y="35" class="h">Contribution Activity</text>',
        f'<text x="{w - right}" y="35" class="s" text-anchor="end">{total} contributions · {active} active days · last {DAYS} days</text>',
    ]
    for i in range(5):
        y = top + ph - ph * i / 4
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{TRACK}"/>')
        out.append(f'<text x="{left - 10}" y="{y + 4:.1f}" class="ax" text-anchor="end">{step * i}</text>')
    for i in range(0, len(days), 10):
        dt = date.fromisoformat(days[i][0])
        out.append(f'<text x="{xs[i]:.1f}" y="{h - 16}" class="ax" text-anchor="middle">{dt:%b} {dt.day}</text>')
    out.append(f'<polygon points="{left},{top + ph} {line} {xs[-1]:.1f},{top + ph}" fill="url(#g)"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y, (_, c) in zip(xs, ys, days):
        if c:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{BG}" stroke="{ACCENT2}" stroke-width="1.6"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else collect()
    outdir = os.environ.get("OUT_DIR", "assets")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "stats.svg"), "w") as f:
        f.write(stats_svg(data))
    with open(os.path.join(outdir, "activity.svg"), "w") as f:
        f.write(activity_svg(data))
    print({k: v for k, v in data.items() if k != "days"})
