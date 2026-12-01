import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from joblib import load
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, f1_score,
    mean_absolute_error, mean_squared_error, r2_score,
)

from common import FIGURES, MODELS, PROCESSED, TABLES
from features import make_features


def persistence_baseline(test_rows, target, category_labels=None):
    if target == "category":
        valid = test_rows["target_category"].notna() & test_rows["category"].notna()
        y = test_rows.loc[valid, "target_category"].astype(str)
        prediction = test_rows.loc[valid, "category"].astype(str)
        return {
            "n": int(valid.sum()),
            "macro_f1": f1_score(
                y, prediction, labels=category_labels, average="macro", zero_division=0
            ),
        }
    valid = test_rows["target_max"].notna() & test_rows["max"].notna()
    y = pd.to_numeric(test_rows.loc[valid, "target_max"])
    prediction = pd.to_numeric(test_rows.loc[valid, "max"])
    return {
        "n": int(valid.sum()),
        "mae": mean_absolute_error(y, prediction),
        "rmse": mean_squared_error(y, prediction) ** 0.5,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Nama artefak model tanpa ekstensi")
    args = parser.parse_args()
    metadata = json.loads((MODELS / f"{args.model}.json").read_text(encoding="utf-8"))
    suffix = "_weather" if metadata["weather"] else ""
    stem = "jakarta_same_day" if metadata["mode"] == "same_day" else "jakarta_forecast_pairs"
    frame = pd.read_parquet(PROCESSED / f"{stem}{suffix}.parquet")
    features, category_target, max_target = make_features(
        frame, forecast=metadata["mode"] == "forecast",
        with_weather=metadata["weather"], engineered=metadata["engineered"],
    )
    features = features.reindex(columns=metadata["feature_columns"])
    target = category_target if metadata["target"] == "category" else max_target
    valid = target.notna()
    features, target = features.loc[valid], target.loc[valid]

    if metadata["mode"] == "same_day":
        test_mask = features.index.isin(metadata["test_row_indices"])
    else:
        anchor_dates = frame.loc[valid, "date"]
        test_mask = anchor_dates >= pd.Timestamp(metadata["test_start"])
    test_features = features.loc[test_mask]
    test_target = target.loc[test_mask]
    test_rows = frame.loc[test_features.index].copy()
    if test_features.empty:
        raise ValueError("Subset test kosong; periksa split yang tersimpan pada model")

    baseline = None
    if metadata["mode"] == "forecast":
        baseline = persistence_baseline(
            test_rows, metadata["target"], metadata.get("category_labels")
        )
        (TABLES / f"{args.model}_persistence_baseline.json").write_text(
            json.dumps(baseline, indent=2), encoding="utf-8"
        )

    model = load(MODELS / f"{args.model}.joblib")
    prediction = model.predict(test_features)
    if metadata["target"] == "category":
        labels = metadata["category_labels"]
        label_to_id = {label: index for index, label in enumerate(labels)}
        actual_ids = test_target.astype(str).map(label_to_id)
        report = classification_report(
            actual_ids, prediction, labels=range(len(labels)), target_names=labels,
            output_dict=True, zero_division=0,
        )
        pd.DataFrame(report).T.to_csv(TABLES / f"{args.model}_test_classification.csv")
        matrix = confusion_matrix(actual_ids, prediction, labels=range(len(labels)))
        plt.figure(figsize=(8, 6))
        sns.heatmap(matrix, annot=True, fmt="d", xticklabels=labels, yticklabels=labels, cmap="Blues")
        plt.xlabel("Prediksi")
        plt.ylabel("Aktual")
        plt.tight_layout()
        plt.savefig(FIGURES / f"{args.model}_confusion_matrix.png", dpi=180)
        plt.close()
        result = {
            "n_test": int(len(test_target)),
            "accuracy": accuracy_score(actual_ids, prediction),
            "macro_f1": f1_score(actual_ids, prediction, labels=range(len(labels)), average="macro", zero_division=0),
            "persistence_baseline": baseline,
        }
    else:
        result = {
            "n_test": int(len(test_target)),
            "mae": mean_absolute_error(test_target, prediction),
            "rmse": mean_squared_error(test_target, prediction) ** 0.5,
            "r2": r2_score(test_target, prediction),
            "persistence_baseline": baseline,
        }
        pd.DataFrame([result]).to_csv(TABLES / f"{args.model}_test_regression.csv", index=False)
        plt.figure(figsize=(7, 6))
        plt.scatter(test_target, prediction, alpha=0.35)
        plt.xlabel("Aktual max ISPU")
        plt.ylabel("Prediksi max ISPU")
        plt.tight_layout()
        plt.savefig(FIGURES / f"{args.model}_actual_vs_predicted.png", dpi=180)
        plt.close()
    print(result)


if __name__ == "__main__":
    main()
