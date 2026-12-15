#!/usr/bin/env python3
"""GitHub Squares: her kart kirmizi karelerden olusan, kendini kuran animasyonlu SVG'ler uretir.
Kullanim: GITHUB_TOKEN=... python generate.py   (token yoksa ornek veriyle calisir)
Onizleme (animasyonsuz): PREVIEW=1 python generate.py
"""
import json, os, re, io, math, zlib, urllib.request, datetime as dt
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "assets")
CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
LOGIN = os.environ.get("PROFILE_LOGIN") or CFG["login"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")
PREVIEW = bool(os.environ.get("PREVIEW"))
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
W = 840

THEMES = {
    "dark":  dict(bg="#0a0a0b", border="#2a1012", fg="#e6edf3", dim="#8b949e", accent="#ff3b43",
                  lv=["#1c1012", "#5c1519", "#9b1c22", "#d3272e", "#ff4d54"]),
    "light": dict(bg="#ffffff", border="#e5d5d6", fg="#1f2328", dim="#656d76", accent="#d1242f",
                  lv=["#f1e6e7", "#f4b6b9", "#ec7f85", "#d1242f", "#8e1119"]),
}

# ---------- veri ----------
def http(url, data=None, headers=None):
    h = {"User-Agent": "github-squares"}
    if TOKEN: h["Authorization"] = "bearer " + TOKEN
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    return urllib.request.urlopen(req, timeout=30).read()

def sample():
    today = dt.date.today()
    days = []
    for i in range(371, -1, -1):
        d = today - dt.timedelta(days=i)
        days.append({"date": d.isoformat(), "contributionCount": 0})
    return dict(name=LOGIN, bio="", location="", avatar=None, followers=0, following=0,
                commits=0, prs=0, issues=0, stars=0, repos=0, days=days,
                langs={"Python": 5, "Shell": 3, "HTML": 2},
                repo_cards=[], log=[])

def fetch():
    if not TOKEN: return sample()
    q = """query($l:String!){user(login:$l){name bio location avatarUrl followers{totalCount} following{totalCount}
      repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{name description stargazerCount isPrivate primaryLanguage{name}
          languages(first:6,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
      contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
        contributionCalendar{weeks{contributionDays{contributionCount date}}}}}}"""
    body = json.dumps({"query": q, "variables": {"l": LOGIN}}).encode()
    u = json.loads(http("https://api.github.com/graphql", body))["data"]["user"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    repos = [r for r in u["repositories"]["nodes"] if not r["isPrivate"]]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cards = sorted(repos, key=lambda r: (-r["stargazerCount"]))[:4]
    cards = [dict(name=r["name"], desc=r["description"] or "", lang=(r["primaryLanguage"] or {}).get("name", ""),
                  stars=r["stargazerCount"]) for r in cards]
    log = []
    try:
        ev = json.loads(http(f"https://api.github.com/users/{LOGIN}/events/public"))
        for e in ev:
            if e["type"] == "PushEvent":
                for c in reversed(e["payload"].get("commits", [])):
                    log.append((c["sha"][:7], c["message"].split("\n")[0]))
    except Exception:
        pass
    return dict(name=u["name"] or LOGIN, bio=u["bio"] or "", location=u["location"] or "",
                avatar=u["avatarUrl"], followers=u["followers"]["totalCount"], following=u["following"]["totalCount"],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                issues=cc["totalIssueContributions"], stars=sum(r["stargazerCount"] for r in repos),
                repos=u["repositories"]["totalCount"], days=days, langs=langs, repo_cards=cards, log=log[:6])

# ---------- piksel yazi tipi (5x7) ----------
F = {}
def _f(ch, rows): F[ch] = rows.split(",")
for ch, r in {
 "A":"01110,10001,10001,11111,10001,10001,10001","B":"11110,10001,10001,11110,10001,10001,11110",
 "C":"01111,10000,10000,10000,10000,10000,01111","D":"11110,10001,10001,10001,10001,10001,11110",
 "E":"11111,10000,10000,11110,10000,10000,11111","F":"11111,10000,10000,11110,10000,10000,10000",
 "G":"01111,10000,10000,10111,10001,10001,01111","H":"10001,10001,10001,11111,10001,10001,10001",
 "I":"11111,00100,00100,00100,00100,00100,11111","J":"00111,00010,00010,00010,00010,10010,01100",
 "K":"10001,10010,10100,11000,10100,10010,10001","L":"10000,10000,10000,10000,10000,10000,11111",
 "M":"10001,11011,10101,10101,10001,10001,10001","N":"10001,11001,10101,10011,10001,10001,10001",
 "O":"01110,10001,10001,10001,10001,10001,01110","P":"11110,10001,10001,11110,10000,10000,10000",
 "Q":"01110,10001,10001,10001,10101,10010,01101","R":"11110,10001,10001,11110,10100,10010,10001",
 "S":"01111,10000,10000,01110,00001,00001,11110","T":"11111,00100,00100,00100,00100,00100,00100",
 "U":"10001,10001,10001,10001,10001,10001,01110","V":"10001,10001,10001,10001,10001,01010,00100",
 "W":"10001,10001,10001,10101,10101,11011,10001","X":"10001,10001,01010,00100,01010,10001,10001",
 "Y":"10001,10001,01010,00100,00100,00100,00100","Z":"11111,00001,00010,00100,01000,10000,11111",
 "0":"01110,10001,10011,10101,11001,10001,01110","1":"00100,01100,00100,00100,00100,00100,01110",
 "2":"01110,10001,00001,00110,01000,10000,11111","3":"11110,00001,00001,01110,00001,00001,11110",
 "4":"00010,00110,01010,10010,11111,00010,00010","5":"11111,10000,11110,00001,00001,10001,01110",
 "6":"00110,01000,10000,11110,10001,10001,01110","7":"11111,00001,00010,00100,01000,01000,01000",
 "8":"01110,10001,10001,01110,10001,10001,01110","9":"01110,10001,10001,01111,00001,00010,01100",
 "-":"00000,00000,00000,11111,00000,00000,00000","_":"00000,00000,00000,00000,00000,00000,11111",
 " ":"00000,00000,00000,00000,00000,00000,00000"}.items(): _f(ch, r)
TR = str.maketrans("İıŞşĞğÜüÖöÇç", "IISSGGUUOOCC")

def sq(x, y, s, color, delay):
    st = "" if PREVIEW else f' class="s" style="animation-delay:{delay:.2f}s"'
    op = ' opacity="1"' if PREVIEW else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" rx="1" fill="{color}"{st}{op}/>'

def pixel_text(text, x, y, s, color, d0=0.0):
    text = text.translate(TR).upper()
    out, cx, k = [], x, 0
    for ch in text:
        g = F.get(ch, F[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    out.append(sq(cx + c * s, y + r * s, s - 1, color, d0 + (k * 0.05 + c * 0.02)))
        cx += 6 * s; k += 1
    return "".join(out), cx - x

# ---------- ortak cerceve ----------
def svg(h, body, t, title=None, cmd=""):
    css = "" if PREVIEW else (".s{opacity:0;animation:b 12s ease-in-out infinite both}"
        "@keyframes b{0%{opacity:0}6%{opacity:1}88%{opacity:1}96%{opacity:0}100%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.s{animation:none;opacity:1}}")
    head = ""
    if title:
        head = (f'<rect x="24" y="26" width="10" height="10" rx="1" fill="{t["accent"]}"/>'
                f'<text x="44" y="36" font-family="{MONO}" font-size="14" font-weight="700" fill="{t["fg"]}">{escape(title)}'
                f'<tspan font-weight="400" fill="{t["dim"]}" font-size="12"> {escape(cmd)}</tspan></text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">'
            f'<style>{css}text{{font-family:{MONO}}}</style>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="8" fill="{t["bg"]}" stroke="{t["border"]}"/>{head}{body}</svg>')

def trunc(s, n): return s if len(s) <= n else s[:n - 1] + "…"

# ---------- kartlar ----------
def avatar_levels(url, n=24):
    try:
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(http(url))).convert("L").resize((n, n))
        im = ImageOps.autocontrast(im)
        return [[min(4, int(im.getpixel((x, y)) / 52)) for x in range(n)] for y in range(n)]
    except Exception:
        return None

def header(D, t):
    n, cell = 24, 8
    lv = avatar_levels(D["avatar"], n) if D["avatar"] else None
    b = []
    for y in range(n):
        for x in range(n):
            if math.hypot(x - n / 2 + .5, y - n / 2 + .5) > n / 2: continue
            if lv: L = lv[y][x]
            else:  # siluet yedegi
                head = math.hypot(x - 11.5, y - 9) < 5.5
                body = y > 16 and abs(x - 11.5) < 4 + (y - 16) * 1.3
                L = 3 if (head or body) else 0
            b.append(sq(24 + x * cell, 24 + y * cell, cell - 1.4, t["lv"][L], (x + y) * 0.035))
    first = (D["name"] or LOGIN).split()[0]
    s = max(4, min(8, int(520 / (6 * max(1, len(first))))))
    txt, _ = pixel_text(first, 250, 40, s, t["accent"], 0.3)
    y = 40 + 7 * s + 30
    bio = D["bio"] or CFG.get("bio") or f"github.com/{LOGIN}"
    loc = D["location"] or CFG.get("location")
    b.append(txt)
    b.append(f'<text x="250" y="{y}" font-size="14" font-weight="700" fill="{t["fg"]}">{escape(trunc(bio, 62))}</text>')
    if loc:
        b.append(f'<rect x="250" y="{y+14}" width="8" height="8" fill="{t["accent"]}"/>'
                 f'<text x="266" y="{y+22}" font-size="12" fill="{t["dim"]}">{escape(loc)}</text>')
    b.append(f'<text x="250" y="{y+44}" font-size="12" fill="{t["dim"]}">{D["followers"]} followers · {D["following"]} following</text>')
    return svg(232, "".join(b), t)

def about(D, t):
    log = list(D["log"]) or [("0000000", "henüz herkese açık commit yok — ilk commit'ini at")]
    log = (log + [("-------", m) for m in CFG.get("extra_log", [])])[:7]
    b = []
    for i, (h, m) in enumerate(log):
        y = 62 + i * 28
        if i < len(log) - 1:
            b.append(f'<rect x="30" y="{y+8}" width="2" height="20" fill="{t["accent"]}"/>')
        b.append(sq(26, y - 3, 10, t["accent"], i * 0.2) if i else f'<rect x="26" y="{y-3}" width="10" height="10" fill="none" stroke="{t["accent"]}" stroke-width="2"/>')
        head = f'<tspan fill="{t["accent"]}" font-weight="700">(HEAD → main) </tspan>' if i == 0 else ""
        b.append(f'<text x="52" y="{y+6}" font-size="13" fill="{t["dim"]}">{escape(h)} {head}'
                 f'<tspan fill="{t["fg"]}" font-weight="700">{escape(trunc(m, 72))}</tspan></text>')
    return svg(62 + len(log) * 28 + 12, "".join(b), t, "about", "git log --graph")

def stack(D, t):
    items = CFG["stack"]
    per, tw = 8, 96
    b = []
    for i, name in enumerate(items):
        x, y = 24 + (i % per) * tw + 20, 56 + (i // per) * 84
        b.append(f'<rect x="{x}" y="{y}" width="40" height="40" rx="4" fill="none" stroke="{t["lv"][2]}"/>')
        for k in range(4):
            for j in range(4):
                if (zlib.crc32(name.encode()) >> (k * 4 + j)) & 1 or (k + j) % 5 == 0:
                    b.append(sq(x + 5 + j * 8, y + 5 + k * 8, 6.5, t["lv"][3], i * 0.12 + (k + j) * 0.04))
        b.append(f'<text x="{x+20}" y="{y+60}" text-anchor="middle" font-size="12" font-weight="700" fill="{t["fg"]}">{escape(trunc(name, 11))}</text>')
    rows = (len(items) + per - 1) // per
    return svg(56 + rows * 84 + 8, "".join(b), t, "stack", f"ls ~/stack | wc -l   # {len(items)}")

def stats_langs(D, t):
    vals = [("commits", D["commits"]), ("PRs", D["prs"]), ("issues", D["issues"]), ("stars", D["stars"]), ("repos", D["repos"])]
    mx = max(1, max(v for _, v in vals))
    b = []
    for i, (n, v) in enumerate(vals):
        x = 30 + i * 74
        cnt = 0 if v == 0 else max(1, round(10 * v / mx))
        for k in range(cnt):
            b.append(sq(x, 230 - k * 15, 12, t["lv"][4 if k == cnt - 1 else 3], i * 0.15 + k * 0.08))
        b.append(f'<text x="{x+6}" y="{222-cnt*15-6}" text-anchor="middle" font-size="12" font-weight="700" fill="{t["fg"]}">{v}</text>')
        b.append(f'<text x="{x+6}" y="250" text-anchor="middle" font-size="11" fill="{t["dim"]}">{n}</text>')
    # diller
    langs = sorted(D["langs"].items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in langs) or 1
    b.append(f'<text x="470" y="66" font-size="12" font-weight="700" fill="{t["fg"]}">languages</text>')
    cells = 60; alloc = []
    for name, v in langs: alloc.append([name, max(1, round(cells * v / total))])
    while sum(a[1] for a in alloc) > cells: alloc[0][1] -= 1
    while sum(a[1] for a in alloc) < cells and alloc: alloc[0][1] += 1
    seq = [i for i, a in enumerate(alloc) for _ in range(a[1])]
    shades = [4, 3, 2, 1, 0]
    for idx, li in enumerate(seq):
        x, y = 470 + (idx % 10) * 17, 84 + (idx // 10) * 17
        b.append(sq(x, y, 14, t["lv"][shades[li] if shades[li] else 1], 0.4 + idx * 0.03))
    for i, (name, v) in enumerate(langs):
        y = 96 + i * 26
        b.append(f'<rect x="660" y="{y-9}" width="10" height="10" fill="{t["lv"][shades[i] if shades[i] else 1]}"/>'
                 f'<text x="678" y="{y}" font-size="12" fill="{t["fg"]}">{escape(trunc(name, 12))}</text>'
                 f'<text x="796" y="{y}" text-anchor="end" font-size="12" fill="{t["dim"]}">{100*v/total:.0f}%</text>')
    return svg(272, "".join(b), t, "stats", "gh api user --jq '.contributions'")

def streak(D, t):
    days = D["days"][-371:]
    mx = max([d["contributionCount"] for d in days] + [1])
    first = dt.date.fromisoformat(days[0]["date"]); off = (first.weekday() + 1) % 7
    b, pitch, c = [], 14, 11
    last_m = None
    for i, d in enumerate(days):
        col, row = (i + off) // 7, (i + off) % 7
        x, y = 54 + col * pitch, 80 + row * pitch
        n = d["contributionCount"]
        L = 0 if n == 0 else min(4, 1 + int(3 * (n - 1) / max(1, mx - 1))) if mx > 1 else 4
        b.append(sq(x, y, c, t["lv"][L], col * 0.025 + row * 0.01))
        m = d["date"][5:7]
        if m != last_m and row < 3:
            b.append(f'<text x="{x}" y="72" font-size="10" fill="{t["dim"]}">{dt.date.fromisoformat(d["date"]).strftime("%b")}</text>'); last_m = m
    for r, nm in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.append(f'<text x="24" y="{89+r*pitch}" font-size="10" fill="{t["dim"]}">{nm}</text>')
    cur = best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0; best = max(best, run)
    for d in reversed(days):
        if d["contributionCount"]: cur += 1
        elif d is days[-1]: continue
        else: break
    tot = sum(d["contributionCount"] for d in days)
    b.append(f'<text x="24" y="{80+7*pitch+26}" font-size="12" fill="{t["dim"]}">{tot} contributions · '
             f'<tspan fill="{t["accent"]}" font-weight="700">streak {cur} gün</tspan> · en uzun {best} gün</text>')
    return svg(80 + 7 * pitch + 44, "".join(b), t, "streak", "git log --since='1 year ago'")

def projects(D, t):
    cards = D["repo_cards"]
    if not cards:
        return svg(110, f'<text x="24" y="72" font-size="13" fill="{t["dim"]}">herkese açık depo eklendikçe burada görünecek</text>', t, "projects", "gh repo list --pinned")
    b = []
    for i, r in enumerate(cards):
        x, y = 24 + (i % 2) * 400, 56 + (i // 2) * 100
        b.append(f'<rect x="{x}" y="{y}" width="388" height="88" rx="6" fill="none" stroke="{t["border"]}"/>'
                 f'<text x="{x+14}" y="{y+26}" font-size="14" font-weight="700" fill="{t["accent"]}">{escape(trunc(r["name"], 34))}</text>'
                 f'<text x="{x+14}" y="{y+48}" font-size="12" fill="{t["dim"]}">{escape(trunc(r["desc"] or "—", 52))}</text>')
        if r["lang"]:
            b.append(sq(x + 14, y + 64, 9, t["lv"][3], i * 0.2) + f'<text x="{x+30}" y="{y+73}" font-size="11" fill="{t["fg"]}">{escape(r["lang"])}</text>')
        b.append(f'<text x="{x+374}" y="{y+73}" text-anchor="end" font-size="11" fill="{t["dim"]}">★ {r["stars"]}</text>')
    rows = (len(cards) + 1) // 2
    return svg(56 + rows * 100 + 4, "".join(b), t, "projects", "gh repo list --pinned")

def main():
    os.makedirs(OUT, exist_ok=True)
    D = fetch()
    for tn, t in THEMES.items():
        for name, fn in (("header", header), ("about", about), ("stack", stack), ("stats", stats_langs),
                         ("streak", streak), ("projects", projects)):
            open(os.path.join(OUT, f"{name}-{tn}.svg"), "w", encoding="utf-8").write(fn(D, t))
    print("tamam:", len(os.listdir(OUT)), "svg")

if __name__ == "__main__":
    main()
