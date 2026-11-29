"""Machine learning service: training, prediction, anomaly detection and risk scoring."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.config import settings
from db.models_ml import Alert, MLModel, Prediction, TrainingRun
from schemas.ml import PredictionSummary
from services.dataset_service import LABEL_ALIASES, PROTO_ALIASES, _norm, _pick, _to_str

BENIGN_LABELS = {"0", "normal", "benign", "benign traffic", "-"}


def _resolve_path(file_name: str | None, file_path: str | None) -> Path:
    if file_name:
        candidate = settings.datasets_dir / Path(file_name).name
        if not candidate.exists():
            raise FileNotFoundError(f"Dataset file '{file_name}' not found")
        return candidate
    if file_path:
        p = Path(file_path).resolve()
        try:
            p.relative_to(settings.datasets_dir.resolve())
        except ValueError:
            raise ValueError("file_path must be inside storage/datasets")
        if not p.exists():
            raise FileNotFoundError(f"Dataset file not found: {p}")
        return p
    raise ValueError("Provide 'file_name' or 'file_path'")


def _load_df(path: Path, max_rows: int | None = None) -> pd.DataFrame:
    # sniff delimiter
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as fh:
        sample = fh.read(8192)
        fh.seek(0)
        try:
            import csv

            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","
    df = pd.read_csv(path, sep=delimiter, low_memory=False)
    if max_rows is not None:
        df = df.head(max_rows)
    return df


def _feature_columns(df: pd.DataFrame) -> tuple[list[str], str | None, str | None]:
    norm = _norm(df.columns)
    label_col = _pick(norm, LABEL_ALIASES)
    proto_col = _pick(norm, PROTO_ALIASES)

    # numeric columns excluding obvious identifiers / label
    numeric_cols = []
    for c in df.select_dtypes(include=["number"]).columns:
        low = str(c).strip().lower()
        if low in {"id", "flow id", "unnamed: 0"}:
            continue
        if "id" in low and low not in {"src_port", "dst_port", "source port", "destination port"}:
            # keep ports, drop generic ids
            if "port" not in low:
                continue
        if label_col and c == label_col:
            continue
        numeric_cols.append(c)

    feature_cols = list(numeric_cols)
    # protocol code feature for string protocols
    if proto_col is not None and proto_col not in df.select_dtypes(include=["number"]).columns:
        feature_cols = feature_cols + ["protocol_code"]

    # de-duplicate preserving order
    seen = set()
    unique = []
    for c in feature_cols:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return unique, proto_col, label_col


def _add_protocol_code(df: pd.DataFrame, proto_col: str | None, features: list[str]) -> pd.DataFrame:
    if proto_col is None or "protocol_code" not in features:
        return df
    if "protocol_code" in df.columns:
        return df
    mapping = {"TCP": 6, "UDP": 17, "ICMP": 1, "IGMP": 2, "IP": 0, "ARP": 0}
    df = df.copy()
    df["protocol_code"] = (
        df[proto_col].astype(str).str.strip().str.upper().map(mapping).fillna(0).astype(float)
    )
    return df


def _binary_labels(series: pd.Series) -> pd.Series:
    def conv(v):
        s = _to_str(v, "").lower()
        return 0 if s in BENIGN_LABELS else 1

    return series.map(conv).astype(int)


def train_model(
    db: Session,
    file_name: str | None = None,
    file_path: str | None = None,
    dataset_name: str | None = None,
    model_name: str | None = None,
    max_rows: int | None = None,
    created_by: str | None = None,
) -> tuple[MLModel, TrainingRun]:
    path = _resolve_path(file_name, file_path)
    name = dataset_name or path.name
    df = _load_df(path, max_rows)

    features, proto_col, label_col = _feature_columns(df)
    df = _add_protocol_code(df, proto_col, features)

    X = df.reindex(columns=features, fill_value=0).fillna(0).astype(float)
    has_labels = label_col is not None

    y_raw = None
    y_binary = None
    if has_labels:
        y_raw = df[label_col].astype(str)
        y_binary = _binary_labels(df[label_col])

    run = TrainingRun(dataset_name=name, status="running", created_by=created_by)
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        # train/test split
        if has_labels and y_binary.nunique() >= 2:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_raw, test_size=0.2, random_state=42, stratify=y_binary
            )
            y_train_bin = y_binary.loc[X_train.index]
            y_test_bin = y_binary.loc[X_test.index]
        else:
            X_train, X_test = X, X.iloc[:0]
            y_train, y_test = None, None
            y_train_bin = None
            y_test_bin = None

        # classifier on attack labels
        classifier = None
        if has_labels and y_train is not None and len(X_train) >= 10:
            classifier = RandomForestClassifier(
                n_estimators=100, random_state=42, class_weight="balanced", n_jobs=1
            )
            classifier.fit(X_train, y_train)

        # anomaly model
        anomaly = IsolationForest(contamination=0.1, random_state=42, n_jobs=1)
        anomaly.fit(X_train if len(X_train) else X)

        metrics: dict[str, Any] = {}
        if classifier is not None and len(X_test):
            pred = classifier.predict(X_test)
            importances = {}
            if hasattr(classifier, "feature_importances_"):
                for feat, imp in zip(features, classifier.feature_importances_):
                    importances[feat] = round(float(imp), 4)
            metrics["classifier"] = {
                "accuracy": round(float(accuracy_score(y_test, pred)), 4),
                "precision": round(float(precision_score(y_test, pred, average="weighted", zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, pred, average="weighted", zero_division=0)), 4),
                "f1": round(float(f1_score(y_test, pred, average="weighted", zero_division=0)), 4),
                "classes": list(classifier.classes_),
                "feature_importances": dict(sorted(importances.items(), key=lambda x: -x[1])),
            }
        if len(X_test):
            iso_pred = anomaly.predict(X_test)
            iso_binary = np.where(iso_pred == -1, 1, 0)
            metrics["anomaly"] = {
                "accuracy": round(float(accuracy_score(y_test_bin, iso_binary)), 4),
                "precision": round(float(precision_score(y_test_bin, iso_binary, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test_bin, iso_binary, zero_division=0)), 4),
                "f1": round(float(f1_score(y_test_bin, iso_binary, zero_division=0)), 4),
            }

        # save bundle
        settings.models_dir.mkdir(parents=True, exist_ok=True)
        model_name = model_name or f"model_{run.id}"
        file_path_out = settings.models_dir / f"{model_name}.joblib"
        bundle = {
            "classifier": classifier,
            "anomaly": anomaly,
            "features": features,
            "proto_col": proto_col,
            "label_col": label_col,
        }
        joblib.dump(bundle, file_path_out)

        ml_model = MLModel(
            name=model_name,
            model_type="random_forest+isolation_forest",
            file_path=str(file_path_out),
            features=features,
            metrics=metrics,
            created_by=created_by,
            is_active=True,
        )
        db.add(ml_model)
        db.commit()
        db.refresh(ml_model)

        run.model_id = ml_model.id
        run.status = "completed"
        run.metrics = metrics
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return ml_model, run
    except Exception as exc:
        run.status = "error"
        run.error_message = str(exc)
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        raise


def list_models(db: Session) -> list[MLModel]:
    return list(db.scalars(select(MLModel).order_by(MLModel.id.desc())).all())


def get_model(db: Session, model_id: int) -> MLModel | None:
    return db.get(MLModel, model_id)


def _load_bundle(model: MLModel) -> dict:
    try:
        return joblib.load(model.file_path)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Model artifact not found: {model.file_path}") from exc


def predict_dataset(
    db: Session,
    file_name: str | None = None,
    file_path: str | None = None,
    model_id: int | None = None,
    max_rows: int | None = None,
    generate_alerts: bool = True,
    created_by: str | None = None,
) -> tuple[PredictionSummary, list[Prediction]]:
    path = _resolve_path(file_name, file_path)
    name = file_name or path.name
    df = _load_df(path, max_rows if max_rows else 1000)

    # select model
    if model_id is None:
        model = db.scalar(select(MLModel).where(MLModel.is_active.is_(True)).order_by(MLModel.id.desc()))
    else:
        model = db.get(MLModel, model_id)
    if model is None:
        raise ValueError("No trained model available. Train a model first.")

    try:
        bundle = _load_bundle(model)
    except FileNotFoundError as exc:
        raise ValueError(str(exc)) from exc
    features = bundle.get("features") or model.features or []
    proto_col = bundle.get("proto_col")
    classifier = bundle.get("classifier")
    anomaly = bundle.get("anomaly")

    df = _add_protocol_code(df, proto_col, features)
    X = df.reindex(columns=features, fill_value=0).fillna(0).astype(float)

    clf_pred = None
    clf_proba = None
    if classifier is not None:
        clf_pred = classifier.predict(X)
        proba = classifier.predict_proba(X)
        clf_proba = proba.max(axis=1)

    iso_pred = anomaly.predict(X) if anomaly is not None else np.ones(len(X))
    iso_anom = iso_pred == -1

    predictions: list[Prediction] = []
    anomalies_count = 0
    by_attack: dict[str, int] = {}
    risk_scores = []
    alerts_created = 0

    for i in range(len(df)):
        attack_type = "BENIGN"
        confidence = 0.5
        if clf_pred is not None:
            attack_type = str(clf_pred[i])
            confidence = float(clf_proba[i]) if clf_proba is not None else 0.5
        is_anom = bool(iso_anom[i]) if i < len(iso_anom) else False
        if attack_type.upper() not in BENIGN_LABELS and attack_type.upper() != "BENIGN":
            is_anom = True

        if is_anom:
            risk = min(1.0, 0.5 + 0.5 * confidence)
        else:
            risk = max(0.0, 0.1 * (1 - confidence))
        risk_scores.append(risk)
        anomalies_count += 1 if is_anom else 0
        by_attack[attack_type] = by_attack.get(attack_type, 0) + 1

        pred = Prediction(
            model_id=model.id,
            source="dataset",
            record_ref=f"{name}:{i}",
            is_anomaly=is_anom,
            attack_type=attack_type,
            confidence=round(confidence, 4),
            risk_score=round(risk, 4),
            details={"row": int(i)},
        )
        predictions.append(pred)

    # persist in batches
    db.add_all(predictions)
    db.commit()
    for p in predictions:
        db.refresh(p)

    # generate alert summary
    if generate_alerts and anomalies_count > 0:
        max_risk = max(risk_scores) if risk_scores else 0.0
        severity = "low"
        if max_risk >= 0.9:
            severity = "critical"
        elif max_risk >= 0.75:
            severity = "high"
        elif max_risk >= 0.5:
            severity = "medium"
        alert = Alert(
            title=f"Anomalies detected in {name}",
            severity=severity,
            source="ml",
            details=f"{anomalies_count} anomalous records out of {len(df)} (max risk {max_risk:.2f})",
            risk_score=round(max_risk, 4),
        )
        db.add(alert)
        db.commit()
        alerts_created = 1

    summary = PredictionSummary(
        model_id=model.id,
        total=len(df),
        anomalies=anomalies_count,
        by_attack=by_attack,
        avg_risk_score=round(float(np.mean(risk_scores)) if risk_scores else 0.0, 4),
        alerts_created=alerts_created,
    )
    return summary, predictions


def analytics_summary(db: Session) -> dict:
    total_models = db.scalar(select(func.count(MLModel.id))) or 0
    total_predictions = db.scalar(select(func.count(Prediction.id))) or 0
    total_anomalies = db.scalar(
        select(func.count(Prediction.id)).where(Prediction.is_anomaly.is_(True))
    ) or 0
    total_alerts = db.scalar(select(func.count(Alert.id))) or 0
    open_alerts = db.scalar(
        select(func.count(Alert.id)).where(Alert.status == "open")
    ) or 0
    return {
        "models": total_models,
        "predictions": total_predictions,
        "anomalies": total_anomalies,
        "alerts": total_alerts,
        "open_alerts": open_alerts,
    }
