import requests
import pandas as pd

URL_MAD = "https://meteometrics.rlopez.org/clean-historical-data/MAD"
URL_LON = "https://meteometrics.rlopez.org/clean-historical-data/LON"


def load_data() -> pd.DataFrame:
    """Obtiene, normaliza, convierte y enriquece los datos de ambas ciudades."""
    # Realiza la petición para Madrid
    response = requests.get(URL_MAD, timeout=30)
    response.raise_for_status()
    raw_data_madrid = response.json()

    # Realiza la petición para Londres
    response = requests.get(URL_LON, timeout=30)
    response.raise_for_status()
    raw_data_londres = response.json()

    # Normaliza cada respuesta y añade la ciudad correspondiente
    df_madrid = pd.json_normalize(raw_data_madrid)
    df_madrid["city"] = "Madrid"

    df_londres = pd.json_normalize(raw_data_londres)
    df_londres["city"] = "Londres"

    # Unifica ambos conjuntos en un único DataFrame
    df_total = pd.concat([df_madrid, df_londres], ignore_index=True)

    # Convierte solo las temperaturas expresadas en Fahrenheit.
    # La máscara evita modificar las filas que ya están en Celsius.
    fahrenheit_mask = df_total["metrics.temperature.unit"] == "F"
    temperature_columns = [
        "metrics.temperature.max",
        "metrics.temperature.avg",
        "metrics.temperature.min",
    ]
    for column in temperature_columns:
        df_total.loc[fahrenheit_mask, column] = (
            (df_total.loc[fahrenheit_mask, column] - 32) * 5 / 9
        )
    df_total.loc[fahrenheit_mask, "metrics.temperature.unit"] = "C"

    # Convierte solo las lluvias expresadas en pulgadas.
    # 1 pulgada equivale a 25.4 milímetros.
    inches_mask = df_total["metrics.precipitation.unit"] == "inches"
    df_total.loc[inches_mask, "metrics.precipitation.avg"] = (
        df_total.loc[inches_mask, "metrics.precipitation.avg"] * 25.4
    )
    df_total.loc[inches_mask, "metrics.precipitation.unit"] = "mm"

    # Calcula la diferencia entre temperatura máxima y mínima.
    df_total["thermal_range"] = (
        df_total["metrics.temperature.max"] - df_total["metrics.temperature.min"]
    )

    # Ordena temporalmente antes de acumular la lluvia por ciudad y año.
    # El índice original se conserva para devolver el DataFrame sin reordenar.
    original_index = df_total.index
    chronological = df_total.sort_values(["city", "year", "month"])
    chronological["cumulative_rain_year"] = chronological.groupby(
        ["city", "year"]
    )["metrics.precipitation.avg"].cumsum()
    df_total["cumulative_rain_year"] = chronological["cumulative_rain_year"].reindex(
        original_index
    )

    # Divide la temperatura máxima entre la lluvia media de cada mes.
    df_total["kpi.heat_stress_index"] = (
        df_total["metrics.temperature.max"]
        / df_total["metrics.precipitation.avg"]
    )

    # Calcula el Z-score respecto a la media y desviación histórica de cada ciudad.
    temperature_avg = df_total["metrics.temperature.avg"]
    city_mean = temperature_avg.groupby(df_total["city"]).transform("mean")
    city_std = temperature_avg.groupby(df_total["city"]).transform("std")
    df_total["kpi.temp_zscore"] = (temperature_avg - city_mean) / city_std

    return df_total


def main() -> None:
    try:
        print(load_data())
    except requests.exceptions.RequestException as error:
        print(f"Error en la petición: {error}")


if __name__ == "__main__":
    main()