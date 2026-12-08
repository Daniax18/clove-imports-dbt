# 🌿 clove-imports-dbt

Learning dbt project: cleans **ITC Trade Map** clove import data (HS 090710) and computes the **monthly import price per kg by country** with **dbt + DuckDB**, then serves it in a small **Streamlit** app.

Staging / intermediate / fact models, data tests, `dbt docs`, and a dashboard — all running locally, no server, no cloud.

---

## Goal

Turn two raw, wide, hand-downloaded CSV exports into one clean, tested, documented table:

> **`fct_clove_price_per_kg`** — one row per *importing country × month*, Jan 2016 → May 2026, with value (USD), quantity (kg) and price (USD/kg).

This project covers the **Transform** step of an ELT workflow: structuring a dbt project, writing models and tests, and generating documentation.

---

## Tech stack

| Tool | Role |
|---|---|
| **dbt-core + dbt-duckdb** | Orchestrates SQL models, tests and documentation |
| **DuckDB** | Local analytical database, stored in a single file (`clove.duckdb`) |
| **SQL** | Language of every model |
| **Streamlit + Plotly** | Dashboard reading the final table |
| **Python venv / pip** | Isolated environment |
| **Git + GitHub** | Version control |

---

## Pipeline

```
  ITC Trade Map (manual download)
              │
              ▼
┌─────────────────────────────────────────────────────────┐
│  SEEDS           values.csv              qty.csv        │  dbt seed
└───────────────────────┬──────────────────────┬──────────┘
                        ▼                      ▼
┌─────────────────────────────────────────────────────────┐
│  STAGING      stg_..._values          stg_..._qty       │  clean + unpivot
└───────────────────────┬──────────────────────┬──────────┘
                        └──────────┬───────────┘
                                   ▼
┌─────────────────────────────────────────────────────────┐
│  INTERMEDIATE        int_clove_imports_joined           │  join value × qty
└──────────────────────────────────┬──────────────────────┘
                                   ▼
┌─────────────────────────────────────────────────────────┐
│  MARTS               fct_clove_price_per_kg             │  price per kg + tests
└──────────────────────────────────┬──────────────────────┘
                     ┌─────────────┴─────────────┐
                     ▼                           ▼
              dbt docs serve               Streamlit app
            (lineage, tests)           (charts, filters)

   Everything lives in a single file: clove.duckdb
```

| Layer | Model | Materialization | What it does |
|---|---|---|---|
| Seeds | `cloves_world_imports_values_2016_2026` | table | Raw Trade Map export — import value, USD thousand, one column per month |
| Seeds | `cloves_world_imports_qty_2016_2026` | table | Raw Trade Map export — import quantity + unit, one column per month |
| Staging | `stg_trademap__clove_import_values` | view | Renames columns, removes the "World" row, unpivots months to rows, casts types |
| Staging | `stg_trademap__clove_import_qty` | view | Same, and re-attaches each month's unit (`Kilograms`) |
| Intermediate | `int_clove_imports_joined` | view | Inner join of value and quantity on `country_code + period_month` |
| Marts | `fct_clove_price_per_kg` | **table** | Converts units, adds `year` / `month`, computes `price_usd_per_kg`, drops zero rows |

---

## Project structure

```
clove-imports-dbt/
├── README.md
├── .gitignore
├── requirements.txt               # dbt-duckdb, streamlit, plotly
├── dbt_project.yml                # project config, materializations per folder
├── profiles.yml                   # DuckDB connection → clove.duckdb
│
├── seeds/
│   ├── _seeds.yml                 # descriptions + column types (codes kept as text)
│   ├── cloves_world_imports_values_2016_2026.csv
│   └── cloves_world_imports_qty_2016_2026.csv
│
├── models/
│   ├── overview.md                # dbt docs home page
│   ├── staging/
│   │   ├── _staging.yml
│   │   ├── stg_trademap__clove_import_values.sql
│   │   └── stg_trademap__clove_import_qty.sql
│   ├── intermediate/
│   │   ├── _intermediate.yml
│   │   └── int_clove_imports_joined.sql
│   └── marts/
│       ├── _marts.yml
│       └── fct_clove_price_per_kg.sql
│
├── tests/
│   └── assert_price_per_kg_is_realistic.sql
│
├── macros/
└── app/
    └── streamlit_app.py
```

---

## Data source

