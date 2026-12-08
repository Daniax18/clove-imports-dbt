"""
Prix et volumes du girofle importé par pays.

Couche "Serve" du projet : l'app lit UNIQUEMENT la table finale dbt
`fct_clove_price_per_kg`. Le nettoyage et les règles métier restent dans dbt ;
ici on ne fait que filtrer, agréger pour l'affichage et dessiner.

Lancer depuis la racine du projet :
    streamlit run app/streamlit_app.py
"""

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "clove.duckdb"
TABLE = "main.fct_clove_price_per_kg"

# Mêmes bornes que le test dbt `assert_price_per_kg_is_realistic`
PRICE_MIN, PRICE_MAX = 1, 50

MARGIN = dict(l=0, r=0, t=10, b=0)

st.set_page_config(page_title="Girofle importé", page_icon="🌿", layout="wide")


# --------------------------------------------------------------------------- #
# Données
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=600)
def load_data() -> pd.DataFrame:
    # Connexion courte, en lecture seule, fermée tout de suite :
    # elle ne bloque pas un `dbt build` lancé pendant que l'app tourne.
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(f"select * from {TABLE}").df()


if not DB_PATH.exists():
    st.error(f"Base introuvable : {DB_PATH}. Lance d'abord `dbt build` à la racine du projet.")
    st.stop()

df = load_data()
df["period_month"] = pd.to_datetime(df["period_month"])
df["tonnes"] = df["quantity_kg"] / 1000

# --------------------------------------------------------------------------- #
# Filtres
# --------------------------------------------------------------------------- #
st.sidebar.header("Filtres")

years = sorted(df["year"].unique().tolist(), reverse=True)
default_year = 2025 if 2025 in years else years[0]
year = st.sidebar.selectbox("Année", years, index=years.index(default_year))

min_tonnes = st.sidebar.slider(
    "Volume minimum par pays (tonnes sur l'année)",
    min_value=0, max_value=500, value=10, step=10,
    help="Écarte les petits importateurs, dont le prix moyen est peu fiable.",
)

exclude_outliers = st.sidebar.checkbox(
    f"Exclure les mois hors {PRICE_MIN}–{PRICE_MAX} USD/kg",
    value=True,
    help="Les mêmes lignes que celles signalées par le test dbt (warning).",
)

if exclude_outliers:
    df = df[df["price_usd_per_kg"].between(PRICE_MIN, PRICE_MAX)]

df_year = df[df["year"] == year]

# Prix annuel par pays = somme des valeurs / somme des quantités
# (moyenne pondérée par le volume, et non moyenne des prix mensuels).
yearly = (
    df_year
    .groupby("country", as_index=False)
    .agg(value_usd=("value_usd", "sum"), quantity_kg=("quantity_kg", "sum"))
)
yearly["tonnes"] = yearly["quantity_kg"] / 1000
yearly["price_usd_per_kg"] = yearly["value_usd"] / yearly["quantity_kg"]
yearly = yearly[yearly["tonnes"] >= min_tonnes]

# --------------------------------------------------------------------------- #
# En-tête
# --------------------------------------------------------------------------- #
st.title("🌿 Girofle importé : prix et volumes")
st.caption("Source : ITC Trade Map, SH 090710 · transformé avec dbt + DuckDB")

if yearly.empty:
    st.warning("Aucun pays ne correspond à ces filtres. Baisse le volume minimum.")
    st.stop()

all_countries = sorted(df["country"].unique().tolist())
default_countries = yearly.nlargest(5, "tonnes")["country"].tolist()


def pick_countries(key: str) -> list[str]:
    """Sélecteur de pays propre à chaque graphe d'évolution."""
    return st.multiselect("Pays à comparer", all_countries, default=default_countries, key=key)


def fmt_t(x: float) -> str:
    return f"{x:,.0f} t".replace(",", " ")


def month_axis(fig: go.Figure) -> None:
    """Axe X mensuel lisible pour les graphes 'sur l'année'."""
    fig.update_xaxes(dtick="M1", tickformat="%b")


tab_price, tab_volume = st.tabs(["💲 Prix", "📦 Volume"])

