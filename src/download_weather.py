import json
import time
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

import pandas as pd
import requests

from common import CONFIGS, WEATHER_RAW

API = "https://archive-api.open-meteo.com/v1/archive"
START = "2010-01-01"
END = "2021-12-31"
VARIABLES = [
    "temperature_2m_mean", "relative_humidity_2m_mean", "precipitation_sum",
    "wind_speed_10m_mean", "wind_direction_10m_dominant", "surface_pressure_mean",
]


def main():
    stations_path = CONFIGS / "stations.csv"
    if not stations_path.exists():
        raise FileNotFoundError(f"Buat {stations_path} dengan kolom station,latitude,longitude")
    stations = pd.read_csv(stations_path, comment="#")
    required = {"station", "latitude", "longitude"}
    if not required.issubset(stations.columns) or stations.empty:
        raise ValueError(
            "Isi configs/stations.csv dengan koordinat yang diverifikasi. "
            "Format: station,latitude,longitude"
        )
    if stations[list(required)].isna().any().any():
        raise ValueError("Nama stasiun dan koordinat tidak boleh kosong")
    if stations["station"].astype(str).duplicated().any():
        raise ValueError("Nama station pada configs/stations.csv harus unik")

    WEATHER_RAW.mkdir(parents=True, exist_ok=True)
    all_rows = []
    with requests.Session() as session:
        for row in stations.itertuples(index=False):
            params = {
                "latitude": float(row.latitude), "longitude": float(row.longitude),
                "start_date": START, "end_date": END,
                "daily": ",".join(VARIABLES), "timezone": "Asia/Jakarta",
                "models": "era5",
            }
            response_path = WEATHER_RAW / f"{row.station}.json"
            if response_path.exists():
                payload = json.loads(response_path.read_text(encoding="utf-8"))
            else:
                for attempt in range(5):
                    response = session.get(API, params=params, timeout=120)
                    if response.status_code == 429:
                        retry_after = response.headers.get("Retry-After", "60")
                        try:
                            wait_seconds = float(retry_after)
                        except ValueError:
                            retry_at = parsedate_to_datetime(retry_after).astimezone(timezone.utc)
                            wait_seconds = max(1.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
                        if attempt == 4:
                            response.raise_for_status()
                        time.sleep(max(wait_seconds, 1.0))
                        continue
                    response.raise_for_status()
                    payload = response.json()
                    response_path.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                    break
                else:
                    raise RuntimeError(f"Tidak berhasil mengunduh data cuaca untuk {row.station}")
            daily = payload.get("daily")
            if not daily or "time" not in daily:
                raise ValueError(f"Respons cuaca untuk {row.station} tidak memiliki data daily")
            frame = pd.DataFrame(daily).rename(columns={"time": "date"})
            frame["station"] = str(row.station).strip()
            all_rows.append(frame)
            time.sleep(2.0)

    weather = pd.concat(all_rows, ignore_index=True)
    weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
    weather.to_parquet(WEATHER_RAW / "open_meteo_daily.parquet", index=False)
    print(f"Saved {len(weather):,} station-days to {WEATHER_RAW / 'open_meteo_daily.parquet'}")


if __name__ == "__main__":
    main()
