import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error
from sklearn.model_selection import train_test_split


def train_sentiment_model(csv_path: Path, output_dir: Path) -> dict:
    df = pd.read_csv(csv_path)
    required_cols = {"text", "label", "urgency_score"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = df.dropna(subset=["text", "label", "urgency_score"]).copy()
    df["text"] = df["text"].astype(str)
    df["label"] = df["label"].astype(str).str.lower().str.strip()
    df["urgency_score"] = pd.to_numeric(df["urgency_score"], errors="coerce")
    df = df.dropna(subset=["urgency_score"])

    if df.empty:
        raise ValueError("Dataset is empty after cleaning")

    X_train, X_test, y_train, y_test, u_train, u_test = train_test_split(
        df["text"],
        df["label"],
        df["urgency_score"],
        test_size=0.2,
        random_state=42,
        stratify=df["label"] if df["label"].nunique() > 1 else None,
    )

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, min_df=1)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    classifier = LogisticRegression(max_iter=2500, class_weight="balanced")
    classifier.fit(X_train_vec, y_train)

    urgency_regressor = Ridge(alpha=1.0, random_state=42)
    urgency_regressor.fit(X_train_vec, u_train)

    y_pred = classifier.predict(X_test_vec)
    u_pred = urgency_regressor.predict(X_test_vec)

    accuracy = float(accuracy_score(y_test, y_pred))
    urgency_mae = float(mean_absolute_error(u_test, u_pred))

    output_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "vectorizer": vectorizer,
        "classifier": classifier,
        "urgency_regressor": urgency_regressor,
        "labels": sorted(df["label"].unique().tolist()),
    }
    joblib.dump(bundle, output_dir / "sentiment_bundle.joblib")

    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    metrics = {
        "status": "ok",
        "rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "label_accuracy": round(accuracy, 4),
        "urgency_mae": round(urgency_mae, 4),
        "labels": bundle["labels"],
        "classification_report": report,
        "model_path": str((output_dir / "sentiment_bundle.joblib").resolve()),
    }

    with open(output_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Train custom sentiment/threat text model")
    parser.add_argument(
        "--csv",
        default=str(Path(__file__).resolve().parent.parent / "datasets" / "sentiment" / "train.csv"),
        help="Path to training CSV",
    )
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "models" / "own" / "sentiment"),
        help="Output model directory",
    )
    args = parser.parse_args()

    metrics = train_sentiment_model(Path(args.csv), Path(args.out))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
