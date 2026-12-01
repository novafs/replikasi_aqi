"""Create grouped metrics and residuals for the validation-selected final models."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
from joblib import load
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error

from common import FIGURES, MODELS, PROCESSED, TABLES
from features import make_features

FINAL_MODELS = [
    "forecast_category_no_weather_base_tuned_logreg",
    "forecast_category_weather_base_tuned_logreg",
    "forecast_max_no_weather_base_tuned_ridge",
    "forecast_max_weather_base_tuned_ridge",
]
CATEGORY_LABELS = ["BAIK", "SEDANG", "TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]


def main():
    category_details = []
    max_details = []
    for tag in FINAL_MODELS:
        metadata = json.loads((MODELS / f"{tag}.json").read_text(encoding="utf-8"))
        suffix = "_weather" if metadata["weather"] else ""
        frame = pd.read_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target = make_features(
            frame, forecast=True, with_weather=metadata["weather"], engineered=False
        )
        features = features.reindex(columns=metadata["feature_columns"])
        target = category_target if metadata["target"] == "category" else max_target
        valid = target.notna()
        features = features.loc[valid]
        target = target.loc[valid]
        test_mask = pd.to_datetime(frame.loc[valid, "date"]) >= pd.Timestamp(metadata["test_start"])
        X_test = features.loc[test_mask]
        y_test = target.loc[test_mask]
        rows = frame.loc[X_test.index, ["station", "date", "target_date", "category", "target_category", "max", "target_max"]].copy()
        model = load(MODELS / f"{tag}.joblib")
        prediction = model.predict(X_test)
        if metadata["target"] == "category":
            labels = metadata.get("category_labels") or CATEGORY_LABELS
            reverse = {i: label for i, label in enumerate(labels)}
            rows["actual_category"] = y_test.astype(str).to_numpy()
            rows["predicted_category"] = pd.Series(prediction, index=rows.index).map(reverse).to_numpy()
            rows["correct"] = rows.actual_category == rows.predicted_category
            rows["model"] = tag
            rows["weather"] = metadata["weather"]
            category_details.append(rows[["model", "weather", "station", "date", "target_date", "actual_category", "predicted_category", "correct"]])
        else:
            rows["actual_max"] = pd.to_numeric(y_test).to_numpy()
            rows["predicted_max"] = pd.to_numeric(prediction)
            rows["residual"] = rows.actual_max - rows.predicted_max
            rows["absolute_error"] = rows.residual.abs()
            rows["model"] = tag
            rows["weather"] = metadata["weather"]
            max_details.append(rows[["model", "weather", "station", "date", "target_date", "actual_max", "predicted_max", "residual", "absolute_error"]])

    category = pd.concat(category_details, ignore_index=True)
    regression = pd.concat(max_details, ignore_index=True)
    category.to_csv(TABLES / "test_category_predictions.csv", index=False)
    regression.to_csv(TABLES / "test_max_predictions_residuals.csv", index=False)

    station_rows = []
    month_rows = []
    for data, group_col, result in ((category, "station", "category"),
                                    (category.assign(month=pd.to_datetime(category.target_date).dt.to_period("M").astype(str)), "month", "category")):
        for (model, weather, group), subset in data.groupby(["model", "weather", group_col], dropna=False):
            station_rows.append({
                "target": result, "model": model, "weather": weather, "group_type": group_col,
                "group": str(group), "n": len(subset),
                "accuracy": accuracy_score(subset.actual_category, subset.predicted_category),
                "macro_f1": f1_score(subset.actual_category, subset.predicted_category,
                                      labels=CATEGORY_LABELS, average="macro", zero_division=0),
            })
    for group_col, source in (("station", regression),
                              ("month", regression.assign(month=pd.to_datetime(regression.target_date).dt.to_period("M").astype(str)))):
        for (model, weather, group), subset in source.groupby(["model", "weather", group_col], dropna=False):
            station_rows.append({
                "target": "max", "model": model, "weather": weather, "group_type": group_col,
                "group": str(group), "n": len(subset),
                "mae": mean_absolute_error(subset.actual_max, subset.predicted_max),
                "rmse": mean_squared_error(subset.actual_max, subset.predicted_max) ** 0.5,
                "mean_residual": subset.residual.mean(),
            })
    grouped = pd.DataFrame(station_rows)
    grouped.to_csv(TABLES / "test_metrics_by_station_month.csv", index=False)

    category[category.actual_category.isin(["SANGAT TIDAK SEHAT", "BERBAHAYA"])].to_csv(
        TABLES / "test_high_risk_category_errors.csv", index=False
    )
    high_pollution = regression[regression.actual_max >= 201].copy()
    high_pollution.to_csv(TABLES / "test_high_pollution_max_errors.csv", index=False)
    counts = {
        "test_rows_category": len(category),
        "test_actual_very_unhealthy_or_hazardous": int(category.actual_category.isin(["SANGAT TIDAK SEHAT", "BERBAHAYA"]).sum()),
        "test_rows_max": len(regression),
        "test_max_at_least_201": int((regression.actual_max >= 201).sum()),
        "test_max_at_least_301": int((regression.actual_max >= 301).sum()),
    }
    (TABLES / "test_error_analysis_counts.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")

    for (model, weather), subset in regression.groupby(["model", "weather"]):
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.axhline(0, color="black", linewidth=1)
        ax.scatter(pd.to_datetime(subset.target_date), subset.residual, alpha=0.65)
        ax.set_title(f"Residual max t+1 — {'weather' if weather else 'no weather'}")
        ax.set_xlabel("Tanggal target")
        ax.set_ylabel("Aktual − prediksi max ISPU")
        fig.tight_layout()
        fig.savefig(FIGURES / f"{model}_residuals_by_time.png", dpi=180)
        plt.close(fig)
    print(json.dumps(counts, indent=2))
    print(f"Saved grouped metrics: {TABLES / 'test_metrics_by_station_month.csv'}")


if __name__ == "__main__":
    main()
