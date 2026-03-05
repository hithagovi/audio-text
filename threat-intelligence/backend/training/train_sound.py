import argparse
import json
from pathlib import Path

import joblib
import librosa
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split


AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}


def extract_audio_features(audio_path: Path) -> np.ndarray:
    y, sr = librosa.load(str(audio_path), sr=22050, duration=5.0)

    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=y, sr=sr))
    spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr))
    rolloff = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr))
    zcr = np.mean(librosa.feature.zero_crossing_rate(y))
    rms = np.mean(librosa.feature.rms(y=y))

    return np.concatenate(
        [mfcc_mean, mfcc_std, [spectral_centroid, spectral_bandwidth, rolloff, zcr, rms]]
    )


def collect_dataset(dataset_dir: Path):
    x_data = []
    y_data = []

    for class_dir in sorted(dataset_dir.iterdir()):
        if not class_dir.is_dir():
            continue
        label = class_dir.name.lower().strip()

        for audio_file in class_dir.rglob("*"):
            if audio_file.suffix.lower() not in AUDIO_EXTS:
                continue
            try:
                features = extract_audio_features(audio_file)
                x_data.append(features)
                y_data.append(label)
            except Exception:
                continue

    if not x_data:
        raise ValueError("No audio samples found in dataset")

    return np.vstack(x_data), np.array(y_data)


def train_sound_model(dataset_dir: Path, output_dir: Path) -> dict:
    X, y = collect_dataset(dataset_dir)

    if len(X) < 8:
        raise ValueError("Need at least 8 samples to train sound model")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y if len(np.unique(y)) > 1 else None,
    )

    clf = RandomForestClassifier(
        n_estimators=300,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    accuracy = float(accuracy_score(y_test, y_pred))
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

    output_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": clf,
        "labels": sorted(np.unique(y).tolist()),
        "feature_count": int(X.shape[1]),
    }

    model_path = output_dir / "sound_event_model.joblib"
    joblib.dump(bundle, model_path)

    metrics = {
        "status": "ok",
        "rows": int(len(X)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "classes": bundle["labels"],
        "accuracy": round(accuracy, 4),
        "classification_report": report,
        "model_path": str(model_path.resolve()),
    }

    with open(output_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Train sound event classifier")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parent.parent / "datasets" / "sound_events"),
        help="Dataset root folder with one subfolder per class",
    )
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "models" / "own" / "sound_classifier"),
        help="Output model directory",
    )
    args = parser.parse_args()

    metrics = train_sound_model(Path(args.dataset), Path(args.out))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
