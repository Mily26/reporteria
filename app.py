import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Reportería Global – PIB & Inflación",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Load data ────────────────────────────────────────────────────────────────
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv("data/global_gdp_inflation_2000_2024.csv")
    df["GDP_Growth_Percent"] = pd.to_numeric(df["GDP_Growth_Percent"], errors="coerce")
    df["Inflation_Percent"] = pd.to_numeric(df["Inflation_Percent"], errors="coerce")
    return df

df = load_data()

# ── Sidebar filters ─────────────────────────────────────────────────────────
st.sidebar.title("🔎 Filtros")

all_countries = sorted(df["Country"].unique())
default_countries = ["United States", "China", "Germany", "Brazil", "Japan"]
default_countries = [c for c in default_countries if c in all_countries]

selected_countries = st.sidebar.multiselect(
    "Países", all_countries, default=default_countries
)

year_min, year_max = int(df["Year"].min()), int(df["Year"].max())
year_range = st.sidebar.slider(
    "Rango de años", year_min, year_max, (year_min, year_max)
)

# Filter
mask = (
    df["Country"].isin(selected_countries)
    & df["Year"].between(*year_range)
)
filtered = df[mask].copy()

# ── Header ───────────────────────────────────────────────────────────────────
st.title("📊 Reportería Global – PIB & Inflación (2000‑2024)")
st.markdown(
    "Dashboard interactivo para explorar el **crecimiento del PIB** y la "
    "**inflación** de **214 países** con datos del Banco Mundial."
)

if filtered.empty:
    st.warning("No hay datos para los filtros seleccionados. Ajusta los filtros en la barra lateral.")
    st.stop()

# ── KPI cards ────────────────────────────────────────────────────────────────
latest_year = filtered["Year"].max()
latest = filtered[filtered["Year"] == latest_year]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Países seleccionados", len(selected_countries))
col2.metric("Año más reciente", latest_year)
col3.metric(
    "PIB promedio (%)",
    f"{latest['GDP_Growth_Percent'].mean():.2f}"
    if latest["GDP_Growth_Percent"].notna().any()
    else "N/D",
)
col4.metric(
    "Inflación promedio (%)",
    f"{latest['Inflation_Percent'].mean():.2f}"
    if latest["Inflation_Percent"].notna().any()
    else "N/D",
)

st.divider()

# ── 1. Line charts: GDP & Inflation over time ───────────────────────────────
st.subheader("📈 Evolución temporal")

tab_gdp, tab_inf, tab_both = st.tabs(["Crecimiento PIB", "Inflación", "Comparativa"])

with tab_gdp:
    fig_gdp = px.line(
        filtered,
        x="Year",
        y="GDP_Growth_Percent",
        color="Country",
        markers=True,
        title="Crecimiento del PIB (%)",
        labels={"GDP_Growth_Percent": "PIB (%)", "Year": "Año"},
    )
    fig_gdp.update_layout(hovermode="x unified", height=480)
    st.plotly_chart(fig_gdp, use_container_width=True)

with tab_inf:
    fig_inf = px.line(
        filtered,
        x="Year",
        y="Inflation_Percent",
        color="Country",
        markers=True,
        title="Inflación (%)",
        labels={"Inflation_Percent": "Inflación (%)", "Year": "Año"},
    )
    fig_inf.update_layout(hovermode="x unified", height=480)
    st.plotly_chart(fig_inf, use_container_width=True)

with tab_both:
    fig_both = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        subplot_titles=("Crecimiento del PIB (%)", "Inflación (%)"),
        vertical_spacing=0.08,
    )
    colors = px.colors.qualitative.Plotly
    for i, country in enumerate(selected_countries):
        sub = filtered[filtered["Country"] == country]
        color = colors[i % len(colors)]
        fig_both.add_trace(
            go.Scatter(
                x=sub["Year"], y=sub["GDP_Growth_Percent"],
                name=country, legendgroup=country,
                mode="lines+markers", line=dict(color=color),
            ),
            row=1, col=1,
        )
        fig_both.add_trace(
            go.Scatter(
                x=sub["Year"], y=sub["Inflation_Percent"],
                name=country, legendgroup=country,
                showlegend=False,
                mode="lines+markers", line=dict(color=color),
            ),
            row=2, col=1,
        )
    fig_both.update_layout(height=700, hovermode="x unified")
    st.plotly_chart(fig_both, use_container_width=True)

st.divider()

# ── 2. Bar chart: latest year comparison ─────────────────────────────────────
st.subheader("📊 Comparativa por país (último año disponible)")

col_bar1, col_bar2 = st.columns(2)

