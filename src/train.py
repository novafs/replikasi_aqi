import argparse
import json

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.feature_selection import mutual_info_classif, mutual_info_regression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from common import MODELS, PROCESSED, TABLES
from features import make_features

SEED = 42


def make_preprocessor(features):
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


def classification_models(preprocessor, n_classes):
    base_estimators = [
        ("logreg", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ("rf", RandomForestClassifier(
            n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
            n_jobs=-1, random_state=SEED,
        )),
        ("xgb", XGBClassifier(
            n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.85,
            colsample_bytree=0.85, objective="multi:softprob", num_class=n_classes,
            eval_metric="mlogloss", n_jobs=-1, random_state=SEED,
        )),
        ("cat", CatBoostClassifier(
            iterations=400, depth=6, learning_rate=0.05, loss_function="MultiClass",
            verbose=False, random_seed=SEED,
        )),
    ]
    models = {
        "majority": Pipeline([
            ("preprocess", preprocessor),
            ("model", DummyClassifier(strategy="prior")),
        ])
    }
    for name, estimator in base_estimators:
        models[name] = Pipeline([("preprocess", preprocessor), ("model", estimator)])
    voting = VotingClassifier(estimators=base_estimators[1:], voting="soft", n_jobs=-1)
    models["soft_vote"] = Pipeline([("preprocess", preprocessor), ("model", voting)])
    return models


def regression_models(preprocessor):
    estimators = {
        "mean_baseline": DummyRegressor(strategy="mean"),
        "ridge": Ridge(),
        "rf": RandomForestRegressor(
            n_estimators=400, min_samples_leaf=2, n_jobs=-1, random_state=SEED,
        ),
    }
    return {
        name: Pipeline([("preprocess", preprocessor), ("model", estimator)])
        for name, estimator in estimators.items()
    }



def select_features(train_features, train_target, target_kind, labels=None):
    """Rank numeric columns using train-only mutual information and Pearson association."""
    numeric = list(train_features.select_dtypes(include=["number"]).columns)
    categorical = [column for column in train_features.columns if column not in numeric]
    if len(numeric) < 2:
        return list(train_features.columns), pd.DataFrame()

    numeric_train = train_features[numeric].replace([np.inf, -np.inf], np.nan).copy()
    medians = numeric_train.median()
    numeric_train = numeric_train.fillna(medians).fillna(0.0)
    if target_kind == "category":
        encoded = pd.to_numeric(train_target)
        classes = sorted(encoded.unique())
        mi = mutual_info_classif(numeric_train, encoded, random_state=SEED)
        pearson = []
        for column in numeric:
            associations = []
            for label in classes:
                binary = encoded.eq(label).astype(int)
                value = numeric_train[column].corr(binary)
                if pd.notna(value):
                    associations.append(abs(float(value)))
            pearson.append(max(associations, default=0.0))
    else:
        y = pd.to_numeric(train_target)
        mi = mutual_info_regression(numeric_train, y, random_state=SEED)
        pearson = [abs(float(numeric_train[column].corr(y))) if pd.notna(numeric_train[column].corr(y)) else 0.0 for column in numeric]

    scores = pd.DataFrame({"feature": numeric, "mutual_information": mi, "pearson_abs": pearson})
    count = min(max(5, int(np.ceil(np.sqrt(len(numeric))))), len(numeric))
    mi_top = set(scores.nlargest(count, "mutual_information")["feature"])
    pearson_top = set(scores.nlargest(count, "pearson_abs")["feature"])
    chosen_numeric = mi_top | pearson_top
    chosen = [column for column in train_features.columns if column in chosen_numeric or column in categorical]
    scores["selected"] = scores["feature"].isin(chosen_numeric)
    return chosen, scores


def save_model(estimator, tag, metadata):
    dump(estimator, MODELS / f"{tag}.joblib")
    (MODELS / f"{tag}.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["same_day", "forecast"], required=True)
    parser.add_argument("--target", choices=["category", "max"], default="category")
    parser.add_argument("--weather", action="store_true")
    parser.add_argument("--engineered", action="store_true")
    parser.add_argument("--selected", action="store_true", help="Seleksi fitur dari train saja dengan mutual information dan Pearson")
    args = parser.parse_args()
    if args.mode == "same_day" and args.target != "category":
        raise ValueError("E0 hanya menguji klasifikasi category hari-sama")

    variant = "_weather" if args.weather else ""
    stem = "jakarta_same_day" if args.mode == "same_day" else "jakarta_forecast_pairs"
    frame = pd.read_parquet(PROCESSED / f"{stem}{variant}.parquet")
    features, category_target, max_target = make_features(
        frame, forecast=args.mode == "forecast", with_weather=args.weather,
        engineered=args.engineered,
    )
    target = category_target if args.target == "category" else max_target
    if target is None:
        raise ValueError(f"Kolom target {args.target} tidak ditemukan")
    keep = target.notna()
    features = features.loc[keep].copy()
    target = target.loc[keep].copy()
    dates = frame.loc[keep, "date"]

    if args.mode == "same_day":
        counts = target.value_counts()
        rare_labels = counts[counts < 2].index
        rare_index = target.index[target.isin(rare_labels)]
        splittable_index = target.index[~target.isin(rare_labels)]
        train_pool, test_index = train_test_split(
            splittable_index, test_size=0.2, random_state=SEED,
            stratify=target.loc[splittable_index],
        )
        fit_index = pd.Index(list(train_pool) + list(rare_index))
        validation_index = None
        test_start = None
    else:
        target_dates = pd.to_datetime(frame.loc[keep, "target_date"])
        calendar = sorted(pd.to_datetime(frame["date"].dropna().unique()))
        if len(calendar) < 10:
            raise ValueError("Rentang kalender terlalu pendek untuk split temporal 70/15/15")
        train_end = calendar[int(len(calendar) * 0.70)]
        valid_end = calendar[int(len(calendar) * 0.85)]
        fit_index = features.index[(dates < train_end) & (target_dates < train_end)]
        validation_index = features.index[
            (dates >= train_end) & (dates < valid_end) & (target_dates < valid_end)
        ]
        test_index = features.index[dates >= valid_end]
        test_start = pd.Timestamp(valid_end).date().isoformat()
        if fit_index.empty or validation_index.empty or test_index.empty:
            raise ValueError("Salah satu split kosong; tinjau rentang tanggal dan target")

    all_missing_in_train = features.loc[fit_index].isna().all(axis=0)
    features = features.drop(columns=all_missing_in_train[all_missing_in_train].index)
    if args.target == "category":
        labels = sorted(target.astype(str).unique())
        if len(labels) < 2:
            raise ValueError("Target kategori memiliki kurang dari dua kelas")
        encoded_target = target.astype(str).map({label: index for index, label in enumerate(labels)})
    else:
        labels = None
        encoded_target = target

    selection_scores = pd.DataFrame()
    if args.selected:
        chosen, selection_scores = select_features(
            features.loc[fit_index], encoded_target.loc[fit_index], args.target, labels
        )
        features = features[chosen]
        if not selection_scores.empty:
            selection_name = (
                f"{args.mode}_{args.target}_{'weather' if args.weather else 'no_weather'}_"
                f"{'engineered' if args.engineered else 'base'}_feature_selection.csv"
            )
            selection_scores.to_csv(TABLES / selection_name, index=False)
    preprocessor = make_preprocessor(features)
    candidates = (
        classification_models(preprocessor, len(labels))
        if args.target == "category" else regression_models(preprocessor)
    )

    scores = []
    if args.mode == "same_day":
        # E0 menguji model yang ditetapkan, tanpa memakai holdout untuk memilihnya.
        for name, estimator in candidates.items():
            estimator.fit(features.loc[fit_index], encoded_target.loc[fit_index])
            tag = (
                f"same_day_category_{'weather' if args.weather else 'no_weather'}_"
                f"{'engineered' if args.engineered else 'base'}_"
                f"{'selected_' if args.selected else ''}{name}"
            )
            metadata = {
                "mode": args.mode, "target": args.target, "weather": args.weather,
                "engineered": args.engineered, "selected": args.selected,
                "seed": SEED, "selected_model": name,
                "category_labels": labels, "feature_columns": list(features.columns),
                "test_row_indices": [int(index) for index in test_index],
            }
            save_model(estimator, tag, metadata)
        print(f"Saved {len(candidates)} E0 classifiers; holdout indices recorded")
        return

    best_name = None
    best_score = float("-inf")
    for name, estimator in candidates.items():
        train_y = encoded_target.loc[fit_index]
        valid_y = encoded_target.loc[validation_index]
        estimator.fit(features.loc[fit_index], train_y)
        prediction = estimator.predict(features.loc[validation_index])
        if args.target == "category":
            score = f1_score(valid_y, prediction, labels=range(len(labels)), average="macro", zero_division=0)
            metric_name = "validation_macro_f1"
        else:
            score = -mean_absolute_error(valid_y, prediction)
            metric_name = "negative_validation_mae"
        scores.append({"model": name, metric_name: float(score)})
        if score > best_score:
            best_name, best_score = name, float(score)

    pretest_index = features.index[(dates < valid_end) & (target_dates < valid_end)]
    variant = (
        f"forecast_{args.target}_{'weather' if args.weather else 'no_weather'}_"
        f"{'engineered' if args.engineered else 'base'}_"
        f"{'selected_' if args.selected else ''}"
    )
    for name, estimator in candidates.items():
        estimator.fit(features.loc[pretest_index], encoded_target.loc[pretest_index])
        tag = f"{variant}{name}"
        metadata = {
            "mode": args.mode, "target": args.target, "weather": args.weather,
            "engineered": args.engineered, "selected": args.selected,
            "seed": SEED, "selected_model": best_name, "model": name,
            "validation_score": best_score, "category_labels": labels,
            "feature_columns": list(features.columns),
            "train_end_exclusive": pd.Timestamp(train_end).date().isoformat(),
            "validation_start": pd.Timestamp(train_end).date().isoformat(),
            "test_start": test_start,
        }
        save_model(estimator, tag, metadata)
    pd.DataFrame(scores).to_csv(TABLES / f"{variant}validation_models.csv", index=False)
    selected_tag = f"{variant}{best_name}"
    print(
        f"Selected {best_name}; validation score={best_score:.4f}; "
        f"saved {len(candidates)} candidates under {variant}"
    )


if __name__ == "__main__":
    main()
