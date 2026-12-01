import pandas as pd

from common import POLLUTANTS, TABLES, read_jakarta_files


def main():
    data = read_jakarta_files()
    summary = pd.DataFrame({
        "column": data.columns,
        "dtype": [str(data[column].dtype) for column in data.columns],
        "missing": [int(data[column].isna().sum()) for column in data.columns],
        "missing_pct": [float(data[column].isna().mean() * 100) for column in data.columns],
        "n_unique": [int(data[column].nunique(dropna=True)) for column in data.columns],
    })
    summary.to_csv(TABLES / "raw_schema_audit.csv", index=False)

    station = data.groupby("station").agg(
        rows=("date", "size"), first_date=("date", "min"), last_date=("date", "max"),
        unique_dates=("date", "nunique"),
    ).reset_index()
    station["duplicate_station_dates"] = data.groupby("station")["date"].apply(
        lambda values: int(values.duplicated().sum())
    ).to_numpy()
    station.to_csv(TABLES / "station_coverage.csv", index=False)

    data["year"] = data["date"].dt.year
    aggregations = {
        "rows": ("date", "size"),
        "stations": ("station", "nunique"),
        "category_missing": ("category", lambda values: int(values.isna().sum())),
    }
    if "pm25" in data:
        aggregations["pm25_available"] = ("pm25", lambda values: int(values.notna().sum()))
    for column in POLLUTANTS + ["max"]:
        if column in data:
            aggregations[f"{column}_missing"] = (column, lambda values: int(values.isna().sum()))
    data.groupby("year").agg(**aggregations).reset_index().to_csv(
        TABLES / "yearly_coverage.csv", index=False
    )

    numeric_columns = [column for column in POLLUTANTS + ["max"] if column in data]
    value_rows = []
    for column in numeric_columns:
        values = pd.to_numeric(data[column], errors="coerce")
        value_rows.append({
            "column": column,
            "n_valid": int(values.notna().sum()),
            "missing": int(values.isna().sum()),
            "minimum": values.min(),
            "q01": values.quantile(0.01),
            "median": values.median(),
            "q99": values.quantile(0.99),
            "maximum": values.max(),
            "negative_count": int((values < 0).sum()),
            "zero_count": int((values == 0).sum()),
        })
    pd.DataFrame(value_rows).to_csv(TABLES / "raw_value_audit.csv", index=False)

    pollutant_columns = [column for column in POLLUTANTS if column in data]
    computed_max = data[pollutant_columns].max(axis=1, skipna=True)
    comparable = data["max"].notna() & computed_max.notna()
    mismatch = comparable & data["max"].ne(computed_max)
    max_audit = data.loc[mismatch, ["date", "station"] + pollutant_columns + ["max", "critical", "category"]].copy()
    max_audit.insert(2, "available_pollutant_max", computed_max.loc[mismatch].to_numpy())
    max_audit["difference"] = max_audit["max"] - max_audit["available_pollutant_max"]
    max_audit.to_csv(TABLES / "max_consistency_audit.csv", index=False)
    critical = data["critical"] if "critical" in data else pd.Series(pd.NA, index=data.index)
    pd.DataFrame([{
        "rows_with_comparable_max": int(comparable.sum()),
        "rows_equal_to_available_pollutant_max": int((comparable & data["max"].eq(computed_max)).sum()),
        "rows_different_from_available_pollutant_max": int(mismatch.sum()),
        "rows_critical_pm25_but_pm25_missing": int(
            (critical.astype("string").str.upper().eq("PM25") & data["pm25"].isna()).sum()
        ) if "pm25" in data else 0,
    }]).to_csv(TABLES / "max_consistency_summary.csv", index=False)

    gap_rows = []
    for station, group in data.groupby("station"):
        intervals = group.sort_values("date")["date"].diff().dt.days.dropna()
        long_gaps = intervals[intervals > 1]
        gap_rows.append({
            "station": station,
            "observed_rows": len(group),
            "gap_intervals": int(len(long_gaps)),
            "missing_calendar_days_between_observations": int((long_gaps - 1).sum()),
            "largest_gap_days": int(intervals.max()) if not intervals.empty else 0,
        })
    pd.DataFrame(gap_rows).to_csv(TABLES / "calendar_gap_audit.csv", index=False)

    duplicates = data[data.duplicated(["station", "date"], keep=False)]
    duplicates.to_csv(TABLES / "duplicate_station_dates.csv", index=False)
    print(f"Rows: {len(data):,}")
    print(f"Date range: {data.date.min().date()} to {data.date.max().date()}")
    print(f"Stations: {data.station.nunique()}")
    print(f"Duplicated station-days: {len(duplicates):,}")
    print(f"Max/subindex mismatches: {int(mismatch.sum()):,}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