with col_bar1:
    fig_bar_gdp = px.bar(
        latest.sort_values("GDP_Growth_Percent", ascending=True),
        x="GDP_Growth_Percent",
        y="Country",
        orientation="h",
        color="GDP_Growth_Percent",
        color_continuous_scale="RdYlGn",
        title=f"Crecimiento PIB – {latest_year}",
        labels={"GDP_Growth_Percent": "PIB (%)", "Country": ""},
    )
    fig_bar_gdp.update_layout(height=max(350, len(selected_countries) * 40))
    st.plotly_chart(fig_bar_gdp, use_container_width=True)

with col_bar2:
    fig_bar_inf = px.bar(
        latest.sort_values("Inflation_Percent", ascending=True),
        x="Inflation_Percent",
        y="Country",
        orientation="h",
        color="Inflation_Percent",
        color_continuous_scale="YlOrRd",
        title=f"Inflación – {latest_year}",
        labels={"Inflation_Percent": "Inflación (%)", "Country": ""},
    )
    fig_bar_inf.update_layout(height=max(350, len(selected_countries) * 40))
    st.plotly_chart(fig_bar_inf, use_container_width=True)

st.divider()

# ── 3. Scatter: GDP vs Inflation ─────────────────────────────────────────────
st.subheader("🔵 PIB vs Inflación")

scatter_year = st.select_slider(
    "Selecciona un año para el scatter",
    options=sorted(filtered["Year"].unique()),
    value=latest_year,
)
scatter_data = filtered[filtered["Year"] == scatter_year]

fig_scatter = px.scatter(
    scatter_data,
    x="GDP_Growth_Percent",
    y="Inflation_Percent",
    color="Country",
    size_max=18,
    title=f"PIB vs Inflación – {scatter_year}",
    labels={
        "GDP_Growth_Percent": "Crecimiento PIB (%)",
        "Inflation_Percent": "Inflación (%)",
    },
    hover_data={"Country": True, "ISO3": True},
)
fig_scatter.update_layout(height=520)
st.plotly_chart(fig_scatter, use_container_width=True)

st.divider()

# ── 4. World map ─────────────────────────────────────────────────────────────
st.subheader("🗺️ Mapa mundial")

map_metric = st.radio(
    "Indicador", ["GDP_Growth_Percent", "Inflation_Percent"],
    format_func=lambda x: "Crecimiento PIB (%)" if "GDP" in x else "Inflación (%)",
    horizontal=True,
)
map_year = st.select_slider(
    "Año para el mapa",
    options=sorted(df["Year"].unique()),
    value=latest_year,
    key="map_year",
)
map_data = df[df["Year"] == map_year].dropna(subset=[map_metric])

fig_map = px.choropleth(
    map_data,
    locations="ISO3",
    color=map_metric,
    hover_name="Country",
    color_continuous_scale="RdYlGn" if "GDP" in map_metric else "YlOrRd_r",
    title=f"{'Crecimiento PIB' if 'GDP' in map_metric else 'Inflación'} – {map_year}",
    labels={map_metric: "%" },
)
fig_map.update_layout(height=550, geo=dict(showframe=False))
st.plotly_chart(fig_map, use_container_width=True)

st.divider()

# ── 5. Ranking table ─────────────────────────────────────────────────────────
st.subheader("🏆 Ranking global")

rank_col1, rank_col2 = st.columns(2)
rank_data = df[df["Year"] == map_year].copy()

with rank_col1:
    st.markdown(f"**Top 10 – Mayor crecimiento PIB ({map_year})**")
    top_gdp = (
        rank_data.dropna(subset=["GDP_Growth_Percent"])
        .nlargest(10, "GDP_Growth_Percent")[["Country", "ISO3", "GDP_Growth_Percent"]]
        .reset_index(drop=True)
    )
    top_gdp.index += 1
    st.dataframe(top_gdp, use_container_width=True)

with rank_col2:
    st.markdown(f"**Top 10 – Mayor inflación ({map_year})**")
    top_inf = (
        rank_data.dropna(subset=["Inflation_Percent"])
        .nlargest(10, "Inflation_Percent")[["Country", "ISO3", "Inflation_Percent"]]
        .reset_index(drop=True)
    )
    top_inf.index += 1
    st.dataframe(top_inf, use_container_width=True)

st.divider()

# ── 6. Raw data explorer ─────────────────────────────────────────────────────
with st.expander("📄 Ver datos filtrados"):
    st.dataframe(
        filtered.sort_values(["Country", "Year"]),
        use_container_width=True,
        height=400,
    )
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Descargar CSV filtrado",
        csv,
        file_name="datos_filtrados.csv",
        mime="text/csv",
    )

# ── Footer ───────────────────────────────────────────────────────────────────
st.caption("Fuente: World Bank API · Dashboard creado con Streamlit + Plotly")