# =========================================================================== #
# Onglet PRIX
# =========================================================================== #
with tab_price:
    avg_price = yearly["value_usd"].sum() / yearly["quantity_kg"].sum()
    most = yearly.loc[yearly["price_usd_per_kg"].idxmax()]
    least = yearly.loc[yearly["price_usd_per_kg"].idxmin()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Prix moyen pondéré {year}", f"{avg_price:.2f} USD/kg")
    c2.metric("Le plus cher", most["country"], f"{most['price_usd_per_kg']:.2f} USD/kg", delta_color="off")
    c3.metric("Le moins cher", least["country"], f"{least['price_usd_per_kg']:.2f} USD/kg", delta_color="off")
    c4.metric("Volume total", fmt_t(yearly["tonnes"].sum()))

    # --- Classement ------------------------------------------------------- #
    st.subheader(f"Prix au kg par pays en {year}")
    st.caption("Les 20 plus gros importateurs de l'année, triés par prix. Ligne pointillée = moyenne pondérée.")

    top = yearly.nlargest(20, "tonnes").sort_values("price_usd_per_kg")
    fig_bar = px.bar(
        top,
        x="price_usd_per_kg",
        y="country",
        orientation="h",
        hover_data={"tonnes": ":,.0f", "price_usd_per_kg": ":.2f"},
        labels={"price_usd_per_kg": "USD/kg", "country": "", "tonnes": "Tonnes"},
        height=max(350, 28 * len(top)),
    )
    fig_bar.add_vline(x=avg_price, line_dash="dash", line_color="gray")
    fig_bar.update_layout(margin=MARGIN)
    st.plotly_chart(fig_bar, key="price_bar")

    # --- Évolution historique -------------------------------------------- #
    st.subheader("Évolution mensuelle du prix (toutes années)")
    countries = pick_countries("countries_price_all")
    if countries:
        monthly = df[df["country"].isin(countries)].sort_values("period_month")
        fig_line = px.line(
            monthly,
            x="period_month",
            y="price_usd_per_kg",
            color="country",
            labels={"period_month": "", "price_usd_per_kg": "USD/kg", "country": "Pays"},
        )
        fig_line.update_layout(margin=MARGIN, hovermode="x unified")
        st.plotly_chart(fig_line, key="price_line_all")
    else:
        st.info("Choisis au moins un pays.")

    # --- Évolution sur l'année filtrée ----------------------------------- #
    st.subheader(f"Prix mois par mois en {year}")
    st.caption("Pays sélectionnés + moyenne pondérée de tous les pays (pointillés).")
    countries = pick_countries("countries_price_year")

    market_month = (
        df_year.groupby("period_month", as_index=False)
        .agg(value_usd=("value_usd", "sum"), quantity_kg=("quantity_kg", "sum"))
    )
    market_month["price_usd_per_kg"] = market_month["value_usd"] / market_month["quantity_kg"]

    fig_year_price = px.line(
        df_year[df_year["country"].isin(countries)].sort_values("period_month"),
        x="period_month",
        y="price_usd_per_kg",
        color="country",
        markers=True,
        labels={"period_month": "", "price_usd_per_kg": "USD/kg", "country": "Pays"},
    )
    fig_year_price.add_trace(go.Scatter(
        x=market_month["period_month"],
        y=market_month["price_usd_per_kg"],
        name="Moyenne pondérée (tous pays)",
        mode="lines+markers",
        line=dict(color="gray", dash="dash", width=3),
    ))
    fig_year_price.update_layout(margin=MARGIN, hovermode="x unified")
    fig_year_price.update_traces(hovertemplate="%{y:.2f} USD/kg")
    month_axis(fig_year_price)
    st.plotly_chart(fig_year_price, key="price_line_year")

# =========================================================================== #
# Onglet VOLUME
# =========================================================================== #
with tab_volume:
    # Totaux de marché : tous pays (sans le filtre de volume minimum),
    # pour que la comparaison avec l'année précédente reste homogène.
    total_year = df_year["tonnes"].sum()
    prev = df[df["year"] == year - 1]
    total_prev = prev["tonnes"].sum() if not prev.empty else None
    delta = f"{(total_year / total_prev - 1):+.1%} vs {year - 1}" if total_prev else None

    biggest = yearly.loc[yearly["tonnes"].idxmax()]
    share = biggest["tonnes"] / total_year if total_year else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Volume total importé {year}", fmt_t(total_year), delta)
    c2.metric("Plus gros importateur", biggest["country"], f"{fmt_t(biggest['tonnes'])} · {share:.0%}", delta_color="off")
    c3.metric("Pays affichés", f"{len(yearly)}", help="Pays au-dessus du volume minimum choisi.")
    c4.metric("Volume moyen par pays", fmt_t(yearly["tonnes"].mean()))

    # --- Classement ------------------------------------------------------- #
    st.subheader(f"Volume importé par pays en {year}")
    st.caption("Les 20 plus gros importateurs de l'année.")

    top_vol = yearly.nlargest(20, "tonnes").sort_values("tonnes")
    fig_vol_bar = px.bar(
        top_vol,
        x="tonnes",
        y="country",
        orientation="h",
        hover_data={"tonnes": ":,.0f", "price_usd_per_kg": ":.2f"},
        labels={"tonnes": "Tonnes", "country": "", "price_usd_per_kg": "USD/kg"},
        height=max(350, 28 * len(top_vol)),
    )
    fig_vol_bar.update_layout(margin=MARGIN)
    st.plotly_chart(fig_vol_bar, key="vol_bar")

    # --- Évolution historique -------------------------------------------- #
    st.subheader("Évolution mensuelle du volume (toutes années)")
    countries = pick_countries("countries_vol_all")
    if countries:
        monthly_vol = df[df["country"].isin(countries)].sort_values("period_month")
        fig_vol_line = px.line(
            monthly_vol,
            x="period_month",
            y="tonnes",
            color="country",
            labels={"period_month": "", "tonnes": "Tonnes", "country": "Pays"},
        )
        fig_vol_line.update_layout(margin=MARGIN, hovermode="x unified")
        fig_vol_line.update_traces(hovertemplate="%{y:,.1f} t")
        st.plotly_chart(fig_vol_line, key="vol_line_all")
    else:
        st.info("Choisis au moins un pays.")

    # --- Évolution sur l'année filtrée ----------------------------------- #
    st.subheader(f"Volume mois par mois en {year}")
    st.caption("Barres empilées : pays sélectionnés + « Autres pays », la hauteur totale = tout le marché.")
    countries = pick_countries("countries_vol_year")

    vol_year = df_year.assign(
        group=df_year["country"].where(df_year["country"].isin(countries), "Autres pays")
    )
    vol_year = vol_year.groupby(["period_month", "group"], as_index=False)["tonnes"].sum()
    order = [c for c in countries if c in vol_year["group"].unique()] + ["Autres pays"]

    fig_year_vol = px.bar(
        vol_year,
        x="period_month",
        y="tonnes",
        color="group",
        category_orders={"group": order},
        color_discrete_map={"Autres pays": "lightgray"},
        labels={"period_month": "", "tonnes": "Tonnes", "group": "Pays"},
    )
    fig_year_vol.update_layout(margin=MARGIN, barmode="stack", hovermode="x unified")
    fig_year_vol.update_traces(hovertemplate="%{y:,.1f} t")
    month_axis(fig_year_vol)
    st.plotly_chart(fig_year_vol, key="vol_bar_year")

# --------------------------------------------------------------------------- #
# Données détaillées
# --------------------------------------------------------------------------- #
with st.expander(f"Données mensuelles {year}"):
    detail = (
        df_year
        .sort_values(["country", "period_month"])
        [["country", "period_month", "value_usd", "quantity_kg", "price_usd_per_kg"]]
    )
    st.dataframe(detail, hide_index=True)
    st.download_button(
        "Télécharger en CSV",
        detail.to_csv(index=False).encode("utf-8"),
        file_name=f"clove_price_per_kg_{year}.csv",
        mime="text/csv",
    )
