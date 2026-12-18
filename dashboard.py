import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from pp import load_data


CITY_COLORS = {"Madrid": "#E53935", "Londres": "#1E88E5"}
MONTH_NAMES = [
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]


@st.cache_data(ttl=3600)
def get_data() -> pd.DataFrame:
    """Carga los datos una vez por hora para evitar peticiones repetidas."""
    return load_data()


def create_evolution_chart(data: pd.DataFrame) -> go.Figure:
    """Crea una banda min-máx y una línea media para cada ciudad."""
    chart_data = data.copy()
    chart_data["date"] = pd.to_datetime(
        chart_data["year"].astype(str)
        + "-"
        + chart_data["month"].astype(str)
        + "-01"
    )
    chart_data = chart_data.sort_values(["city", "date"])

    figure = go.Figure()
    for city in ["Madrid", "Londres"]:
        city_data = chart_data[chart_data["city"] == city]
        color = CITY_COLORS[city]

        # La banda se dibuja entre las temperaturas mínima y máxima.
        figure.add_trace(
            go.Scatter(
                x=city_data["date"],
                y=city_data["metrics.temperature.max"],
                name=f"{city} máxima",
                line={"color": color, "width": 1},
                opacity=0.75,
                hovertemplate="%{x|%b %Y}: %{y:.1f} °C<extra></extra>",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=city_data["date"],
                y=city_data["metrics.temperature.min"],
                name=f"{city} mínima",
                line={"color": color, "width": 1},
                fill="tonexty",
                fillcolor=f"rgba{tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) + (0.18,)}",
                opacity=0.75,
                hovertemplate="%{x|%b %Y}: %{y:.1f} °C<extra></extra>",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=city_data["date"],
                y=city_data["metrics.temperature.avg"],
                name=f"{city} media",
                line={"color": color, "width": 3},
                hovertemplate="%{x|%b %Y}: %{y:.1f} °C<extra></extra>",
            )
        )

    figure.update_layout(
        title="Evolución térmica mensual: banda de rango",
        xaxis_title="Fecha",
        yaxis_title="Temperatura (°C)",
        hovermode="x unified",
        legend={"orientation": "h", "y": -0.22},
        template="plotly_white",
        height=580,
    )
    return figure


def get_complete_year_data(data: pd.DataFrame) -> pd.DataFrame:
    """Devuelve los datos de años con los 12 meses para ambas ciudades."""
    complete_years = (
        data.groupby(["city", "year"])["month"]
        .nunique()
        .eq(12)
        .groupby("year")
        .all()
    )
    complete_years = complete_years[complete_years].index
    return data[data["year"].isin(complete_years)]


def create_radar_chart(data: pd.DataFrame) -> go.Figure:
    """Compara el perfil mensual usando solo años con los 12 meses."""
    chart_data = get_complete_year_data(data)

    monthly = (
        chart_data.groupby(["city", "month"], as_index=False)[
            ["metrics.temperature.avg", "metrics.precipitation.avg"]
        ]
        .mean()
        .sort_values(["city", "month"])
    )

    figure = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Temperatura media mensual", "Precipitación media mensual"),
        specs=[[{"type": "polar"}, {"type": "polar"}]],
    )
    for city in ["Madrid", "Londres"]:
        city_data = monthly[monthly["city"] == city]
        color = CITY_COLORS[city]
        figure.add_trace(
            go.Scatterpolar(
                r=city_data["metrics.temperature.avg"],
                theta=city_data["month"].map(
                    lambda month: MONTH_NAMES[month - 1]
                ),
                fill="toself",
                name=city,
                line={"color": color, "width": 3},
                fillcolor=f"rgba{tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) + (0.12,)}",
            ),
            row=1,
            col=1,
        )
        figure.add_trace(
            go.Scatterpolar(
                r=city_data["metrics.precipitation.avg"],
                theta=city_data["month"].map(
                    lambda month: MONTH_NAMES[month - 1]
                ),
                fill="toself",
                name=city,
                line={"color": color, "width": 3},
                fillcolor=f"rgba{tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) + (0.12,)}",
                showlegend=False,
            ),
            row=1,
            col=2,
        )

    figure.update_polars(
        angularaxis={"direction": "clockwise", "rotation": 90},
        radialaxis={"showline": False},
    )
    figure.update_layout(
        title="Perfil climático mensual de Madrid y Londres",
        template="plotly_white",
        height=620,
        legend={"orientation": "h", "y": -0.12},
    )
    return figure