- **Provider:** [ITC Trade Map](https://www.trademap.org)
- **Product:** HS **090710** — cloves (whole fruit, cloves and stems), neither crushed nor ground
- **View:** list of importing countries, partner = World, **monthly** time series
- **Period:** January 2016 → May 2026
- **Files:** two separate CSV exports — one for **values** (USD thousand), one for **quantities** (kg, with a unit column per month)

The CSVs are versioned in `seeds/` so anyone can rebuild the project. To refresh them, download the same views from Trade Map, keep the file names, and **do not open/save them in Excel** (it changes separators and number formats).

---

## Getting started

### 1. Clone and create the environment

```bash
git clone https://github.com/<your-username>/clove-imports-dbt.git
cd clove-imports-dbt

python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Check the setup

```bash
dbt --version     # should list Core + the duckdb plugin
dbt debug         # should end with "All checks passed!"
```

### 3. Build everything

```bash
dbt build
```

### 4. Explore

```bash
dbt docs generate
dbt docs serve                       # http://localhost:8080
streamlit run app/streamlit_app.py   # http://localhost:8501
```

> Run every command **from the project root**: dbt looks for `profiles.yml` in the current directory.

---

## Command reference

| Command | What it does | When to use it |
|---|---|---|
| `dbt debug` | Checks `dbt_project.yml`, `profiles.yml` and the DuckDB connection | After install, or when something won't connect |
| `dbt seed` | Loads the CSV files from `seeds/` into DuckDB tables | After adding or replacing a CSV |
| `dbt seed --full-refresh` | Drops and recreates the seed tables | After changing `column_types` or the CSV columns |
| `dbt run` | Builds all models (views and tables) in dependency order | After editing a `.sql` model |
| `dbt run --select staging` | Builds only the models in `models/staging/` | Working on one layer |
| `dbt run --select fct_clove_price_per_kg+` | Builds a model and everything downstream of it | After changing one model |
| `dbt test` | Runs all data tests | After a run, to validate the data |
| `dbt test --select staging` | Runs only the tests of one layer | Debugging a layer |
| `dbt build` | `seed` + `run` + `test` in DAG order; stops downstream models if a test fails | **The everyday command** |
| `dbt build --no-partial-parse` | Same, but re-reads every file instead of using the parse cache | When dbt seems to ignore a YAML change |
| `dbt show --select <model> --limit 5` | Previews the first rows of a model | Quick check of an output |
| `dbt show --inline "<sql>"` | Runs an ad-hoc query (Jinja `ref()` allowed) | Exploring the data |
| `dbt ls --resource-type test` | Lists every test dbt has detected | Checking a test is registered |
| `dbt docs generate` | Builds the documentation site and catalog into `target/` | After adding descriptions |
| `dbt docs serve [--port 8081]` | Serves the docs site locally | Browsing models, columns, lineage graph |
| `dbt clean` | Deletes `target/` and `dbt_packages/` | Starting from a clean state |
| `streamlit run app/streamlit_app.py` | Starts the dashboard | Viewing the results |

---

## Data tests

| # | Test | Type | Applies to | Why |
|---|---|---|---|---|
| 1 | `not_null` | generic | `country_code`, `period_month` (staging), `country_month_id`, `price_usd_per_kg` (fct) | Key fields and the computed price must never be missing |
| 2 | `unique` | generic | `fct.country_month_id` | Exactly one row per country × month — catches join fan-out |
| 3 | `accepted_values` | generic | `stg_..._qty.quantity_unit` = `Kilograms` | Guards against silent unit changes (tons, "Mixed") |
| 4 | `accepted_values` | generic | `fct.year` ∈ 2016–2026 | No stray year created by the unpivot |
| 5 | `assert_price_per_kg_is_realistic` | **singular** (`severity: warn`) | `fct.price_usd_per_kg` outside [1 ; 50] USD/kg | Flags real-world anomalies (e.g. 1–2 kg monthly shipments) without blocking the pipeline |

Generic tests use the dbt ≥ 1.10 syntax (`data_tests:` + `arguments:`).

---

## Streamlit app

`app/streamlit_app.py` reads **only** `fct_clove_price_per_kg`. Business logic stays in dbt; the app filters, aggregates for display and draws.

- **Sidebar:** year, minimum volume per country (tonnes), toggle to exclude out-of-range prices
- **KPIs:** volume-weighted average price, most / least expensive country, total volume
- **Bar chart:** price per kg of the top 20 importers of the year
- **Line chart:** monthly price evolution for selected countries
- **Table:** monthly detail with CSV download

The app opens a short **read-only** connection and caches the result for 10 minutes, so you can run `dbt build` while it is open. Press `C` → *Clear cache* in the app to see fresh data immediately.

---

## Design decisions

- **One model per source in staging, join in intermediate.** Staging only cleans; combining sources happens one layer up.
- **A single `period_month` date in staging.** `year` and `month` are derived in the fact table, so there is one source of truth for time and simpler joins.
- **Join on `country_code`, not the country name.** Codes are stable; names can change spelling or accents.
- **Codes forced to `varchar` in `_seeds.yml`.** Otherwise `000` → `0` and `090710` → `90710`.
- **Units in column names** (`value_usd_thousand`, `quantity_kg`) to make conversions explicit.
- **Annual prices are volume-weighted** (`sum(value) / sum(quantity)`), never an average of monthly prices.
- **No dimension table yet.** Country has no attributes; a `dim_country` (ISO code, region) becomes useful once we analyse by continent.

---

## Known data caveats

- Some months have very small quantities (1–2 kg), producing unrealistic prices. They are kept in the fact table and flagged by the warning test.
- The most recent months may be incomplete: some countries report late.
- Country names are in French, as exported by Trade Map.

---

## Common pitfalls (and how this project avoids them)

| Pitfall | Symptom | Safeguard here |
|---|---|---|
| Wrong column types on import | Codes lose leading zeros, joins silently fail | `column_types: varchar` in `_seeds.yml` |
| Unit confusion | Prices off by ×1000 | Units in column names + `accepted_values` on unit + realistic-price test |
| Aggregate rows left in | "World" becomes the top importer | `reporterCd <> '000'` filter in staging |
| Join fan-out | Duplicated rows, inflated totals | Full join key + `unique` test |
| Division by zero | `NULL` / `inf` prices | `quantity_kg > 0` filter + `not_null` test |
| Average of averages | Prices skewed by tiny shipments | Volume-weighted price in the app |
| DuckDB file lock | `dbt run` fails while another tool holds the file | Short read-only connection in the app |

---