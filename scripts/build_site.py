"""Build the interactive project page (docs/index.html) for GitHub Pages.

Called from the notebook's last section with the tables it has already computed.
The page loads Plotly.js from its CDN; everything else (data and charts) is inside the one HTML file.
"""
import json
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

INK, INK2, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#c4c4c4"
ACCENT, BLUE = "#0f766e", "#8a8781"
FONT = dict(family="Inter, Helvetica, Arial, sans-serif", size=13, color=INK)


def _layout(fig, height=440, **kw):
    base = dict(font=FONT, paper_bgcolor="white", plot_bgcolor="white", height=height,
                margin=dict(l=10, r=20, t=10, b=40), hoverlabel=dict(bgcolor="white", font_size=13), showlegend=False)
    base.update(kw)
    fig.update_layout(**base)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GREY)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GREY)
    return fig


def _fig_json(fig):
    return json.loads(fig.to_json())


def land_rings(geojson_path, bbox=(-30, -40, 55, 72)):
    """Country outlines inside the map window, as rounded lon/lat rings, split into Africa and the rest."""
    gj = json.load(open(geojson_path))
    out = {"africa": [], "other": []}
    for f in gj["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            ring = poly[0]
            xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
            if max(xs) < bbox[0] or min(xs) > bbox[2] or max(ys) < bbox[1] or min(ys) > bbox[3]:
                continue
            key = "africa" if f["properties"]["continent"] == "Africa" else "other"
            out[key].append([[round(x, 2), round(y, 2)] for x, y in ring])
    return out


def build_site(out_path, players, routes_meta, share, gate, med, counts, academies, academy_country,
               dia, prof, examples, flows, left, right, big5_names, metrics, source, geojson_path,
               nat=None, route_cmp=None, stars_born_elsewhere=None, lr=None):
    """players: one row per African-born player in Europe with columns
    name, birth, cit, pos, league, year, age, big5, peak, archetype."""
    figs = {}

    # Sankey
    nodes = left + right
    idx = {n: i for i, n in enumerate(left)}
    idx.update({n: len(left) + i for i, n in enumerate(right)})
    sk = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(label=nodes, pad=12, thickness=14, line=dict(width=0),
                  color=[INK] * len(left) + [ACCENT if n in big5_names else INK for n in right],
                  hovertemplate="%{label}: %{value} players<extra></extra>"),
        link=dict(source=flows.src.map(idx).tolist(), target=flows.dst.map(idx).tolist(), value=flows.n.tolist(),
                  color=["rgba(15,118,110,0.45)" if d in big5_names else "rgba(160,160,160,0.35)" for d in flows.dst],
                  hovertemplate="%{source.label} → %{target.label}: %{value} players<extra></extra>")))
    figs["sankey"] = _fig_json(_layout(sk, height=620, margin=dict(l=10, r=10, t=10, b=10)))

    # Share of new arrivals
    f = go.Figure(go.Scatter(x=share.index.tolist(), y=share.pct.tolist(), mode="lines+markers",
                             line=dict(color=ACCENT, width=2.5), marker=dict(size=8, line=dict(color="white", width=2)),
                             customdata=np.c_[share.african, share["all"]].tolist(),
                             hovertemplate="%{x}: %{y:.1%} born in Africa<br>%{customdata[0]} of %{customdata[1]} newcomers<extra></extra>"))
    _layout(f, height=380)
    f.update_yaxes(tickformat=".0%", rangemode="tozero")
    figs["share"] = _fig_json(f)

    # Stepping stones
    g = gate.sort_values("mean")
    f = go.Figure(go.Bar(x=g["mean"].tolist(), y=g.index.tolist(), orientation="h",
                         marker_color=[ACCENT if v >= 0.4 else GREY for v in g["mean"]],
                         text=[f"{v:.0%}" for v in g["mean"]], textposition="outside",
                         customdata=g["size"].tolist(),
                         hovertemplate="Started in %{y}: %{x:.0%} later reached the Big 5<br>(of %{customdata} players)<extra></extra>"))
    _layout(f, height=440)
    f.update_xaxes(tickformat=".0%", range=[0, g["mean"].max() * 1.25])
    figs["gate"] = _fig_json(f)

    # Value by age
    f = go.Figure()
    for flag, name, color, w in [(True, "African-born", ACCENT, 3), (False, "All other players", INK2, 2)]:
        f.add_trace(go.Scatter(x=med.index.tolist(), y=med[flag].tolist(), name=name, mode="lines+markers",
                               line=dict(color=color, width=w), marker=dict(size=7, line=dict(color="white", width=1.5)),
                               customdata=counts[flag].tolist(),
                               hovertemplate=name + ", age %{x}: €%{y:.2f}m median<br>%{customdata:,} moves<extra></extra>"))
    _layout(f, height=420, showlegend=True, legend=dict(orientation="h", y=1.08, x=0), hovermode="x unified")
    f.update_xaxes(title="Age at transfer", dtick=2)
    f.update_yaxes(tickprefix="€", ticksuffix="m", rangemode="tozero")
    figs["value"] = _fig_json(f)

    # Academies
    a = academies.head(15).iloc[::-1]
    f = go.Figure(go.Bar(x=a.values.tolist(), y=[f"{k} ({academy_country[k]})" for k in a.index], orientation="h",
                         marker_color=[ACCENT if i >= len(a) - 3 else GREY for i in range(len(a))],
                         text=a.values.tolist(), textposition="outside",
                         hovertemplate="%{y}: %{x} players straight into a European league<extra></extra>"))
    _layout(f, height=500)
    f.update_xaxes(range=[0, a.max() * 1.15])
    figs["academies"] = _fig_json(f)

    # Diaspora
    f = go.Figure(go.Bar(x=dia.born_abroad.tolist(), y=dia.index.tolist(), orientation="h",
                         marker_color=[ACCENT if v >= 0.5 else GREY for v in dia.born_abroad],
                         text=[f"{v:.0%}" for v in dia.born_abroad], textposition="outside",
                         customdata=dia.players.tolist(),
                         hovertemplate="%{y}: %{x:.0%} born outside Africa<br>(of %{customdata} players)<extra></extra>"))
    _layout(f, height=560)
    f.update_xaxes(tickformat=".0%", range=[0, 1.08])
    figs["diaspora"] = _fig_json(f)

    # National teams: born in the country vs born elsewhere, stacked to 100%
    nat_html = ""
    if nat is not None:
        f = go.Figure()
        home = (1 - nat.born_elsewhere)
        f.add_trace(go.Bar(x=home.tolist(), y=nat.index.tolist(), orientation="h", name="Born in the country",
                           marker=dict(color=GREY, line=dict(color="white", width=2)),
                           customdata=nat.players.tolist(),
                           hovertemplate="%{y}: %{x:.0%} born in the country<br>(of %{customdata} capped players)<extra></extra>"))
        f.add_trace(go.Bar(x=nat.born_elsewhere.tolist(), y=nat.index.tolist(), orientation="h", name="Born elsewhere",
                           marker=dict(color=ACCENT, line=dict(color="white", width=2)),
                           text=[f"{v:.0%}" if v >= 0.05 else "" for v in nat.born_elsewhere], textposition="inside", textangle=0, insidetextanchor="end",
                           textfont=dict(color="white", size=12),
                           customdata=np.c_[nat.players, nat.top_birthplaces.replace("", "elsewhere in Africa")].tolist(),
                           hovertemplate="%{y}: %{x:.0%} born elsewhere<br>Mostly %{customdata[1]}<br>(of %{customdata[0]} capped players)<extra></extra>"))
        _layout(f, height=560, barmode="stack", showlegend=True, legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, traceorder="normal"),
                uniformtext=dict(minsize=11, mode="show"),
                margin=dict(l=10, r=20, t=60, b=40))
        f.update_xaxes(tickformat=".0%", range=[0, 1])
        figs["nations"] = _fig_json(f)
        r = route_cmp
        def row(label, fmt, key):
            return (f"<tr><th scope='row'>{label}</th><td>{fmt(r.loc['Born in the country', key])}</td>"
                    f"<td>{fmt(r.loc['Born elsewhere', key])}</td></tr>")
        nat_html = ("<table class='cmp'><thead><tr><th scope='col'></th><th scope='col'><i style='background:var(--muted)'></i>Born in the country</th>"
                    "<th scope='col'><i style='background:var(--accent)'></i>Born elsewhere</th></tr></thead><tbody>"
                    + row("Players at clubs in the data", lambda v: f"{int(v):,}", "players")
                    + row("Typical peak value", lambda v: f"€{v:.1f}m", "median_peak_eur_m")
                    + row("At a Big 5 club now", lambda v: f"{v:.0%}", "at_big5_club")
                    + row("Typical caps", lambda v: f"{v:g}", "median_caps")
                    + "</tbody></table>")

    # Who makes the Big 5: odds ratios with 90% intervals, log scale
    lr_html = ""
    if lr is not None:
        o = lr["odds"][::-1]
        f = go.Figure(go.Scatter(
            x=[r["odds_ratio"] for r in o], y=[r["name"] for r in o], mode="markers",
            marker=dict(size=11, color=[ACCENT if r["clear"] else GREY for r in o], line=dict(color="white", width=1.5)),
            error_x=dict(type="data", symmetric=False, thickness=3, width=0,
                         array=[r["high_90"] - r["odds_ratio"] for r in o],
                         arrayminus=[r["odds_ratio"] - r["low_90"] for r in o], color=GREY),
            customdata=[[r["low_90"], r["high_90"], "clearly changes the odds" if r["clear"] else "no clear difference"] for r in o],
            hovertemplate="%{y}<br>Odds x%{x:.2f} (90%: %{customdata[0]:.2f} to %{customdata[1]:.2f})<br>%{customdata[2]}<extra></extra>"))
        _layout(f, height=560, margin=dict(l=10, r=20, t=10, b=50))
        f.add_vline(x=1, line=dict(color=INK2, width=1, dash="dot"))
        f.update_xaxes(type="log", tickvals=[0.1, 0.25, 0.5, 1, 2, 4, 10], ticktext=["0.1x", "0.25x", "0.5x", "1x", "2x", "4x", "10x"],
                       range=[-1.1, 1.15], title="Odds of reaching the Big 5 (1x = no change)")
        figs["big5"] = _fig_json(f)
        c17 = lr["cut17"]
        lr_html = (f"<div class='tiles'><div class='tile'><b>{lr['auc']:.2f}</b><span>how well it ranks unseen players (0.5 = coin flip, 1 = perfect)</span></div>"
                   f"<div class='tile'><b>{lr['top_quarter']:.0%} vs {lr['bottom_quarter']:.0%}</b><span>reached the Big 5 in its top vs bottom quarter of predictions</span></div>"
                   f"<div class='tile'><b>{lr['base_rate']:.0%}</b><span>of these {lr['players']} players reached the Big 5 overall</span></div></div>"
                   f"<p class='note'>The 5:1 rule: missing a future Big 5 player costs five times a false alarm, so the cutoff drops to about 0.17. "
                   f"On {lr['test_n']} held-out players the model then flags {c17['flagged']:.0%} and catches {c17['caught']:.0%} of those who made it, "
                   f"but simply keeping everyone on the list costs less ({lr['flag_all_cost']} against {int(c17['cost'])}). It can rank players, but it can't safely rule many out.</p>")

    # Archetypes: one small panel per career type, same axes, one dot per player
    from plotly.subplots import make_subplots
    arche_order = list(prof.index)
    arche_colors = dict(zip(arche_order, [ACCENT] * 4))  # panels are titled, so one accent is enough
    pa = players.dropna(subset=["archetype", "age"])
    f = make_subplots(rows=2, cols=2, shared_xaxes=True, shared_yaxes=True,
                      subplot_titles=[f"{a} ({int((pa.archetype == a).sum())} players)" for a in arche_order],
                      horizontal_spacing=0.04, vertical_spacing=0.12)
    for i, arch in enumerate(arche_order, start=1):
        d = pa[pa.archetype == arch]
        f.add_trace(go.Scatter(x=d.age.round(1).tolist(), y=(d.peak / 1e6).round(2).tolist(), mode="markers", name=arch,
                               marker=dict(size=7, color=arche_colors[arch], opacity=0.75, line=dict(color="white", width=1)),
                               customdata=np.c_[d.name, d.birth, d.league].tolist(),
                               hovertemplate="<b>%{customdata[0]}</b> (" + arch + ")<br>Born in %{customdata[1]}<br>"
                                             "First league: %{customdata[2]} at %{x}<br>Peak value €%{y}m<extra></extra>"),
                    row=(i - 1) // 2 + 1, col=(i - 1) % 2 + 1)
    _layout(f, height=640, margin=dict(l=10, r=10, t=40, b=50))
    f.update_annotations(font=dict(size=14, color=INK))
    f.update_xaxes(range=[15.3, 30.5], dtick=4)
    f.update_xaxes(title="Age at first European move", row=2)
    f.update_yaxes(type="log", tickvals=[0.1, 1, 10, 100], ticktext=["€0.1m", "€1m", "€10m", "€100m"], range=[-1.7, 2.3])
    f.update_yaxes(title="Peak market value", col=1)
    figs["archetypes"] = _fig_json(f)

    arche_cards = [dict(name=a, players=int(prof.loc[a, "players"]), age=round(float(prof.loc[a, "age_first_eu"]), 1),
                        leagues=round(float(prof.loc[a, "n_leagues"]), 1), years=round(float(prof.loc[a, "years_in_europe"]), 1),
                        peak=round(float(prof.loc[a, "peak_value_m"]), 1), big5=round(float(prof.loc[a, "big5_share"]), 2),
                        examples=examples.get(a, ""), color=arche_colors[a]) for a in arche_order]

    from plotly.offline import get_plotlyjs_version
    page = TEMPLATE.replace("__PLOTLYJS__", get_plotlyjs_version()).replace("__NATCMP__", nat_html).replace("__LR__", lr_html)
    routes_meta = dict(routes_meta, land=land_rings(geojson_path))
    payload = dict(players=json.loads(players.to_json(orient="values")), columns=list(players.columns),
                   meta=routes_meta, figs=figs, archetypes=arche_cards, metrics=metrics, source=source)
    page = page.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(page, encoding="utf-8")
    (Path(out_path).parent / ".nojekyll").write_text("")
    return Path(out_path)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>African Football Talent Map</title>
<meta name="description" content="Where Africa's footballers go in Europe, how they get there, and how their value grows. Interactive data story.">
<meta property="og:title" content="African Football Talent Map">
<meta property="og:description" content="2,667 African-born players, 49 countries, 23 European leagues. Explore the routes, the stepping stones and the value curve.">
<meta name="color-scheme" content="light dark">
<script src="https://cdn.plot.ly/plotly-__PLOTLYJS__.min.js" charset="utf-8"></script>
<style>
  :root {
    color-scheme: light;
    --bg:#ffffff; --surface:#f5f5f4; --surface-2:#ececea; --border:#e2e2e0;
    --ink:#191919; --ink2:#55534f; --ink3:#6b6863;
    --accent:#0f766e; --accent-text:#0f766e; --blue:#0f766e; --focus:#0f766e; --muted:#bdbab4;
    --nav-bg:rgba(255,255,255,0.92);
  }
  @media (prefers-color-scheme: dark) {
    :root {
      color-scheme: dark;
      --bg:#161616; --surface:#202020; --surface-2:#2a2a2a; --border:#333333;
      --ink:#efefef; --ink2:#b4b2ad; --ink3:#9a9892;
      --accent:#1aa596; --accent-text:#4fd1c1; --blue:#1aa596; --focus:#4fd1c1; --muted:#6b6964;
      --nav-bg:rgba(22,22,22,0.92);
    }
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; scroll-padding-top: 72px; }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
  body { margin:0; font-family: Inter, "Segoe UI", Helvetica, Arial, sans-serif; font-size:17px; color:var(--ink);
         background:var(--bg); line-height:1.6; -webkit-font-smoothing: antialiased; }
  a { color: inherit; }
  :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; border-radius: 6px; }
  .skip { position:absolute; left:-9999px; top:8px; background:var(--ink); color:var(--bg); padding:8px 14px; border-radius:8px; z-index:20; }
  .skip:focus { left:12px; }

  /* sticky section menu */
  nav.top { position: sticky; top: 0; z-index: 10; background: var(--nav-bg); backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px); border-bottom: 1px solid var(--border); }
  nav.top .inner { max-width: 1120px; margin: 0 auto; padding: 0 20px; display:flex; align-items:center; gap: 18px; }
  nav.top .brand { font-weight: 700; white-space: nowrap; text-decoration: none; padding: 14px 0; font-size: .95rem; }
  nav.top .brand span { color: var(--accent-text); }
  nav.top ul { list-style: none; margin: 0; padding: 0; display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; flex: 1; }
  nav.top ul::-webkit-scrollbar { display: none; }
  nav.top a.link { display:block; padding: 8px 12px; border-radius: 999px; text-decoration: none; color: var(--ink2);
                   font-size: .9rem; white-space: nowrap; min-height: 40px; line-height: 24px; }
  nav.top a.link:hover { background: var(--surface); color: var(--ink); }
  nav.top a.link.active { background: var(--ink); color: var(--bg); }

  main { max-width: 1120px; margin: 0 auto; padding: 40px 20px 80px; }
  header.hero { padding: 8px 0 8px; }
  .tag { display:inline-block; font-size:.78rem; letter-spacing:.08em; text-transform:uppercase; color:var(--accent-text); font-weight:700; margin-bottom:10px; }
  h1 { font-size: clamp(2rem, 5vw, 3rem); line-height:1.1; margin: 0 0 14px; letter-spacing: -0.02em; }
  .lede { font-size: 1.2rem; color: var(--ink2); max-width: 760px; margin: 0 0 14px; }
  .meta { font-size: .9rem; color: var(--ink3); margin: 0 0 22px; }
  .tiles { display:grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap:12px; margin: 8px 0 0; }
  .tile { background:var(--surface); border-radius:14px; padding:16px 18px; }
  .tile b { display:block; font-size:1.9rem; line-height:1.15; letter-spacing:-0.01em; }
  .tile span { color:var(--ink2); font-size:.92rem; }

  section.block { padding-top: 64px; }
  section.block > h2 { font-size: 1.6rem; line-height:1.2; margin: 0 0 6px; letter-spacing: -0.01em; }
  .step { font-size:.8rem; font-weight:700; color:var(--ink3); letter-spacing:.06em; text-transform:uppercase; margin-bottom:6px; }
  .sub { color: var(--ink2); margin: 0 0 14px; max-width: 760px; }
  .look { display:flex; gap:12px; align-items:flex-start; background: var(--surface); border-left: 4px solid var(--accent);
          border-radius: 10px; padding: 12px 16px; margin: 0 0 18px; max-width: 860px; }
  .look b { white-space: nowrap; }
  .look p { margin:0; }
  .chart-wrap { background: var(--bg); border: 1px solid var(--border); border-radius: 16px; padding: 10px 8px 4px; overflow: hidden; }
  .grid2 > section { min-width: 0; }
  .chart { width:100%; }
  .grid2 { display:grid; grid-template-columns: 1fr 1fr; gap: 28px; }
  .grid2 > section.block { padding-top: 64px; }

  .filters { display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)) auto; gap:12px; align-items:end; margin: 0 0 10px; }
  .filters label { font-size:.85rem; color:var(--ink2); display:flex; flex-direction:column; gap:6px; font-weight:600; }
  select, input[type=search] { font: inherit; font-size:1rem; padding:10px 12px; border:1px solid var(--border); border-radius:10px;
          background:var(--bg); color:var(--ink); min-height:44px; width:100%; }
  select:hover, input[type=search]:hover { border-color: var(--ink3); }
  button { font: inherit; font-size:.95rem; font-weight:600; padding:10px 16px; border:1px solid var(--border); border-radius:10px;
           background:var(--surface); color:var(--ink); cursor:pointer; min-height:44px; }
  button:hover { background: var(--surface-2); }
  .note { font-size:.88rem; color:var(--ink3); min-height:1.4em; margin: 0 0 8px; }
  .legend-row { display:flex; flex-wrap:wrap; gap: 18px; font-size:.88rem; color:var(--ink2); margin: 8px 6px 6px; }
  .legend-row i { display:inline-block; width:12px; height:12px; border-radius:50%; margin-right:6px; vertical-align:-1px; }
  .legend-row i.line { width:22px; height:4px; border-radius:2px; vertical-align:3px; }

  .search-row { display:flex; gap:12px; flex-wrap:wrap; max-width: 620px; }
  .search-row input { flex: 1; min-width: 220px; }
  .chips { display:flex; flex-wrap:wrap; gap:8px; margin: 10px 0 0; }
  .chips button { font-weight:500; font-size:.88rem; padding:6px 12px; min-height:36px; border-radius:999px; }
  .card { background:var(--surface); border-radius:14px; padding:18px 20px; margin-top:14px; display:none; max-width: 620px; }
  .card h3 { margin:0 0 8px; font-size:1.2rem; }
  .card dl { display:grid; grid-template-columns: max-content 1fr; gap:6px 16px; margin:0; font-size:.97rem; }
  .card dt { color:var(--ink2); }
  .card dd { margin:0; }

  .cards { display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:12px; margin: 0 0 16px; }
  .acard { background:var(--surface); border-radius:14px; padding:16px 18px; border-top:5px solid; }
  .acard h4 { margin:0 0 6px; font-size:1.05rem; }
  .acard p { margin:3px 0; font-size:.92rem; color:var(--ink2); }

  table.cmp { width:100%; border-collapse:collapse; margin: 0 0 16px; font-size:.97rem; background:var(--surface); border-radius:14px; overflow:hidden; }
  table.cmp th, table.cmp td { padding:10px 14px; text-align:left; border-bottom:1px solid var(--border); }
  table.cmp tbody tr:last-child th, table.cmp tbody tr:last-child td { border-bottom:0; }
  table.cmp thead th { font-weight:600; font-size:.9rem; }
  table.cmp tbody th { font-weight:400; color:var(--ink2); }
  table.cmp td { font-weight:600; font-variant-numeric: tabular-nums; }
  table.cmp i { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; }
  .totop { position: fixed; right: 18px; bottom: 18px; z-index: 9; border-radius: 999px; padding: 10px 16px;
           box-shadow: 0 4px 14px rgba(0,0,0,.12); opacity: 0; pointer-events: none; transition: opacity .2s; }
  .totop.show { opacity: 1; pointer-events: auto; }
  footer { margin-top: 72px; padding-top: 18px; border-top: 1px solid var(--border); color: var(--ink3); font-size:.88rem; }

  @media (max-width: 860px) {
    .grid2 { grid-template-columns: 1fr; gap: 0; }
    .filters { grid-template-columns: 1fr 1fr; }
    .filters button { grid-column: span 2; }
    nav.top .brand { display: none; }
    body { font-size: 16px; }
  }
