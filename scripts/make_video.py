"""Render a 4:5 LinkedIn video (1080x1350) of the African football talent map.

Reads the data already baked into docs/index.html, draws each frame with matplotlib,
and joins them with ffmpeg. Usage: python scripts/make_video.py <frames_dir> <out_dir>
"""
import json, re, sys, subprocess, math
from collections import Counter
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
FRAMES, OUT = Path(sys.argv[1]), Path(sys.argv[2])
FRAMES.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
for f in ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
          "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf"]:
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"

BG, INK, INK2, INK3 = "#ffffff", "#191919", "#55534f", "#8a8781"
ACCENT, BLUE, LAND_AF, LAND_OT = "#0f766e", "#8a8781", "#e3e1dc", "#f0efeb"
FPS, W, H = 24, 10.8, 13.5
METRICS = json.load(open(ROOT / "outputs" / "metrics.json"))

html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
P = json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
cols = P["columns"]; ib, il = cols.index("birth"), cols.index("league")
meta = P["meta"]; LXY, OXY, LAND = meta["league_xy"], meta["origin_xy"], meta["land"]
rows = [(r[ib], r[il]) for r in P["players"] if r[ib] in OXY and r[il] in LXY]
by_country = Counter(b for b, _ in rows)
order = [c for c, _ in by_country.most_common()]
routes = Counter(rows)
TOTAL, NCOUNTRIES, NLEAGUES = len(P["players"]), len(by_country), len({l for _, l in rows})

def arc(p0, p1, bend=0.18, n=40):
    p0, p1 = np.array(p0), np.array(p1)
    mid = (p0 + p1) / 2; d = p1 - p0
    ctrl = mid + np.array([-d[1], d[0]]) * bend
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * ctrl + t ** 2 * p1

ARCS = {k: arc(OXY[k[0]], LXY[k[1]]) for k in routes}
XR, YR = (-27, 48), (-36, 66)
MIN_ROUTE = 4

def base(alpha_map=1.0):
    fig = plt.figure(figsize=(W, H), dpi=100, facecolor=BG)
    ax = fig.add_axes([0.03, 0.075, 0.94, 0.68]); ax.set_xlim(*XR); ax.set_ylim(*YR); ax.axis("off")
    ax.set_aspect("auto")
    for key, col in (("other", LAND_OT), ("africa", LAND_AF)):
        for ring in LAND[key]:
            ax.add_patch(Polygon(ring, closed=True, fc=col, ec="white", lw=0.6, alpha=alpha_map, zorder=1))
    return fig, ax

def text(fig, x, y, s, size, color=INK, weight="regular", ha="left", alpha=1.0, va="baseline"):
    fig.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, alpha=alpha)

def footer(fig, alpha=1.0):
    text(fig, 0.05, 0.035, "Where Data Meets Human Stories  ·  AJ Nwosu", 18, INK2, "medium", alpha=alpha)
    text(fig, 0.95, 0.035, "Data: Transfermarkt (CC0)", 16, INK3, ha="right", alpha=alpha)

def draw_routes(ax, countries, alpha=1.0, highlight=None, dim=False):
    shown = [(k, n) for k, n in routes.items() if k[0] in countries]
    for (c, l), n in sorted(shown, key=lambda x: x[1]):
        if n < MIN_ROUTE and len(countries) > 1: continue
        a = ARCS[(c, l)]
        lw = 0.4 + 1.25 * math.sqrt(n)
        col = ACCENT if (highlight is None or c == highlight) else "#7fbab3"
        al = (0.5 if n >= MIN_ROUTE else 0.3) * alpha * (0.35 if dim else 1)
        ax.plot(a[:, 0], a[:, 1], color=col, lw=lw, alpha=al, solid_capstyle="round", zorder=3)
    arrivals = Counter()
    for (c, l), n in shown: arrivals[l] += n
    for l, n in arrivals.items():
        x, y = LXY[l]
        ax.scatter([x], [y], s=18 + 7 * math.sqrt(n) ** 1.6, color=INK, alpha=alpha * (0.5 if dim else 1),
                   edgecolor="white", lw=1.2, zorder=5)
    origin_n = Counter()
    for (c, l), n in shown: origin_n[c] += n
    for c, n in origin_n.items():
        x, y = OXY[c]
        ax.scatter([x], [y], s=14 + 6 * math.sqrt(n) ** 1.5, color=ACCENT, alpha=alpha * (0.5 if dim else 1),
                   edgecolor="white", lw=1.2, zorder=6)

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))

frames = []
def scene(seconds, fn):
    n = int(round(seconds * FPS))
    for i in range(n): frames.append((fn, i / max(n - 1, 1)))

# 1. Title
def s_title(t):
    fig = plt.figure(figsize=(W, H), dpi=100, facecolor=BG); a = ease(t * 2.5)
    text(fig, 0.08, 0.62, "Where do Africa's", 58, INK, "bold", alpha=a)
    text(fig, 0.08, 0.555, "footballers go?", 58, ACCENT, "bold", alpha=a)
    text(fig, 0.08, 0.48, f"{TOTAL:,} African-born players in Europe's top leagues", 24, INK2, alpha=ease(t * 2.5 - 0.4))
    footer(fig, a); return fig
scene(2.8, s_title)

