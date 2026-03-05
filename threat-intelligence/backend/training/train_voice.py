import argparse
import json
from pathlib import Path

import librosa
import numpy as np


AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}


def extract_voice_embedding(audio_path: Path) -> np.ndarray:
    y, sr = librosa.load(str(audio_path), sr=16000)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
    return np.mean(mfcc, axis=1)


def build_voice_profiles(dataset_dir: Path) -> dict:
    if not dataset_dir.exists():
        raise ValueError(f"Voice dataset folder not found: {dataset_dir}")

    summary = {"speakers": {}, "total_speakers": 0, "total_samples": 0}

    for speaker_dir in sorted(dataset_dir.iterdir()):
        if not speaker_dir.is_dir():
            continue

        speaker = speaker_dir.name
        embeddings = []
        sample_count = 0

        for audio_file in speaker_dir.rglob("*"):
            if audio_file.suffix.lower() not in AUDIO_EXTS:
                continue
            try:
                emb = extract_voice_embedding(audio_file)
                embeddings.append(emb)
                sample_count += 1
            except Exception:
                continue

        if not embeddings:
            continue

        mean_embedding = np.mean(np.vstack(embeddings), axis=0)
        np.save(str(speaker_dir / "embedding.npy"), mean_embedding)

        summary["speakers"][speaker] = {
            "samples": sample_count,
            "embedding_path": str((speaker_dir / "embedding.npy").resolve()),
        }
        summary["total_speakers"] += 1
        summary["total_samples"] += sample_count

    return summary


def main():
    parser = argparse.ArgumentParser(description="Build voice profile embeddings from dataset")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parent.parent / "datasets" / "voice_profiles"),
        help="Voice profile dataset root with one folder per speaker",
    )
    args = parser.parse_args()

    summary = build_voice_profiles(Path(args.dataset))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