</style>
</head>
<body>
<a class="skip" href="#routes">Skip to the map</a>
<nav class="top" aria-label="Sections">
  <div class="inner">
    <a class="brand" href="#top">⚽ African Football <span>Talent Map</span></a>
    <ul>
      <li><a class="link" href="#routes">Map</a></li>
      <li><a class="link" href="#find">Find a player</a></li>
      <li><a class="link" href="#start">Where careers start</a></li>
      <li><a class="link" href="#growth">Growth</a></li>
      <li><a class="link" href="#stepping">Stepping stones</a></li>
      <li><a class="link" href="#value">Value</a></li>
      <li><a class="link" href="#academies">Academies</a></li>
      <li><a class="link" href="#diaspora">Diaspora</a></li>
      <li><a class="link" href="#nations">National teams</a></li>
      <li><a class="link" href="#careers">Career types</a></li>
      <li><a class="link" href="#big5">Who makes it</a></li>
    </ul>
  </div>
</nav>

<main id="top">
  <header class="hero">
    <div class="tag">Where Data Meets Human Stories</div>
    <h1>African Football Talent Map</h1>
    <p class="lede">Every season, hundreds of players born in Africa sign for European clubs. Behind each move is a story: an academy in Dakar or Accra, a first contract in Belgium or Portugal, a family watching from home. Explore where they go, how they get there, and how their value grows.</p>
    <p class="meta"><b>Years covered:</b> transfers up to July 2026, 93% of them from 2012 onward · <b>Source:</b> Transfermarkt open data (CC0)</p>
    <div class="tiles" id="tiles" aria-live="polite"></div>
  </header>

  <section class="block" id="routes" aria-labelledby="h-routes">
    <div class="step">1 · The big picture</div>
    <h2 id="h-routes">Routes from Africa to Europe</h2>
    <p class="sub">Each line runs from a birth country to the league where that player first played in Europe. Thicker lines mean more players.</p>
    <div class="look"><b>Look for</b><p>How many routes head to France, Portugal and Belgium. Pick a country to follow its players, or a league to see who arrives there.</p></div>
    <div class="filters">
      <label for="f-country">Birth country <select id="f-country"></select></label>
      <label for="f-league">First European league <select id="f-league"></select></label>
      <label for="f-from">First move from <select id="f-from"></select></label>
      <label for="f-to">to <select id="f-to"></select></label>
      <button id="f-reset" type="button">Reset filters</button>
    </div>
    <p class="note" id="map-note" aria-live="polite"></p>
    <div class="chart-wrap">
      <div class="legend-row" aria-hidden="true">
        <span><i style="background:var(--accent)"></i>Birth country</span>
        <span><i style="background:var(--ink)"></i>European league (size = first arrivals)</span>
        <span><i class="line" style="background:var(--accent);opacity:.6"></i>Route (thicker = more players)</span>
      </div>
      <div id="map" class="chart" role="img" aria-label="Map of routes from African birth countries to first European leagues"></div>
    </div>
  </section>

  <section class="block" id="find" aria-labelledby="h-find">
    <div class="step">2 · The people</div>
    <h2 id="h-find">Find a player</h2>
    <p class="sub">Search any of the African-born players in the data to see where their European story started. The map above jumps to their country.</p>
    <div class="search-row">
      <input type="search" id="search" list="names" placeholder="Type a name, e.g. Sadio Mané" aria-label="Player name">
    </div>
    <datalist id="names"></datalist>
    <div class="chips" id="chips" aria-label="Try a player"></div>
    <div class="card" id="card" aria-live="polite"></div>
  </section>

  <section class="block" id="start" aria-labelledby="h-start">
    <div class="step">3 · First stops</div>
    <h2 id="h-start">Where careers start</h2>
    <p class="sub">Top 10 birth countries (left) and the first European league (right).</p>
    <div class="look"><b>Look for</b><p>Teal bands lead straight into the Big 5 (Premier League, LaLiga, Serie A, Bundesliga, Ligue 1). Most players start somewhere else first.</p></div>
    <div class="chart-wrap"><div id="sankey" class="chart"></div></div>
  </section>

  <div class="grid2">
    <section class="block" id="growth" aria-labelledby="h-growth">
      <div class="step">4 · Trend</div>
      <h2 id="h-growth">The flow is growing</h2>
      <p class="sub">Share of each year's newcomers to Europe's 14 core leagues who were born in Africa.</p>
      <div class="look"><b>Look for</b><p>The jump around 2015: from about 1 in 23 newcomers to about 1 in 14.</p></div>
      <div class="chart-wrap"><div id="share" class="chart"></div></div>
    </section>
    <section class="block" id="stepping" aria-labelledby="h-stepping">
      <div class="step">5 · Pathways</div>
      <h2 id="h-stepping">Stepping stones to the Big 5</h2>
      <p class="sub">Players whose first European league was outside the Big 5: how many later reached it.</p>
      <div class="look"><b>Look for</b><p>Switzerland and Belgium send over 40% on to the Big 5. Serbia and Ukraine send almost none.</p></div>
      <div class="chart-wrap"><div id="gate" class="chart"></div></div>
    </section>
  </div>

  <section class="block" id="value" aria-labelledby="h-value">
    <div class="step">6 · Value</div>
    <h2 id="h-value">How value grows over a career</h2>
    <p class="sub">Median Transfermarkt value at the time of each move into a European club, by age.</p>
    <div class="look"><b>Look for</b><p>The teal line sits above the grey at every age. That most likely reflects the higher bar African-born players clear to get a European move, not a premium they are paid.</p></div>
    <div class="chart-wrap"><div id="value-chart" class="chart"></div></div>
  </section>

  <div class="grid2">
    <section class="block" id="academies" aria-labelledby="h-academies">
      <div class="step">7 · Origins</div>
      <h2 id="h-academies">Academies that open the door</h2>
      <p class="sub">African clubs that sent players straight into a European league.</p>
      <div class="look"><b>Look for</b><p>Génération Foot (Senegal), Right to Dream (Ghana) and ASEC Mimosas (Côte d'Ivoire) lead.</p></div>
      <div class="chart-wrap"><div id="academies-chart" class="chart"></div></div>
    </section>
    <section class="block" id="diaspora" aria-labelledby="h-diaspora">
      <div class="step">8 · Identity</div>
      <h2 id="h-diaspora">Two homes</h2>
      <p class="sub">Players with an African first citizenship who were born outside Africa.</p>
      <div class="look"><b>Look for</b><p>North Africa: about 7 in 10 Moroccan players in the data were born abroad, mostly in France.</p></div>
      <div class="chart-wrap"><div id="diaspora-chart" class="chart"></div></div>
    </section>
  </div>

  <section class="block" id="nations" aria-labelledby="h-nations">
    <div class="step">9 · National teams</div>
    <h2 id="h-nations">Two routes to one shirt</h2>
    <p class="sub">Players with senior caps for an African country: born there, or born elsewhere (mostly in Europe). Teams with 25 or more capped players in the data.</p>
    <div class="look"><b>Look for</b><p>North Africa and DR Congo draw most of their players from the diaspora; Nigeria, Senegal and Ghana mostly from home. Among players at clubs in the leagues the data follows, those born elsewhere are more often at Big 5 clubs, but once picked, both groups play about as often.</p></div>
    __NATCMP__
    <div class="chart-wrap"><div id="nations-chart" class="chart"></div></div>
    <p class="note">Born elsewhere has held at about 40% for players born from 1986 to after 1999, so this is not a new trend. Players at African clubs appear only when the data picked them up from international matches, so home-based players are undercounted.</p>
  </section>

  <section class="block" id="careers" aria-labelledby="h-careers">
    <div class="step">10 · Machine learning</div>
    <h2 id="h-careers">Four career types</h2>
    <p class="sub">KMeans clustering on six career features finds four common paths. Each panel is one type and each dot is a player (hover for the name).</p>
    <div class="look"><b>Look for</b><p>Players who first moved by about 21 end up on every path. Most who moved after 22 are late arrivals with short, lower-value careers.</p></div>
    <div class="cards" id="arch-cards"></div>
    <div class="chart-wrap"><div id="archetypes" class="chart"></div></div>
  </section>

  <section class="block" id="big5" aria-labelledby="h-big5">
    <div class="step">11 · Machine learning</div>
    <h2 id="h-big5">Who makes the Big 5?</h2>
    <p class="sub">A logistic regression on players who started outside the Big 5 between 2008 and 2021, using only what was known at their first move. Each dot shows how a factor changes the odds of later reaching the Big 5, with a 90% range.</p>
    <div class="look"><b>Look for</b><p>Younger, taller and higher-valued players at their first move stepped up more often. Starting in Eastern Europe cut the odds to about a quarter of Portugal's. Coming straight from an African club made no clear difference.</p></div>
    __LR__
    <div class="chart-wrap"><div id="big5-chart" class="chart"></div></div>
    <p class="note">Teal = clearly above or below 1x; grey = no clear difference. Form, injuries, coaching and luck are not in the data, which is why the model is only a little better than chance.</p>
  </section>

  <footer>
    <p id="source"></p>
    <p>Values are Transfermarkt estimates, not fees. Coverage of older careers is thinner, so trends use shares rather than counts. Method, code and limits are in the project README on GitHub.</p>
  </footer>
</main>
<button class="totop" id="totop" type="button" aria-label="Back to top">↑ Top</button>

<script id="payload" type="application/json">__PAYLOAD__</script>
<script>
const P = JSON.parse(document.getElementById('payload').textContent);
const rows = P.players.map(r => Object.fromEntries(P.columns.map((c, i) => [c, r[i]])));
const M = P.meta;
const mq = window.matchMedia('(prefers-color-scheme: dark)');
const narrow = () => window.innerWidth < 700;

// Light and dark themes: same hues, stepped for each surface
const THEMES = {
  light: {bg: '#ffffff', ink: '#191919', ink2: '#55534f', grid: '#ececea', axis: '#c9c7c2', landAf: '#e3e1dc', landOther: '#f0efeb',
          landLine: '#ffffff', accent: '#0f766e', muted: '#bdbab4', other: '#8a8781', aqua: '#0f766e'},
  dark:  {bg: '#161616', ink: '#efefef', ink2: '#b4b2ad', grid: '#2c2c2c', axis: '#4a4a4a', landAf: '#3a3936', landOther: '#2a2a28',
          landLine: '#161616', accent: '#1aa596', muted: '#6b6964', other: '#9a9892', aqua: '#1aa596'}
};
let T = mq.matches ? THEMES.dark : THEMES.light;
// colours baked into the Python figures, swapped per theme
const SWAP = () => ({'#0f766e': T.accent, '#8a8781': T.other, '#c4c4c4': T.muted, '#191919': T.ink, '#666666': T.other, '#257de0': T.other,
                     '#e6e6e6': T.grid, 'white': T.bg, '#ffffff': T.bg, '#00b894': T.aqua});
function recolour(obj) {
  const sw = SWAP();
  const walk = o => {
    if (Array.isArray(o)) return o.map(walk);
    if (o && typeof o === 'object') { const n = {}; for (const k in o) n[k] = walk(o[k]); return n; }
    if (typeof o === 'string') {
      if (sw[o]) return sw[o];
      if (o.startsWith('rgba(15,118,110')) return o.replace('15,118,110', mq.matches ? '26,165,150' : '15,118,110');
      if (o.startsWith('rgba(160,160,160')) return mq.matches ? 'rgba(120,118,114,0.45)' : o;
    }
    return o;
  };
  return walk(obj);
}
const CFG = {displaylogo: false, responsive: true, modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d'],
             toImageButtonOptions: {format: 'png', scale: 2}};
const fmtEur = v => v >= 1e6 ? '€' + (v / 1e6).toFixed(v >= 1e7 ? 0 : 1) + 'm' : '€' + Math.round(v / 1e3) + 'k';
const baseLayout = () => ({paper_bgcolor: T.bg, plot_bgcolor: T.bg,
  font: {family: 'Inter, "Segoe UI", Helvetica, Arial, sans-serif', size: 14, color: T.ink},
  hoverlabel: {bgcolor: T.bg, bordercolor: T.axis, font: {color: T.ink, size: 14}}});
document.getElementById('source').textContent = P.source;

// ---------- filters ----------
const countries = [...new Set(rows.map(r => r.birth))].sort();
const leagues = [...new Set(rows.map(r => r.league))].sort((a, b) => M.league_name[a].localeCompare(M.league_name[b]));
const years = rows.map(r => r.year).filter(y => y);
const yMin = Math.min(...years), yMax = Math.max(...years);
const fill = (el, opts) => { el.innerHTML = opts.map(([v, t]) => `<option value="${v}">${t}</option>`).join(''); };
const fC = document.getElementById('f-country'), fL = document.getElementById('f-league'),
      fF = document.getElementById('f-from'), fT = document.getElementById('f-to');
const nByC = {}; rows.forEach(r => nByC[r.birth] = (nByC[r.birth] || 0) + 1);
fill(fC, [['', 'All countries']].concat(countries.map(c => [c, `${c} (${nByC[c]})`])));
fill(fL, [['', 'All leagues']].concat(leagues.map(l => [l, M.league_name[l]])));
const yrs = []; for (let y = yMin; y <= yMax; y++) yrs.push([y, y]);
fill(fF, [['', 'Any year']].concat(yrs)); fill(fT, [['', 'Any year']].concat(yrs));

function filtered() {
  const c = fC.value, l = fL.value, a = fF.value ? +fF.value : null, b = fT.value ? +fT.value : null;
  return rows.filter(r => (!c || r.birth === c) && (!l || r.league === l) &&
    (a === null || (r.year && r.year >= a)) && (b === null || (r.year && r.year <= b)));
}
function tiles(sel) {
  const n = sel.length, nc = new Set(sel.map(r => r.birth)).size, nl = new Set(sel.map(r => r.league)).size;
  const b5 = n ? sel.filter(r => r.big5).length / n : 0;
  const ages = sel.map(r => r.age).filter(x => x !== null).sort((x, y) => x - y);
  const medAge = ages.length ? ages[Math.floor(ages.length / 2)].toFixed(1) : '–';
  document.getElementById('tiles').innerHTML = [
    [n.toLocaleString(), 'African-born players'], [nc, 'birth countries'], [nl, 'European leagues'],
    [(b5 * 100).toFixed(0) + '%', 'reached the Big 5'], [medAge, 'median age at first move']]
    .map(([v, t]) => `<div class="tile"><b>${v}</b><span>${t}</span></div>`).join('');
}

// ---------- map (plain x/y plot with Natural Earth outlines, so it needs no map tiles) ----------
function landTrace(rings, color) {
  const x = [], y = [];
  rings.forEach(r => { r.forEach(p => { x.push(p[0]); y.push(p[1]); }); x.push(null); y.push(null); });
  return {type: 'scatter', mode: 'lines', x, y, fill: 'toself', fillcolor: color,
          line: {color: T.landLine, width: 0.6}, hoverinfo: 'skip', showlegend: false};
}
function arcPts(o, d, k = 0.22, n = 24) {
  let cx = (o[0] + d[0]) / 2 - (d[1] - o[1]) * k, cy = (o[1] + d[1]) / 2 + (d[0] - o[0]) * k;
  if (d[1] - o[1] < 0) { cx = (o[0] + d[0]) / 2 + (d[1] - o[1]) * k; cy = (o[1] + d[1]) / 2 - (d[0] - o[0]) * k; }
  const x = [], y = [];
  for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t;
    x.push(u * u * o[0] + 2 * u * t * cx + t * t * d[0]); y.push(u * u * o[1] + 2 * u * t * cy + t * t * d[1]); }
  return [x, y];
}
function drawMap() {
  const sel = filtered();
  tiles(sel);
  const narrowed = fF.value || fT.value;
  const routes = {};
  sel.forEach(r => { const k = r.birth + '|' + r.league; routes[k] = (routes[k] || 0) + 1; });
  const entries = Object.entries(routes).sort((a, b) => a[1] - b[1]);
  const minN = (fC.value || fL.value) ? 1 : (narrowed ? 3 : 8);
  const shown = entries.filter(([, n]) => n >= minN);
  const traces = [landTrace(M.land.other, T.landOther), landTrace(M.land.africa, T.landAf)];
  shown.forEach(([k, n]) => {
    const [c, l] = k.split('|'), [x, y] = arcPts(M.origin_xy[c], M.league_xy[l]);
    const label = `<b>${c} → ${M.league_name[l]}</b><br>${n} player${n > 1 ? 's' : ''}`;
    traces.push({type: 'scatter', mode: 'lines', x, y, line: {width: Math.min(0.8 + n / 6, 14), color: T.accent},
      opacity: 0.45, hoverinfo: 'text', hoverlabel: {namelength: 0}, text: Array(x.length).fill(label), showlegend: false});
  });
  const byL = {}, byC = {};
  sel.forEach(r => { byL[r.league] = (byL[r.league] || 0) + 1; byC[r.birth] = (byC[r.birth] || 0) + 1; });
  const L = Object.keys(byL), C = Object.keys(byC);
  traces.push({type: 'scatter', mode: 'markers', x: C.map(c => M.origin_xy[c][0]), y: C.map(c => M.origin_xy[c][1]),
    marker: {size: C.map(c => 8 + Math.sqrt(byC[c]) * 1.1), color: T.accent, line: {color: T.bg, width: 1.5}},
    hoverinfo: 'text', text: C.map(c => `<b>${c}</b><br>${byC[c]} players in Europe`), showlegend: false});
  traces.push({type: 'scatter', mode: 'markers', x: L.map(l => M.league_xy[l][0]), y: L.map(l => M.league_xy[l][1]),
    marker: {size: L.map(l => 8 + Math.sqrt(byL[l]) * 1.4), color: T.ink, line: {color: T.bg, width: 2}},
    hoverinfo: 'text', text: L.map(l => `<b>${M.league_name[l]}</b><br>${byL[l]} first arrivals`), showlegend: false});
  const ax = {visible: false, showgrid: false, zeroline: false};
  const layout = Object.assign(baseLayout(), {height: narrow() ? 520 : 680, margin: {l: 0, r: 0, t: 0, b: 0},
    showlegend: false, hovermode: 'closest', dragmode: false,
    xaxis: Object.assign({range: narrow() ? [-20, 42] : [-26, 50]}, ax),
    yaxis: Object.assign({range: [-36, 66], scaleanchor: 'x', scaleratio: 1.15}, ax)});
  Plotly.react('map', traces, layout, Object.assign({}, CFG, {scrollZoom: false, displayModeBar: true,
    modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d', 'zoom2d']}));
  const hidden = entries.length - shown.length;
  let note = `${sel.length.toLocaleString()} players shown · hover a line or dot for counts · use + and − in the chart's corner to zoom, or the arrows icon to drag the map`;
  if (hidden > 0) note += ` · ${hidden} smaller routes (under ${minN} players) hidden; pick a country or league to see them all`;
  if (narrowed) note += ' · year filters include only players whose first European move is on record';
  document.getElementById('map-note').textContent = note;
}
[fC, fL, fF, fT].forEach(el => el.addEventListener('change', drawMap));
document.getElementById('f-reset').addEventListener('click', () => { [fC, fL, fF, fT].forEach(e => e.value = ''); drawMap(); });

// ---------- player search ----------
document.getElementById('names').innerHTML = rows.map(r => `<option value="${r.name.replace(/"/g, '&quot;')}">`).join('');
const card = document.getElementById('card'), search = document.getElementById('search');
function showPlayer(q) {
  const hits = rows.filter(r => r.name.toLowerCase() === q.trim().toLowerCase());
  if (!hits.length) { card.style.display = 'none'; return; }
  card.style.display = 'block';
  card.innerHTML = hits.map(r => `<h3>${r.name}</h3><dl>
    <dt>Born in</dt><dd>${r.birth}${r.cit && r.cit !== r.birth ? ' · citizenship ' + r.cit : ''}</dd>
    <dt>Position</dt><dd>${r.pos || '–'}</dd>
    <dt>First European league</dt><dd>${M.league_name[r.league]}${r.year ? ' (' + r.year + ')' : ''}</dd>
    <dt>Age at first move</dt><dd>${r.age !== null ? r.age.toFixed(1) : 'not on record'}</dd>
    <dt>Reached the Big 5</dt><dd>${r.big5 ? 'Yes' : 'No'}</dd>
    <dt>Peak market value</dt><dd>${r.peak ? fmtEur(r.peak) : '–'}</dd>
    <dt>Career type</dt><dd>${r.archetype || 'not grouped (fewer than 3 moves on record)'}</dd></dl>`).join('<hr>');
  fC.value = hits[0].birth; fL.value = ''; fF.value = ''; fT.value = ''; drawMap();
}
search.addEventListener('input', e => showPlayer(e.target.value));
const SUGGEST = rows.slice().sort((a, b) => (b.peak || 0) - (a.peak || 0)).slice(0, 6).map(r => r.name);
document.getElementById('chips').innerHTML = SUGGEST.map(n => `<button type="button" data-name="${n.replace(/"/g, '&quot;')}">${n}</button>`).join('');
document.getElementById('chips').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; search.value = b.dataset.name; showPlayer(b.dataset.name);
});

// ---------- static-data charts ----------
const CHARTS = {sankey: 'sankey', share: 'share', gate: 'gate', value: 'value-chart', academies: 'academies-chart',
                diaspora: 'diaspora-chart', nations: 'nations-chart', archetypes: 'archetypes', big5: 'big5-chart'};
function drawCharts() {
  for (const [key, id] of Object.entries(CHARTS)) {
    const f = recolour(P.figs[key]);
    const layout = Object.assign({}, f.layout, baseLayout());
    for (const k in layout) if (/^[xy]axis/.test(k)) layout[k] = Object.assign({}, layout[k],
      {gridcolor: T.grid, linecolor: T.axis, tickfont: {color: T.ink2}, title: layout[k].title ? Object.assign({}, layout[k].title, {font: {color: T.ink2}}) : undefined});
    if (layout.annotations) layout.annotations = layout.annotations.map(a => Object.assign({}, a, {font: {size: 14, color: T.ink}}));
    if (layout.legend) layout.legend = Object.assign({}, layout.legend, {font: {color: T.ink}});
    if (key === 'sankey') layout.font = Object.assign({}, layout.font, {size: narrow() ? 11 : 13});
    layout.dragmode = false;
    for (const k in layout) if (/^[xy]axis/.test(k)) layout[k].fixedrange = true;
    Plotly.react(id, f.data, layout, Object.assign({}, CFG, {displayModeBar: false, scrollZoom: false}));
  }
}
const ACOLOUR = c => (recolour({c}).c);
document.getElementById('arch-cards').innerHTML = P.archetypes.map(a => `<div class="acard" style="border-top-color:${ACOLOUR(a.color)}">
  <h4>${a.name}</h4><p>${a.players} players · first move at ${a.age}</p>
  <p>${a.leagues} leagues · ${a.years} years in Europe</p><p>Typical peak €${a.peak}m · ${Math.round(a.big5 * 100)}% of moves to the Big 5</p>
  <p>e.g. ${a.examples}</p></div>`).join('');

function drawAll() { T = mq.matches ? THEMES.dark : THEMES.light; drawMap(); drawCharts(); }
drawAll();
(mq.addEventListener ? mq.addEventListener('change', drawAll) : mq.addListener(drawAll));
let lastNarrow = narrow();
let resizeTimer;
window.addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => {
  if (narrow() === lastNarrow) return;
  lastNarrow = narrow();
  ['map'].concat(Object.values(CHARTS)).forEach(id => Plotly.purge(id));
  drawAll(); }, 250); });

// ---------- navigation: highlight the section on screen, back-to-top button ----------
const links = [...document.querySelectorAll('nav.top a.link')];
const navList = document.querySelector('nav.top ul');
const byId = Object.fromEntries(links.map(a => [a.getAttribute('href').slice(1), a]));
const obs = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) {
    links.forEach(a => a.classList.remove('active'));
    const a = byId[e.target.id]; if (a) { a.classList.add('active'); const r = a.getBoundingClientRect(), u = navList.getBoundingClientRect(); if (r.left < u.left || r.right > u.right) navList.scrollBy({left: r.left - u.left - 16, behavior: 'auto'}); }
  }});
}, {rootMargin: '-45% 0px -50% 0px'});
Object.keys(byId).forEach(id => { const el = document.getElementById(id); if (el) obs.observe(el); });
const totop = document.getElementById('totop');
window.addEventListener('scroll', () => totop.classList.toggle('show', window.scrollY > 900), {passive: true});
totop.addEventListener('click', () => window.scrollTo({top: 0, behavior: 'smooth'}));
</script>
</body>
</html>
"""
