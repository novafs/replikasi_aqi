import pandas as pd

from common import PROCESSED, RAW, TABLES, read_jakarta_files


def main():
    air = read_jakarta_files()
    weather_path = RAW / "open_meteo" / "open_meteo_daily.parquet"
    if not weather_path.exists():
        raise FileNotFoundError(f"Jalankan src/download_weather.py terlebih dahulu: {weather_path}")
    weather = pd.read_parquet(weather_path)
    weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
    weather["station"] = weather["station"].astype("string").str.strip()
    merged = air.merge(
        weather, on=["station", "date"], how="left", validate="one_to_one"
    )
    merged.to_parquet(PROCESSED / "jakarta_with_weather.parquet", index=False)
    coverage = merged.groupby("station").agg(
        rows=("date", "size"), weather_rows=("temperature_2m_mean", "count")
    ).reset_index()
    coverage["weather_match_pct"] = 100 * coverage["weather_rows"] / coverage["rows"]
    if coverage["weather_rows"].sum() == 0:
        raise ValueError("Tidak ada nama stasiun yang cocok; pastikan station pada configs/stations.csv sama persis dengan data ISPU")
    coverage.to_csv(TABLES / "weather_merge_coverage.csv", index=False)
    print(coverage.to_string(index=False))


if __name__ == "__main__":
    main()
