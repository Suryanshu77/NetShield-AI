"""Reproducible ML evaluation on a dataset CSV."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from services.dataset_service import LABEL_ALIASES, PROTO_ALIASES, _norm, _pick
from services.ml_service import _load_df, _feature_columns, _add_protocol_code, _binary_labels


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="sample_flows.csv")
    parser.add_argument("--max-rows", type=int, default=2000)
    args = parser.parse_args()

    path = Path("storage/datasets") / args.file
    if not path.exists():
        raise SystemExit(f"Dataset not found: {path}")

    df = _load_df(path, args.max_rows)
    features, proto_col, label_col = _feature_columns(df)
    df = _add_protocol_code(df, proto_col, features)
    X = df.reindex(columns=features, fill_value=0).fillna(0).astype(float)
    y = df[label_col].astype(str) if label_col else None
    if y is None:
        raise SystemExit("No label column found")

    y_bin = _binary_labels(df[label_col])
    Xtr, Xte, ytr, yte, ytr_bin, yte_bin = train_test_split(
        X, y, y_bin, test_size=0.2, random_state=42, stratify=y_bin
    )

    clf = RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced", n_jobs=1)
    clf.fit(Xtr, ytr)
    pred = clf.predict(Xte)
    pred_bin = np.where(np.isin(pred, ["BENIGN", "0", "normal", "benign"]), 0, 1)

    cm = confusion_matrix(yte_bin, pred_bin)
    tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 0)

    report = {
        "rows": len(df),
        "features": features,
        "binary": {
            "accuracy": round(float(accuracy_score(yte_bin, pred_bin)), 4),
            "precision": round(float(precision_score(yte_bin, pred_bin, zero_division=0)), 4),
            "recall": round(float(recall_score(yte_bin, pred_bin, zero_division=0)), 4),
            "f1": round(float(f1_score(yte_bin, pred_bin, zero_division=0)), 4),
            "confusion_matrix": cm.tolist(),
            "FPR": round(fp / (fp + tn), 4) if (fp + tn) else 0.0,
            "TP": int(tp), "FP": int(fp), "TN": int(tn), "FN": int(fn),
        },
        "multiclass_accuracy": round(float(accuracy_score(yte, pred)), 4),
        "classification_report": classification_report(yte, pred, zero_division=0, output_dict=True),
        "feature_importances": dict(sorted(zip(features, clf.feature_importances_), key=lambda x: -x[1])),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
