# African Football Talent Map ⚽

**Where Africa's footballers go in Europe, how they get there, and how their value grows.**

**🔗 Explore it interactively:** [ajnwosu.github.io/football-talent-map](https://ajnwosu.github.io/football-talent-map/) *(live once GitHub Pages is on; see [Publish the interactive page](#publish-the-interactive-page))*

![From Africa to Europe flow map](charts/01_africa_to_europe_flow_map.png)

Every season, hundreds of players born in Africa sign for European clubs. Behind each move is a story: an academy in Dakar or Accra, a first contract in Belgium or Portugal, a family watching from home. This project uses open Transfermarkt data on **50,149 players** and **175,165 transfers** to map those journeys: **2,667 African-born players** from **49 countries** across **23 European leagues**.

**Years covered:** transfers up to **July 2026**. A few go back to 1993, but 93% are from **2012 onward**, so the findings mainly describe 2012 to 2026.

## Why it matters

Football is one of Africa's biggest talent exports, and most of the value it creates is booked in Europe. Knowing which routes work, which academies open doors and when players peak helps players, families, academies and federations make better decisions, and it puts real numbers behind stories that are usually told as anecdotes.

## Key findings

| | Finding |
|---|---|
| 🌍 | **Five countries supply over half the talent.** Nigeria (371), Senegal (330), Ghana (294), Côte d'Ivoire (287) and Cameroon (215) account for 56% of African-born players in European leagues. |
| 📈 | **The flow is growing.** The share of new arrivals in Europe's 14 core leagues who were born in Africa rose from **4.3%** (2008 to 2014) to **7.4%** (2015 to 2025), about **1 in 14**. |
| 🪜 | **Pick the first stop carefully.** Ligue 1, Portugal and Belgium are the most common first leagues. For players who start outside the Big 5, **Switzerland (44%)**, **Belgium (42%)** and **Austria (37%)** send the most on to the Big 5. Serbia (0 of 36) and Ukraine (4%) send almost none. |
| 💶 | **African-born players move at higher values at every age**, peaking at a median **€3.0m at 29** against **€1.25m at 28** for everyone else. That reflects the higher bar they clear to get a European move, not a premium they are paid. |
| 💎 | **Côte d'Ivoire leads on value.** Its African-born players add up to €1.66bn in combined peak market value, ahead of Nigeria (€1.36bn) and Senegal (€1.25bn). |
| 🏫 | **Academies open the door.** Génération Foot (Senegal) and Right to Dream (Ghana) each sent 13 players straight into a European league, ASEC Mimosas (Côte d'Ivoire) 11. |
| 🛂 | **Two homes.** 40% of players with an African first citizenship were born outside Africa, mostly in France (714). For Morocco it is 70%, Algeria 64% and Tunisia 63%. |
| 🎯 | **Who makes the Big 5? (logistic regression)** For 316 players who started outside the Big 5 between 2008 and 2021, each extra year of age at the first move cut the odds of later reaching it by about a fifth, starting in Eastern Europe cut them to about a quarter of Portugal's, and coming straight from an African club made no clear difference. The model ranks unseen players only a little better than chance (cross-validated AUC 0.64): 61% of its top quarter made it, against 25% of its bottom quarter. With a 5:1 cost rule it does no better than keeping everyone on the shortlist. |
| 👕 | **Two routes to one shirt.** Of 1,589 players with senior caps for an African country, **39%** were born elsewhere, mostly in France (315). Comoros (91%), Cape Verde (67%), DR Congo (64%), Tunisia (61%) and Morocco (60%) lean on the diaspora; Nigeria (18%), Senegal (24%) and Ghana (27%) mostly pick home-born players. Among players at clubs in the data, those born elsewhere are more often at a Big 5 club (**42% vs 29%**), yet both groups win about the same number of caps. The share has held near 40% for players born from 1986 to after 1999. |
| 🤖 | **Four career archetypes** (KMeans): *Big 5 regulars*, *Long climbers* (many clubs and leagues over about 10 years, the path of Sadio Mané, Mohamed Salah and Victor Osimhen), *Late arrivals* (first move around 24) and *Smaller-league pros*. |

<p float="left">
  <img src="charts/02_flow_sankey.png" width="49%" />
  <img src="charts/04_stepping_stone_leagues.png" width="49%" />
</p>
<p float="left">
  <img src="charts/05_value_by_age.png" width="49%" />
  <img src="charts/03_africa_share_of_new_arrivals.png" width="49%" />
</p>
<p float="left">
  <img src="charts/07_academies.png" width="49%" />
  <img src="charts/08_diaspora.png" width="49%" />
</p>
<p float="left">
  <img src="charts/06_peak_value_by_country.png" width="49%" />
  <img src="charts/10_national_teams.png" width="49%" />
</p>
<p float="left">
  <img src="charts/11_who_makes_big5.png" width="70%" />
</p>

![Career archetypes](charts/09_career_archetypes.png)

## Interactive page

[`docs/index.html`](docs/index.html) is the interactive version of the project, built with Plotly:

- **Flow map with filters:** pick a birth country, a first European league or a range of years, and the routes, the counts and the headline numbers update. Drag to pan, scroll to zoom, hover any route or league for counts.
- **Player search:** type a name to see where that player's European story started, their peak value and career type. The map jumps to their country.
- **Easy to read and move around:** a menu at the top jumps to each section, every chart has a short "look for" note, colours are colourblind-safe, the layout works on phones, and the page switches to dark mode when your device does.
- **Every chart is hoverable:** the Sankey, the growth trend, stepping-stone leagues, value by age, academies, the diaspora chart, and one panel per career type with every clustered player.

The page is one HTML file that loads Plotly from its CDN, so it works on GitHub Pages or opened straight from your computer while online. The notebook's last section rebuilds it with `scripts/build_site.py`.

## Method

| Step | What | Why |
|---|---|---|
| Define | **African-born:** country of birth in one of Africa's 54 countries (old names such as *Zaire* mapped to today's country). **Diaspora:** African first citizenship, born elsewhere | Two honest lenses on "African talent" |
| Clean | Drop 520 transfers dated after the 6 July 2026 snapshot (planned loan returns) | Keep only moves that happened |
| Route | First recorded move into one of 23 European top-flight leagues; if none, the current or last club's league | Gives every player a starting point in Europe |
| Trend | Share of each year's newcomers to the 14 core leagues who were born in Africa | The dataset added leagues over time, so raw counts would mislead |
| Stepping stones | For players whose first European league is outside the Big 5, the share who later play in the Big 5 (leagues with 25+ players) | Which first stops lead somewhere |
| Value | Median Transfermarkt value at each move into a European club, by age | How value builds and peaks |
| Academies | Clubs outside the followed leagues that sent players straight to Europe, filtered by hand to clubs based in Africa | The data has no country field for these clubs |
| Archetypes | `StandardScaler` + `KMeans` on six career features (age at first move, transfers, leagues, years in Europe, log peak value, Big 5 share), k chosen with the silhouette score | Finds career types without labels |

### KMeans results

963 African-born players with a first European move on record and 3+ transfers. Silhouette scores are low (0.24 at k = 3, 0.21 at k = 4), so careers form a continuum and the archetypes are a summary, not hard boxes. k = 4 was kept because it separates the late arrivals clearly.

| Archetype | Players | Age at first move | Leagues | Years in Europe | Typical peak value | Big 5 share of moves |
|---|---|---|---|---|---|---|
| Big 5 regulars | 252 | 19.7 | 2.0 | 5.2 | €7.1m | 80% |
| Long climbers | 225 | 19.6 | 3.6 | 10.2 | €5.5m | 46% |
| Smaller-league pros | 283 | 19.7 | 1.7 | 4.7 | €1.3m | 6% |
| Late arrivals | 203 | 23.9 | 1.4 | 2.7 | €0.8m | 11% |

All numbers are in [`outputs/metrics.json`](outputs/metrics.json).

## Data

| File | Rows | Source | Licence |
|---|---|---|---|
| `data/raw/players.csv` | 50,149 players | [transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) via [Kaggle](https://www.kaggle.com/datasets/davidcariboo/player-scores) | CC0 1.0 |
| `data/raw/transfers.csv` | 175,165 moves (1993 to July 2026, 93% from 2012 on) | same | CC0 1.0 |
| `data/raw/clubs.csv`, `competitions.csv` | 796 clubs, 65 competitions | same | CC0 1.0 |
| `data/naturalearth_lowres_africa_europe_asia.geojson` | country outlines | [Natural Earth](https://www.naturalearthdata.com/) | public domain |

The raw CSVs are not committed (about 38 MB). Details are in [`data/SOURCES.md`](data/SOURCES.md).

## Limits

- **Coverage grows over time.** The dataset follows players who appeared in its leagues, mostly since about 2012, and added leagues in 2025. Older careers and lower divisions are thinner, which is why trends use shares.
- **"First European league" is the first recorded top-flight move.** A player who started in a second division is counted from their first top-flight move. For players with no move on record (often academy graduates who never changed club), the current or last club's league is used.
- **Club leagues are current.** A club is placed in the league it plays in now, not at the time of the move.
- **Values are Transfermarkt estimates**, not fees, taken at the time of each transfer. The `player_valuations` history table was not used.
- **Who makes the Big 5 is a small sample.** The logistic regression uses 316 players and ranks them only a little better than chance, so read its odds ratios as patterns, not rules.
- **National teams are a stand-in.** "Plays for the team" means senior caps plus an African first citizenship, because the dataset's national-team field is mostly empty. Players at African clubs appear only when picked up from international matches, so home-based players are undercounted.
- **One citizenship.** Transfermarkt lists a first citizenship, which is not always the national team a player chose.
- **The academy list is hand-filtered** from the top origin clubs, so smaller African clubs may be missing.

## How to run

```bash
git clone https://github.com/ajnwosu/football-talent-map.git && cd football-talent-map
pip install -r requirements.txt
# download the Kaggle dataset and put players.csv, transfers.csv, clubs.csv, competitions.csv in data/raw/
jupyter notebook notebooks/african_football_talent_map.ipynb
```

Running the notebook top to bottom rebuilds every chart in `charts/`, every file in `outputs/` and the interactive page in `docs/` (about a minute).

## Publish the interactive page

GitHub Pages turns the `docs/` folder into a free public link that anyone can open without a login.

1. On GitHub, create a new **public** repository named `football-talent-map` (Pages is free for public repos).
2. Push this folder to it (or use *Add file → Upload files*). `data/raw/` is git-ignored, so the Kaggle CSVs stay on your computer.
3. In the repo, open **Settings → Pages**. Under *Build and deployment*, set **Source** to *Deploy from a branch*, **Branch** to `main` and the folder to **`/docs`**, then **Save**.
4. Wait a minute or two. Your page goes live at `https://ajnwosu.github.io/football-talent-map/`.
5. Paste the link into the repo's *About* box (the gear icon on the repo's front page).

**Sharing on LinkedIn:** LinkedIn won't run interactive charts inside a post, so attach `charts/01_africa_to_europe_flow_map.png` as the image and put the Pages link in the post text.

## Repo map

```
football-talent-map/
├── docs/index.html  # the interactive page (GitHub Pages serves this folder)
├── notebooks/african_football_talent_map.ipynb   # the full analysis, executed
├── scripts/build_site.py   # builds docs/index.html from the notebook's tables
├── charts/        # 9 PNG charts + interactive Sankey (HTML)
├── outputs/       # metrics.json, player table, routes, archetypes
├── data/          # SOURCES.md, map shapes; raw/ holds the Kaggle CSVs (git-ignored)
├── requirements.txt
└── LICENSE        # MIT for code; data keeps its own licence
```

---

*Where Data Meets Human Stories.* Built by AJ Nwosu with Python, pandas, scikit-learn, matplotlib and Plotly.
