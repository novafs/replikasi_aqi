"""Expanding-window validation on pre-test years only."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

from common import PROCESSED, TABLES
from features import make_features
from train import SEED

FOLDS = [
    ("fold_2013_2015", "2013-01-01", "2015-01-01"),
    ("fold_2015_2017", "2015-01-01", "2017-01-01"),
    ("fold_2017_2019", "2017-01-01", "2019-01-01"),
]
LABELS = ["BAIK", "SEDANG", "TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]


def build_preprocessor(features):
    categorical = list(features.select_dtypes(include=["object", "string", "category"]).columns)
    numeric = [column for column in features.columns if column not in categorical]
    numeric_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    category_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipeline, numeric),
        ("categorical", category_pipeline, categorical),
    ])


def main():
    rows = []
    for weather in (False, True):
        suffix = "_weather" if weather else ""
        frame = pd.read_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target = make_features(
            frame, forecast=True, with_weather=weather, engineered=False
        )
        dates = pd.to_datetime(frame["date"])
        target_dates = pd.to_datetime(frame["target_date"])
        for target_name, target in (("category", category_target), ("max", max_target)):
            keep = target.notna()
            x = features.loc[keep].copy()
            y = target.loc[keep].copy()
            anchor = dates.loc[keep]
            label_date = target_dates.loc[keep]
            for fold, train_end, valid_end in FOLDS:
                train_end, valid_end = pd.Timestamp(train_end), pd.Timestamp(valid_end)
                train_idx = x.index[(anchor < train_end) & (label_date < train_end)]
                valid_idx = x.index[
                    (anchor >= train_end) & (anchor < valid_end) & (label_date < valid_end)
                ]
                if train_idx.empty or valid_idx.empty:
                    continue
                fold_x = x.drop(columns=x.loc[train_idx].columns[x.loc[train_idx].isna().all()])
                preprocessor = build_preprocessor(fold_x)
                if target_name == "category":
                    target_ids = y.astype(str).map({label: i for i, label in enumerate(LABELS)})
                    model = Pipeline([
                        ("preprocess", preprocessor),
                        ("model", LogisticRegression(max_iter=2000, class_weight="balanced")),
                    ])
                    model.fit(fold_x.loc[train_idx], target_ids.loc[train_idx])
                    predicted = model.predict(fold_x.loc[valid_idx])
                    truth = target_ids.loc[valid_idx]
                    score = f1_score(
                        truth, predicted, labels=range(len(LABELS)),
                        average="macro", zero_division=0,
                    )
                    valid_rows = frame.loc[valid_idx]
                    base_valid = valid_rows["target_category"].notna() & valid_rows["category"].notna()
                    persistence = f1_score(
                        valid_rows.loc[base_valid, "target_category"].astype(str),
                        valid_rows.loc[base_valid, "category"].astype(str),
                        labels=LABELS, average="macro", zero_division=0,
                    )
                    rows.append({
                        "weather": weather, "target": target_name, "fold": fold,
                        "train_end_exclusive": train_end.date().isoformat(),
                        "validation_end_exclusive": valid_end.date().isoformat(),
                        "model": "logreg", "n_train": len(train_idx), "n_validation": len(valid_idx),
                        "metric": "macro_f1", "score": score,
                        "persistence_score": persistence,
                    })
                else:
                    for name, estimator in (
                        ("ridge", Ridge()),
                        ("rf", RandomForestRegressor(
                            n_estimators=400, min_samples_leaf=2, n_jobs=-1, random_state=SEED
                        )),
                    ):
                        model = Pipeline([("preprocess", preprocessor), ("model", estimator)])
                        model.fit(fold_x.loc[train_idx], y.loc[train_idx])
                        predicted = model.predict(fold_x.loc[valid_idx])
                        truth = y.loc[valid_idx]
                        valid_rows = frame.loc[valid_idx]
                        baseline_mask = valid_rows["target_max"].notna() & valid_rows["max"].notna()
                        persistence = mean_absolute_error(
                            valid_rows.loc[baseline_mask, "target_max"],
                            valid_rows.loc[baseline_mask, "max"],
                        )
                        rows.append({
                            "weather": weather, "target": target_name, "fold": fold,
                            "train_end_exclusive": train_end.date().isoformat(),
                            "validation_end_exclusive": valid_end.date().isoformat(),
                            "model": name, "n_train": len(train_idx), "n_validation": len(valid_idx),
                            "metric": "mae", "score": mean_absolute_error(truth, predicted),
                            "rmse": mean_squared_error(truth, predicted) ** 0.5,
                            "persistence_score": persistence,
                        })
    output = pd.DataFrame(rows)
    output.to_csv(TABLES / "rolling_validation.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