# 2. Countries join one by one, biggest first
STEPS = order[:10] + [None]
def s_build_factory(k):
    shown = set(order[:k + 1]) if STEPS[k] is not None else set(order)
    prev = set(order[:k]) if k > 0 else set()
    def fn(t):
        fig, ax = base()
        draw_routes(ax, prev, 1.0)
        new = shown - prev
        draw_routes(ax, new, ease(t * 1.6))
        players = sum(by_country[c] for c in prev) + int(round(sum(by_country[c] for c in new) * ease(t * 1.6)))
        text(fig, 0.05, 0.925, "Routes from Africa to Europe", 34, INK, "bold")
        text(fig, 0.05, 0.885, "Birth country to first European league. Thicker = more players.", 22, INK2)
        if STEPS[k] is not None:
            text(fig, 0.05, 0.82, STEPS[k], 46, ACCENT, "bold")
            text(fig, 0.05, 0.79, f"{by_country[STEPS[k]]} players", 22, INK2, "medium")
        else:
            text(fig, 0.05, 0.82, f"+ {NCOUNTRIES - 10} more countries", 46, ACCENT, "bold")
            text(fig, 0.05, 0.79, f"{NCOUNTRIES} countries · {NLEAGUES} European leagues", 22, INK2, "medium")
        text(fig, 0.95, 0.82, f"{players:,}", 46, INK, "bold", ha="right")
        text(fig, 0.95, 0.79, "players so far", 22, INK2, ha="right")
        footer(fig); return fig
    return fn
for k in range(len(STEPS)):
    scene(0.95 if STEPS[k] is not None else 1.6, s_build_factory(k))

def s_hold(t):
    fig, ax = base(); draw_routes(ax, set(order))
    text(fig, 0.05, 0.925, "Routes from Africa to Europe", 34, INK, "bold")
    text(fig, 0.05, 0.885, "Birth country to first European league. Thicker = more players.", 22, INK2)
    text(fig, 0.05, 0.82, "5 countries, over half", 46, ACCENT, "bold")
    text(fig, 0.05, 0.79, "Nigeria, Senegal, Ghana, Côte d'Ivoire and Cameroon", 22, INK2, "medium")
    text(fig, 0.95, 0.82, f"{TOTAL:,}", 46, INK, "bold", ha="right")
    text(fig, 0.95, 0.79, "players", 22, INK2, ha="right")
    footer(fig); return fig
scene(2.6, s_hold)

# 3. Stepping stones
STONES = {"C1": "Switzerland", "BE1": "Belgium"}
def s_stones(t):
    fig, ax = base(); draw_routes(ax, set(order), dim=True)
    a = ease(t * 2)
    for code, name in STONES.items():
        x, y = LXY[code]
        ax.scatter([x], [y], s=900 + 500 * ease(t * 2), facecolor="none", edgecolor=ACCENT, lw=4, alpha=a, zorder=8)
        ax.text(x + 2.4, y + (2.0 if code == "BE1" else -3.6), name, fontsize=24, color=INK, fontweight="semibold",
                alpha=a, zorder=9, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none", alpha=0.9 * a))
    text(fig, 0.05, 0.925, "The first stop matters", 34, INK, "bold")
    text(fig, 0.05, 0.885, "Most players start outside the Big 5 leagues.", 22, INK2)
    text(fig, 0.05, 0.815, "Switzerland and Belgium", 40, ACCENT, "bold", alpha=a)
    text(fig, 0.05, 0.78, "send more than 4 in 10 of them on to the Big 5", 24, INK, "medium", alpha=ease(t * 2 - 0.3))
    footer(fig); return fig
scene(4.2, s_stones)

# 4. The flow is growing
early = METRICS["share_of_new_arrivals_born_in_africa"]["2008_2014"]
late = METRICS["share_of_new_arrivals_born_in_africa"]["2015_2025"]
def s_growth(t):
    fig = plt.figure(figsize=(W, H), dpi=100, facecolor=BG)
    text(fig, 0.08, 0.84, "The flow is growing", 44, INK, "bold")
    text(fig, 0.08, 0.80, "Newcomers to Europe's core leagues who were born in Africa", 21, INK2)
    a1, a2 = ease(t * 3), ease(t * 3 - 0.9)
    text(fig, 0.08, 0.62, f"1 in {round(1 / early)}", 96, INK3, "bold", alpha=a1)
    text(fig, 0.08, 0.575, "2008 to 2014", 24, INK2, "medium", alpha=a1)
    text(fig, 0.08, 0.40, f"1 in {round(1 / late)}", 120, ACCENT, "bold", alpha=a2)
    text(fig, 0.08, 0.35, "2015 to 2025", 24, INK2, "medium", alpha=a2)
    footer(fig); return fig
scene(4.4, s_growth)

# 5. End card
def s_end(t):
    fig = plt.figure(figsize=(W, H), dpi=100, facecolor=BG); a = ease(t * 2.5)
    text(fig, 0.08, 0.60, "African Football", 56, INK, "bold", alpha=a)
    text(fig, 0.08, 0.535, "Talent Map", 56, ACCENT, "bold", alpha=a)
    text(fig, 0.08, 0.46, "Explore every route, player and pathway.", 26, INK2, alpha=a)
    text(fig, 0.08, 0.42, "Link in the comments.", 26, INK, "semibold", alpha=ease(t * 2.5 - 0.3))
    footer(fig, a); return fig
scene(3.4, s_end)

for i, (fn, t) in enumerate(frames):
    fig = fn(t); fig.savefig(FRAMES / f"f{i:04d}.png", dpi=100, facecolor=BG); plt.close(fig)
print(f"{len(frames)} frames, {len(frames) / FPS:.1f}s")
mp4 = OUT / "african_football_talent_map_4x5.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FRAMES / "f%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(mp4)], check=True)
gif = OUT / "african_football_talent_map_preview.gif"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                "fps=10,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                str(gif)], check=True)
print(mp4, mp4.stat().st_size // 1024, "KB;", gif, gif.stat().st_size // 1024, "KB")
