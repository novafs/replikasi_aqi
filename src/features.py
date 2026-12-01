import numpy as np
import pandas as pd

from common import POLLUTANTS

WEATHER_COLUMNS = [
    "temperature_2m_mean", "relative_humidity_2m_mean", "precipitation_sum",
    "wind_speed_10m_mean", "wind_direction_10m_dominant", "surface_pressure_mean",
]


def _add_history_features(data, columns):
    for station, group in data.groupby("station", sort=False):
        dates = pd.DatetimeIndex(group["date"])
        original_index = group.index
        for column in columns:
            indexed = pd.Series(group[column].to_numpy(), index=dates)
            for lag in (1, 3, 7):
                source_dates = dates - pd.to_timedelta(lag, unit="D")
                data.loc[original_index, f"{column}_lag{lag}"] = indexed.reindex(source_dates).to_numpy()
            calendar = pd.date_range(dates.min(), dates.max(), freq="D")
            daily = indexed.reindex(calendar)
            for window in (3, 7):
                rolling = daily.shift(1).rolling(window, min_periods=window).mean()
                data.loc[original_index, f"{column}_roll{window}"] = rolling.reindex(dates).to_numpy()


def make_features(frame, forecast=False, with_weather=False, engineered=False):
    data = frame.sort_values(["station", "date"]).copy().reset_index(drop=True)
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month
    data["day_of_week"] = data["date"].dt.dayofweek
    data["day_of_year"] = data["date"].dt.dayofyear
    data["month_sin"] = np.sin(2 * np.pi * data["month"] / 12)
    data["month_cos"] = np.cos(2 * np.pi * data["month"] / 12)
    data["doy_sin"] = np.sin(2 * np.pi * data["day_of_year"] / 365.25)
    data["doy_cos"] = np.cos(2 * np.pi * data["day_of_year"] / 365.25)

    value_columns = [column for column in POLLUTANTS + ["max"] if column in data]
    if forecast:
        _add_history_features(data, value_columns)
    if engineered and {"pm25", "pm10"}.issubset(data.columns):
        data["pm25_pm10_ratio"] = data["pm25"] / data["pm10"].replace(0, np.nan)
    if with_weather:
        missing = [column for column in WEATHER_COLUMNS if column not in data]
        if missing:
            raise ValueError(f"Kolom cuaca tidak tersedia: {missing}")
        if engineered:
            # Same-day weather and pollutant values are available at forecast origin t.
            data["humidity_x_pm10"] = data["relative_humidity_2m_mean"] * data["pm10"]
            data["wind_speed_x_pm10"] = data["wind_speed_10m_mean"] * data["pm10"]
    else:
        data = data.drop(columns=[column for column in WEATHER_COLUMNS if column in data])

    forbidden = {
        "date", "critical", "category", "target_category", "target_max",
        "target_date", "source_file", "max",
    }
    features = data.drop(columns=[column for column in forbidden if column in data])
    target_category = data.get("target_category", data.get("category"))
    target_max = data.get("target_max", data.get("max"))
    return features, target_category, target_max
