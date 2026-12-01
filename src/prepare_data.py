import pandas as pd

from common import PROCESSED, RAW, TABLES, read_jakarta_files


def build_variants(air):
    variants = [("base", air)]
    weather_path = RAW / "open_meteo" / "open_meteo_daily.parquet"
    if weather_path.exists():
        weather = pd.read_parquet(weather_path)
        weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
        weather["station"] = weather["station"].astype("string").str.strip()
        merged = air.merge(weather, on=["station", "date"], how="left", validate="one_to_one")
        variants.append(("weather", merged))
    return variants


def make_targets(data):
    duplicate_mask = data.duplicated(["station", "date"], keep=False)
    if duplicate_mask.any():
        raise ValueError(
            "Ada beberapa baris per stasiun-tanggal. Audit duplikasi sebelum membentuk target. "
            "Tidak ada agregasi otomatis."
        )

    same = data.dropna(subset=["category"]).copy()
    same["target_category"] = same["category"]

    features = data.copy()
    features["target_date"] = features["date"] + pd.Timedelta(1, unit="D")
    targets = data[["station", "date", "category", "max"]].rename(columns={
        "date": "target_date", "category": "target_category", "max": "target_max",
    })
    forecast = features.merge(
        targets, on=["station", "target_date"], how="left", validate="one_to_one"
    )
    forecast["target_max"] = pd.to_numeric(forecast["target_max"], errors="coerce")
    return same, forecast


def main():
    air = read_jakarta_files()
    all_counts = []
    for variant, data in build_variants(air):
        same, forecast = make_targets(data)
        suffix = "_weather" if variant == "weather" else ""
        same.to_parquet(PROCESSED / f"jakarta_same_day{suffix}.parquet", index=False)
        forecast.to_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet", index=False)
        all_counts.extend([
            {"variant": variant, "stage": "raw", "rows": len(data)},
            {"variant": variant, "stage": "same_day_labeled", "rows": int(data["category"].notna().sum())},
            {"variant": variant, "stage": "forecast_category_labeled", "rows": int(forecast["target_category"].notna().sum())},
            {"variant": variant, "stage": "forecast_max_labeled", "rows": int(forecast["target_max"].notna().sum())},
        ])
    pd.DataFrame(all_counts).to_csv(TABLES / "cleaning_counts.csv", index=False)
    print(pd.DataFrame(all_counts).to_string(index=False))


if __name__ == "__main__":
    main()
