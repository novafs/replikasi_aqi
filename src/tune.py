"""Tune compact model grids on the frozen temporal validation split only."""
import json
from itertools import product

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.pipeline import Pipeline

from common import MODELS, PROCESSED, TABLES
from features import make_features
from train import SEED, make_preprocessor, save_model


def candidates(target):
    if target == "category":
        for c in (0.01, 0.1, 1.0, 10.0):
            yield "logreg", {"C": c}, LogisticRegression(
                C=c, max_iter=2000, class_weight="balanced"
            )
        for leaf, depth in product((1, 2, 4), (None, 12)):
            yield "rf", {"min_samples_leaf": leaf, "max_depth": depth}, RandomForestClassifier(
                n_estimators=300, min_samples_leaf=leaf, max_depth=depth,
                class_weight="balanced_subsample", n_jobs=-1, random_state=SEED,
            )
    else:
        for alpha in (0.1, 1.0, 10.0, 100.0, 1000.0):
            yield "ridge", {"alpha": alpha}, Ridge(alpha=alpha)
        for leaf, depth in product((1, 2, 4), (None, 12)):
            yield "rf", {"min_samples_leaf": leaf, "max_depth": depth}, RandomForestRegressor(
                n_estimators=300, min_samples_leaf=leaf, max_depth=depth,
                n_jobs=-1, random_state=SEED,
            )


def main():
    all_scores=[]
    for weather in (False, True):
        suffix="_weather" if weather else ""
        frame=pd.read_parquet(PROCESSED/f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target=make_features(
            frame, forecast=True, with_weather=weather, engineered=False
        )
        dates=pd.to_datetime(frame.date)
        target_dates=pd.to_datetime(frame.target_date)
        calendar=sorted(dates.dropna().unique())
        train_end=calendar[int(len(calendar)*0.70)]
        valid_end=calendar[int(len(calendar)*0.85)]
        for target_name,target in (("category",category_target),("max",max_target)):
            keep=target.notna()
            X=features.loc[keep].copy(); y=target.loc[keep].copy()
            anchor=dates.loc[keep]; label_date=target_dates.loc[keep]
            train_idx=X.index[(anchor<train_end)&(label_date<train_end)]
            valid_idx=X.index[(anchor>=train_end)&(anchor<valid_end)&(label_date<valid_end)]
            pretest_idx=X.index[(anchor<valid_end)&(label_date<valid_end)]
            X=X.drop(columns=X.loc[train_idx].columns[X.loc[train_idx].isna().all()])
            prep=make_preprocessor(X)
            if target_name=="category":
                labels=sorted(y.astype(str).unique())
                mapping={label:i for i,label in enumerate(labels)}
                y_encoded=y.astype(str).map(mapping)
                scorer=lambda truth,pred:f1_score(
                    truth,pred,labels=range(len(labels)),average="macro",zero_division=0
                )
            else:
                labels=None; y_encoded=y
                scorer=lambda truth,pred:-mean_absolute_error(truth,pred)
            best=None
            for model_name,params,estimator in candidates(target_name):
                pipeline=Pipeline([("preprocess",prep),("model",estimator)])
                pipeline.fit(X.loc[train_idx],y_encoded.loc[train_idx])
                pred=pipeline.predict(X.loc[valid_idx])
                score=float(scorer(y_encoded.loc[valid_idx],pred))
                row={"weather":weather,"target":target_name,"model":model_name,
                     "params":json.dumps(params,sort_keys=True),
                     "validation_macro_f1" if target_name=="category" else "negative_validation_mae":score}
                all_scores.append(row)
                if best is None or score>best["score"]:
                    best={"name":model_name,"params":params,"estimator":estimator,"score":score}
            final=Pipeline([("preprocess",prep),("model",best["estimator"])])
            final.fit(X.loc[pretest_idx],y_encoded.loc[pretest_idx])
            tag=f"forecast_{target_name}_{'weather' if weather else 'no_weather'}_base_tuned_{best['name']}"
            save_model(final,tag,{
                "mode":"forecast","target":target_name,"weather":weather,
                "engineered":False,"selected":False,"seed":SEED,
                "selected_model":f"tuned_{best['name']}","model":f"tuned_{best['name']}",
                "tuned_params":best["params"],"validation_score":best["score"],
                "category_labels":labels,"feature_columns":list(X.columns),
                "train_end_exclusive":pd.Timestamp(train_end).date().isoformat(),
                "validation_start":pd.Timestamp(train_end).date().isoformat(),
                "test_start":pd.Timestamp(valid_end).date().isoformat(),
            })
            print(f"weather={weather} target={target_name} selected={best['name']} params={best['params']} score={best['score']:.4f} tag={tag}")
    score_frame=pd.DataFrame(all_scores)
    score_frame.to_csv(TABLES/"temporal_tuning_validation.csv",index=False)


if __name__=="__main__":
    main()
