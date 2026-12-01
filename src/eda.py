import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import FIGURES, POLLUTANTS, PROCESSED, TABLES


def main():
    path = PROCESSED / "jakarta_same_day.parquet"
    if not path.exists():
        raise FileNotFoundError("Jalankan src/prepare_data.py terlebih dahulu")
    data = pd.read_parquet(path)
    data["year"] = data["date"].dt.year
    data.groupby(["year", "category"], dropna=False).size().rename("rows").reset_index().to_csv(
        TABLES / "category_by_year.csv", index=False
    )
    data.groupby("station").agg(
        rows=("date", "size"), first_date=("date", "min"), last_date=("date", "max"),
        category_missing=("category", lambda values: int(values.isna().sum())),
    ).to_csv(TABLES / "eda_by_station.csv")

    labeled = data.dropna(subset=["category"])
    plt.figure(figsize=(9, 5))
    sns.countplot(data=labeled, x="category", order=sorted(labeled["category"].unique()))
    plt.title("Distribusi kategori ISPU hari yang sama")
    plt.xlabel("Kategori ISPU")
    plt.ylabel("Jumlah baris")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(FIGURES / "category_distribution.png", dpi=180)
    plt.close()

    columns = [column for column in POLLUTANTS + ["max"] if column in data]
    monthly = data.groupby(data["date"].dt.to_period("M"))[columns].mean(numeric_only=True)
    ax = monthly.plot(figsize=(12, 6))
    ax.set_title("Rata-rata subindeks ISPU per bulan")
    ax.set_xlabel("Bulan")
    ax.set_ylabel("Subindeks ISPU (unit sesuai dokumentasi)")
    plt.tight_layout()
    plt.savefig(FIGURES / "monthly_subindices.png", dpi=180)
    plt.close()

    missing = data[columns].isna().mean().rename("missing_fraction").rename_axis("feature").reset_index()
    missing.to_csv(TABLES / "pollutant_missingness.csv", index=False)
    print(f"Rows: {len(data):,}; stations: {data.station.nunique()}")
    print(f"Date range: {data.date.min().date()} to {data.date.max().date()}")


if __name__ == "__main__":
    main()