def show_summary(data: pd.DataFrame) -> None:
    """Muestra un resumen instantáneo del último mes disponible por ciudad."""
    st.subheader("Resumen instantáneo")
    latest_year = int(data["year"].max())
    latest_month = int(data[data["year"] == latest_year]["month"].max())
    latest = data[(data["year"] == latest_year) & (data["month"] == latest_month)]

    columns = st.columns(2)
    for column, city in zip(columns, ["Madrid", "Londres"]):
        city_row = latest[latest["city"] == city].iloc[0]
        with column:
            st.markdown(f"### {city}")
            st.caption(f"Último dato disponible: {MONTH_NAMES[latest_month - 1]} {latest_year}")
            metric_columns = st.columns(2)
            metric_columns[0].metric(
                "Temperatura media",
                f"{city_row['metrics.temperature.avg']:.1f} °C",
            )
            metric_columns[1].metric(
                "Temperatura máxima",
                f"{city_row['metrics.temperature.max']:.1f} °C",
            )
            metric_columns = st.columns(2)
            metric_columns[0].metric(
                "Temperatura mínima",
                f"{city_row['metrics.temperature.min']:.1f} °C",
            )
            metric_columns[1].metric(
                "Precipitación",
                f"{city_row['metrics.precipitation.avg']:.1f} mm",
            )


def main() -> None:
    st.set_page_config(page_title="Dashboard climático", layout="wide")
    st.title("Dashboard climático: Madrid y Londres")

    try:
        data = get_data()
    except Exception as error:
        st.error(f"No se pudieron cargar los datos: {error}")
        return

    show_summary(data)

    st.divider()
    st.subheader("Evolución térmica")
    st.plotly_chart(create_evolution_chart(data), use_container_width=True)
    madrid_range = data[data["city"] == "Madrid"]["thermal_range"].mean()
    london_range = data[data["city"] == "Londres"]["thermal_range"].mean()
    st.info(
        "Interpretación: la banda muestra el rango entre la temperatura mínima y "
        "máxima; la línea central representa la media mensual. "
        f"Madrid presenta una oscilación térmica media de {madrid_range:.1f} °C, "
        f"frente a {london_range:.1f} °C en Londres."
    )

    st.divider()
    st.subheader("Perfil climático mensual")
    st.plotly_chart(create_radar_chart(data), use_container_width=True)
    complete_data = get_complete_year_data(data)
    madrid_temp = complete_data[complete_data["city"] == "Madrid"][
        "metrics.temperature.avg"
    ].mean()
    london_temp = complete_data[complete_data["city"] == "Londres"][
        "metrics.temperature.avg"
    ].mean()
    madrid_rain = complete_data[complete_data["city"] == "Madrid"][
        "metrics.precipitation.avg"
    ].mean()
    london_rain = complete_data[complete_data["city"] == "Londres"][
        "metrics.precipitation.avg"
    ].mean()
    st.info(
        "Interpretación: el radar superpone los perfiles de los 12 meses. "
        f"Madrid tiene una temperatura media histórica de {madrid_temp:.1f} °C "
        f"y una lluvia media mensual de {madrid_rain:.1f} mm; Londres registra "
        f"{london_temp:.1f} °C y {london_rain:.1f} mm."
    )


if __name__ == "__main__":
    main()
