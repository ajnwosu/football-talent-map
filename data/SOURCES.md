# Data sources and licences

## 1. Transfermarkt player data (`data/raw/`, not committed)
- **What:** four tables from *Football Data from Transfermarkt*: `players.csv` (50,149 players), `transfers.csv` (175,165 moves), `clubs.csv` (796 clubs) and `competitions.csv` (65 competitions). Snapshot current to 6 July 2026.
- **From:** the open project [transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) (GitHub user dcaribou), published on Kaggle as [davidcariboo/player-scores](https://www.kaggle.com/datasets/davidcariboo/player-scores). The underlying data comes from Transfermarkt.
- **Licence:** CC0 1.0 (public domain dedication), as listed for the dataset.
- **How to get it:** download the dataset from Kaggle (free account), unzip it, and put the four CSVs above in `data/raw/`. The raw files (~38 MB) are left out of git to keep the repo light. `player_valuations.csv` is not needed.

## 2. Map shapes (`naturalearth_lowres_africa_europe_asia.geojson`)
- **What:** country outlines for Africa, Europe and Asia at low resolution.
- **From:** [Natural Earth](https://www.naturalearthdata.com/) 1:110m countries, as bundled with GeoPandas 0.14 (`naturalearth_lowres`).
- **Licence:** public domain.

## 3. Derived files (`outputs/`, committed)
`african_born_players_in_europe.csv`, `career_archetypes.csv`, `routes_country_to_league.csv` and `metrics.json` are built from source 1 by the notebook and share its CC0 status.
