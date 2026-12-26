"""Build the interactive project page (docs/index.html) for GitHub Pages.

Called from the notebook's last section with the tables it has already computed.
The page loads Plotly.js from its CDN; everything else (data and charts) is inside the one HTML file.
"""
import json
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

INK, INK2, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#c4c4c4"
ACCENT, BLUE = "#f47230", "#257de0"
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
               dia, prof, examples, flows, left, right, big5_names, metrics, source, geojson_path):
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
                  color=["rgba(244,114,48,0.45)" if d in big5_names else "rgba(160,160,160,0.35)" for d in flows.dst],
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

    # Archetypes: one small panel per career type, same axes, one dot per player
    from plotly.subplots import make_subplots
    arche_order = list(prof.index)
    arche_colors = dict(zip(arche_order, [ACCENT, BLUE, "#00b894", INK2]))
    pa = players.dropna(subset=["archetype", "age"])
    f = make_subplots(rows=1, cols=len(arche_order), shared_xaxes=True, shared_yaxes=True,
                      subplot_titles=[f"{a} ({int((pa.archetype == a).sum())})" for a in arche_order],
                      horizontal_spacing=0.025)
    for i, arch in enumerate(arche_order, start=1):
        d = pa[pa.archetype == arch]
        f.add_trace(go.Scatter(x=d.age.round(1).tolist(), y=(d.peak / 1e6).round(2).tolist(), mode="markers", name=arch,
                               marker=dict(size=7, color=arche_colors[arch], opacity=0.75, line=dict(color="white", width=1)),
                               customdata=np.c_[d.name, d.birth, d.league].tolist(),
                               hovertemplate="<b>%{customdata[0]}</b> (" + arch + ")<br>Born in %{customdata[1]}<br>"
                                             "First league: %{customdata[2]} at %{x}<br>Peak value €%{y}m<extra></extra>"),
                    row=1, col=i)
    _layout(f, height=430, margin=dict(l=10, r=10, t=40, b=50))
    f.update_annotations(font=dict(size=14, color=INK))
    f.update_xaxes(range=[15.3, 30.5], dtick=4)
    f.update_xaxes(title="Age at first European move", row=1, col=2)
    f.update_yaxes(type="log", tickvals=[0.1, 1, 10, 100], ticktext=["€0.1m", "€1m", "€10m", "€100m"], range=[-1.7, 2.3])
    f.update_yaxes(title="Peak market value", row=1, col=1)
    figs["archetypes"] = _fig_json(f)

    arche_cards = [dict(name=a, players=int(prof.loc[a, "players"]), age=round(float(prof.loc[a, "age_first_eu"]), 1),
                        leagues=round(float(prof.loc[a, "n_leagues"]), 1), years=round(float(prof.loc[a, "years_in_europe"]), 1),
                        peak=round(float(prof.loc[a, "peak_value_m"]), 1), big5=round(float(prof.loc[a, "big5_share"]), 2),
                        examples=examples.get(a, ""), color=arche_colors[a]) for a in arche_order]

    from plotly.offline import get_plotlyjs_version
    page = TEMPLATE.replace("__PLOTLYJS__", get_plotlyjs_version())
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
<script src="https://cdn.plot.ly/plotly-__PLOTLYJS__.min.js" charset="utf-8"></script>
<style>
  :root { color-scheme: light; --ink:#191919; --ink2:#666; --grid:#e6e6e6; --accent:#f47230; --surface:#f7f7f7; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: Inter, Helvetica, Arial, sans-serif; color:var(--ink); background:#fff; line-height:1.5; }
  main { max-width: 1100px; margin: 0 auto; padding: 32px 20px 64px; }
  h1 { font-size: 2.3rem; line-height:1.15; margin: 0 0 8px; }
  h2 { font-size: 1.45rem; margin: 56px 0 4px; }
  .lede { font-size: 1.15rem; color: var(--ink2); max-width: 780px; margin: 0 0 24px; }
  .sub { color: var(--ink2); margin: 0 0 14px; max-width: 820px; }
  .tag { display:inline-block; font-size:.8rem; letter-spacing:.06em; text-transform:uppercase; color:var(--accent); font-weight:700; margin-bottom:8px; }
  .tiles { display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap:12px; margin: 16px 0 8px; }
  .tile { background:var(--surface); border-radius:10px; padding:14px 16px; }
  .tile b { display:block; font-size:1.7rem; line-height:1.2; }
  .tile span { color:var(--ink2); font-size:.9rem; }
  .filters { display:flex; flex-wrap:wrap; gap:12px; align-items:flex-end; margin: 8px 0 10px; }
  .filters label { font-size:.85rem; color:var(--ink2); display:flex; flex-direction:column; gap:4px; }
  select, input[type=search] { font: inherit; font-size:.95rem; padding:7px 10px; border:1px solid #ccc; border-radius:8px; background:#fff; min-width:150px; }
  button { font: inherit; font-size:.9rem; padding:7px 14px; border:1px solid #ccc; border-radius:8px; background:#fff; cursor:pointer; }
  button:hover { border-color: var(--ink); }
  .note { font-size:.85rem; color:var(--ink2); min-height:1.2em; }
  .chart { width:100%; }
  .grid2 { display:grid; grid-template-columns: 1fr 1fr; gap: 28px; }
  @media (max-width: 820px) { .grid2 { grid-template-columns: 1fr; } h1 { font-size:1.8rem; } }
  .card { background:var(--surface); border-radius:10px; padding:16px 18px; margin-top:10px; display:none; }
  .card h3 { margin:0 0 6px; font-size:1.15rem; }
  .card dl { display:grid; grid-template-columns: max-content 1fr; gap:4px 14px; margin:0; font-size:.95rem; }
  .card dt { color:var(--ink2); }
  .cards { display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:12px; margin-top:12px; }
  .acard { background:var(--surface); border-radius:10px; padding:14px 16px; border-top:4px solid; }
  .acard h4 { margin:0 0 4px; font-size:1.05rem; }
  .acard p { margin:2px 0; font-size:.9rem; color:var(--ink2); }
  footer { margin-top: 64px; padding-top: 16px; border-top: 1px solid var(--grid); color: var(--ink2); font-size:.85rem; }
  a { color: inherit; }
</style>
</head>
<body>
<main>
  <div class="tag">Where Data Meets Human Stories</div>
  <h1>African Football Talent Map</h1>
  <p class="lede">Every season, hundreds of players born in Africa sign for European clubs. Behind each move is a story: an academy in Dakar or Accra, a first contract in Belgium or Portugal, a family watching from home. Explore where they go, how they get there, and how their value grows.</p>

  <p class="sub"><b>Years covered:</b> transfers up to July 2026. A few go back to 1993, but 93% are from 2012 onward.</p>
  <div class="tiles" id="tiles"></div>

  <h2>Routes from Africa to Europe</h2>
  <p class="sub">Each line runs from a birth country to the league where that player first played in Europe. Thicker lines mean more players. Hover a line or a league for counts, and use the filters to follow one country, one league or one period.</p>
  <div class="filters">
    <label>Birth country <select id="f-country"></select></label>
    <label>First European league <select id="f-league"></select></label>
    <label>First move from <select id="f-from"></select></label>
    <label>to <select id="f-to"></select></label>
    <button id="f-reset" type="button">Reset</button>
  </div>
  <div class="note" id="map-note"></div>
  <div id="map" class="chart" style="height:680px"></div>

  <h2>Find a player</h2>
  <p class="sub">Search any of the African-born players in the data to see where their European story started.</p>
  <input type="search" id="search" list="names" placeholder="Type a name, e.g. Sadio Mané" style="width:100%;max-width:420px">
  <datalist id="names"></datalist>
  <div class="card" id="card"></div>

  <h2>Where careers start</h2>
  <p class="sub">Top 10 birth countries (left) and first European league (right). Orange bands lead into the Big 5: Premier League, LaLiga, Serie A, Bundesliga and Ligue 1.</p>
  <div id="sankey" class="chart"></div>

  <div class="grid2">
    <div>
      <h2>The flow is growing</h2>
      <p class="sub">Share of each year's newcomers to Europe's 14 core leagues who were born in Africa.</p>
      <div id="share" class="chart"></div>
    </div>
    <div>
      <h2>Stepping stones to the Big 5</h2>
      <p class="sub">Players whose first European league was outside the Big 5: how many later reached it.</p>
      <div id="gate" class="chart"></div>
    </div>
  </div>

  <h2>How value grows over a career</h2>
  <p class="sub">Median Transfermarkt value at the time of each move into a European club. African-born players move at higher values at every age, which most likely reflects the higher bar they clear to get a European move, not a premium they are paid.</p>
  <div id="value" class="chart"></div>

  <div class="grid2">
    <div>
      <h2>Academies that open the door</h2>
      <p class="sub">African clubs that sent players straight into a European league.</p>
      <div id="academies" class="chart"></div>
    </div>
    <div>
      <h2>Two homes</h2>
      <p class="sub">Players with an African first citizenship who were born outside Africa, by country.</p>
      <div id="diaspora" class="chart"></div>
    </div>
  </div>

  <h2>Four career types (machine learning)</h2>
  <p class="sub">KMeans clustering on six career features finds four common paths. Each panel is one career type and each dot is a player (hover for the name). Players who first moved by about 21 can end up on any path; most who moved after 22 are late arrivals with short, lower-value careers.</p>
  <div class="cards" id="arch-cards"></div>
  <div id="archetypes" class="chart"></div>

  <footer>
    <p id="source"></p>
    <p>Method, code and limits: see the project README. Values are Transfermarkt estimates, not fees. Coverage of older careers is thinner, so trends use shares rather than counts.</p>
  </footer>
</main>

<script id="payload" type="application/json">__PAYLOAD__</script>
<script>
const P = JSON.parse(document.getElementById('payload').textContent);
const COL = Object.fromEntries(P.columns.map((c, i) => [c, i]));
const rows = P.players.map(r => Object.fromEntries(P.columns.map((c, i) => [c, r[i]])));
const M = P.meta, ACCENT = '#f47230', INK = '#191919', INK2 = '#666666';
const CFG = {displaylogo: false, responsive: true, modeBarButtonsToRemove: ['lasso2d', 'select2d']};
const fmtEur = v => v >= 1e6 ? '€' + (v / 1e6).toFixed(v >= 1e7 ? 0 : 1) + 'm' : '€' + Math.round(v / 1e3) + 'k';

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

// ---------- map ----------
// Drawn on a plain x/y plot (longitude, latitude) with Natural Earth outlines, so it needs no map tiles.
function landTrace(rings, color) {
  const x = [], y = [];
  rings.forEach(r => { r.forEach(p => { x.push(p[0]); y.push(p[1]); }); x.push(null); y.push(null); });
  return {type: 'scatter', mode: 'lines', x, y, fill: 'toself', fillcolor: color,
          line: {color: '#ffffff', width: 0.6}, hoverinfo: 'skip', showlegend: false};
}
const LAND = [landTrace(M.land.other, '#eeeeee'), landTrace(M.land.africa, '#e2e2e2')];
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
  const traces = LAND.slice();
  shown.forEach(([k, n]) => {
    const [c, l] = k.split('|'), [x, y] = arcPts(M.origin_xy[c], M.league_xy[l]);
    const label = `${c} → ${M.league_name[l]}: ${n} player${n > 1 ? 's' : ''}`;
    traces.push({type: 'scatter', mode: 'lines', x, y, line: {width: Math.min(0.6 + n / 6, 14), color: ACCENT},
      opacity: 0.4, hoverinfo: 'text', text: Array(x.length).fill(label), showlegend: false});
  });
  const byL = {}, byC = {};
  sel.forEach(r => { byL[r.league] = (byL[r.league] || 0) + 1; byC[r.birth] = (byC[r.birth] || 0) + 1; });
  const L = Object.keys(byL), C = Object.keys(byC);
  traces.push({type: 'scatter', mode: 'markers', x: C.map(c => M.origin_xy[c][0]), y: C.map(c => M.origin_xy[c][1]),
    marker: {size: C.map(c => 5 + Math.sqrt(byC[c]) * 1.1), color: ACCENT, line: {color: 'white', width: 1}},
    hoverinfo: 'text', text: C.map(c => `<b>${c}</b><br>${byC[c]} players in Europe`), showlegend: false});
  traces.push({type: 'scatter', mode: 'markers', x: L.map(l => M.league_xy[l][0]), y: L.map(l => M.league_xy[l][1]),
    marker: {size: L.map(l => 6 + Math.sqrt(byL[l]) * 1.4), color: INK, line: {color: 'white', width: 1.5}},
    hoverinfo: 'text', text: L.map(l => `<b>${M.league_name[l]}</b><br>${byL[l]} first arrivals`), showlegend: false});
  const ax = {visible: false, showgrid: false, zeroline: false, fixedrange: false};
  const layout = {height: 680, margin: {l: 0, r: 0, t: 0, b: 0}, paper_bgcolor: 'white', plot_bgcolor: 'white',
    showlegend: false, hovermode: 'closest', dragmode: 'pan',
    font: {family: 'Inter, Helvetica, Arial, sans-serif', size: 13, color: INK}, hoverlabel: {bgcolor: 'white'},
    xaxis: Object.assign({range: [-26, 50]}, ax),
    yaxis: Object.assign({range: [-36, 66], scaleanchor: 'x', scaleratio: 1.15}, ax)};
  Plotly.react('map', traces, layout, Object.assign({scrollZoom: true}, CFG));
  const hidden = entries.length - shown.length;
  let note = `${sel.length.toLocaleString()} players shown · drag to pan, scroll to zoom, double-click to reset`;
  if (hidden > 0) note += ` · ${hidden} smaller routes (under ${minN} players) not drawn; pick a country or league to see them all`;
  if (narrowed) note += ' · year filters include only players whose first European move is on record';
  document.getElementById('map-note').textContent = note;
}
[fC, fL, fF, fT].forEach(el => el.addEventListener('change', drawMap));
document.getElementById('f-reset').addEventListener('click', () => { [fC, fL, fF, fT].forEach(e => e.value = ''); drawMap(); });
drawMap();

// ---------- player search ----------
document.getElementById('names').innerHTML = rows.map(r => `<option value="${r.name.replace(/"/g, '&quot;')}">`).join('');
const card = document.getElementById('card');
document.getElementById('search').addEventListener('input', e => {
  const q = e.target.value.trim().toLowerCase();
  const hits = rows.filter(r => r.name.toLowerCase() === q);
  if (!hits.length) { card.style.display = 'none'; return; }
  card.style.display = 'block';
  card.innerHTML = hits.map(r => `<h3>${r.name}</h3><dl>
    <dt>Born in</dt><dd>${r.birth}${r.cit && r.cit !== r.birth ? ' · citizenship ' + r.cit : ''}</dd>
    <dt>Position</dt><dd>${r.pos || '–'}</dd>
    <dt>First European league</dt><dd>${M.league_name[r.league]}${r.year ? ' (' + r.year + ')' : ''}</dd>
    <dt>Age at first move</dt><dd>${r.age !== null ? r.age.toFixed(1) : 'not on record'}</dd>
    <dt>Reached the Big 5</dt><dd>${r.big5 ? 'Yes' : 'No'}</dd>
    <dt>Peak market value</dt><dd>${r.peak ? fmtEur(r.peak) : '–'}</dd>
    <dt>Career type</dt><dd>${r.archetype || 'not clustered (fewer than 3 moves on record)'}</dd></dl>`).join('<hr>');
  const r = hits[0];
  fC.value = r.birth; fL.value = ''; fF.value = ''; fT.value = ''; drawMap();
});

// ---------- static-data charts ----------
for (const id of ['sankey', 'share', 'gate', 'value', 'academies', 'diaspora', 'archetypes']) {
  const f = P.figs[id];
  Plotly.newPlot(id, f.data, f.layout, CFG);
}
document.getElementById('arch-cards').innerHTML = P.archetypes.map(a => `<div class="acard" style="border-top-color:${a.color}">
  <h4>${a.name}</h4><p>${a.players} players · first move at ${a.age}</p>
  <p>${a.leagues} leagues · ${a.years} years in Europe</p><p>Typical peak €${a.peak}m · ${Math.round(a.big5 * 100)}% of moves to the Big 5</p>
  <p>e.g. ${a.examples}</p></div>`).join('');
</script>
</body>
</html>
"""
