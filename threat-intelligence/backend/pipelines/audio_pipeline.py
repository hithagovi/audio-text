import warnings
from pathlib import Path

import joblib
import librosa
import numpy as np
import whisper
from sklearn.metrics.pairwise import cosine_similarity

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).parent.parent
VOICE_PROFILES_PATH = BASE_DIR / "datasets/voice_profiles"
SOUND_MODEL_PATH = BASE_DIR / "models/own/sound_classifier"
SOUND_MODEL_BUNDLE_PATH = SOUND_MODEL_PATH / "sound_event_model.joblib"

LANGUAGE_NAMES = {
    "en": "english",
    "hi": "hindi",
    "es": "spanish",
    "fr": "french",
    "ar": "arabic",
    "zh": "chinese",
    "de": "german",
    "ja": "japanese",
    "pt": "portuguese",
    "ru": "russian",
}

SOUND_EVENTS = {
    "gunshot": {"threat": "DANGER", "score": 10, "color": "red"},
    "explosion": {"threat": "DANGER", "score": 10, "color": "red"},
    "crying": {"threat": "WARNING", "score": 6, "color": "amber"},
    "screaming": {"threat": "WARNING", "score": 7, "color": "amber"},
    "alarm": {"threat": "WARNING", "score": 6, "color": "amber"},
    "speech": {"threat": "SAFE", "score": 1, "color": "green"},
    "silence": {"threat": "SAFE", "score": 0, "color": "green"},
    "unknown": {"threat": "WARNING", "score": 5, "color": "amber"},
}

voice_profiles = {}
custom_sound_bundle = None

print("Loading Whisper model...")
try:
    whisper_model = whisper.load_model("base")
    print("Whisper loaded")
except Exception as e:
    print(f"Whisper error: {e}")
    whisper_model = None

try:
    if SOUND_MODEL_BUNDLE_PATH.exists():
        custom_sound_bundle = joblib.load(SOUND_MODEL_BUNDLE_PATH)
        print("Custom sound event model loaded")
except Exception as e:
    print(f"Sound model load error: {e}")
    custom_sound_bundle = None


def _lang_name(code: str) -> str:
    if not code:
        return "unknown"
    return LANGUAGE_NAMES.get(code.lower(), code.lower())


def extract_audio_features(audio_path: str) -> np.ndarray:
    try:
        y, sr = librosa.load(audio_path, sr=22050, duration=5.0)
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
    except Exception:
        return np.zeros(31)


def run_speech_to_text(audio_path: str) -> dict:
    if not whisper_model:
        return {"error": "Whisper model not loaded", "transcribed_text": "", "language_detected": "unknown"}

    try:
        result = whisper_model.transcribe(audio_path)
        text = result.get("text", "").strip()
        language = result.get("language", "unknown")
        segments = result.get("segments", [])

        return {
            "transcribed_text": text,
            "language_detected": language,
            "segments": [
                {"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
                for s in segments
            ],
            "word_count": len(text.split()),
        }
    except Exception as e:
        return {"error": str(e), "transcribed_text": "", "language_detected": "unknown"}


def run_language_detection(audio_path: str, stt_result: dict | None = None) -> dict:
    if not whisper_model:
        return {"error": "Whisper not loaded", "detected_language": "unknown", "translated_text": ""}

    detected_lang = None
    confidence = 0.0

    try:
        audio = whisper.load_audio(audio_path)
        audio = whisper.pad_or_trim(audio)
        mel = whisper.log_mel_spectrogram(audio).to(whisper_model.device)
        _, probs = whisper_model.detect_language(mel)
        detected_lang = max(probs, key=probs.get)
        confidence = float(probs.get(detected_lang, 0.0))
    except Exception:
        pass

    if not detected_lang:
        detected_lang = (stt_result or {}).get("language_detected", "unknown")

    translated_text = ""
    if detected_lang and detected_lang != "en":
        try:
            tr = whisper_model.transcribe(audio_path, task="translate")
            translated_text = tr.get("text", "").strip()
        except Exception:
            translated_text = ""

    return {
        "detected_language": detected_lang or "unknown",
        "confidence": round(confidence * 100, 2),
        "is_known_language": (detected_lang or "") in ["en", "hi", "ur", "ar", "es", "fr", "de", "ru"],
        "is_english": detected_lang == "en",
        "translated_text": translated_text,
        "translation_note": "Auto translated to English" if translated_text else "",
    }


def run_sound_detection(audio_path: str) -> dict:
    try:
        y, sr = librosa.load(audio_path, sr=22050, duration=5.0)
        rms = float(np.mean(librosa.feature.rms(y=y)))
        zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
        spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))

        if custom_sound_bundle is not None:
            try:
                features = extract_audio_features(audio_path).reshape(1, -1)
                model = custom_sound_bundle["model"]
                labels = custom_sound_bundle.get("labels", [])
                predicted_event = str(model.predict(features)[0]).lower()

                if hasattr(model, "predict_proba"):
                    confidence = float(np.max(model.predict_proba(features)))
                else:
                    confidence = 0.7

                event_info = SOUND_EVENTS.get(predicted_event, SOUND_EVENTS["unknown"])
                return {
                    "detected_event": predicted_event,
                    "confidence": round(confidence, 2),
                    "threat_level": event_info["threat"],
                    "threat_score": event_info["score"],
                    "threat_color": event_info["color"],
                    "model_source": "custom_trained",
                    "known_labels": labels,
                    "audio_features": {
                        "rms_energy": round(rms, 4),
                        "zero_crossing_rate": round(zcr, 4),
                        "spectral_centroid": round(spectral_centroid, 2),
                    },
                }
            except Exception:
                pass

        detected_event = "unknown"
        confidence = 0.5

        if rms > 0.3 and zcr > 0.15:
            detected_event = "gunshot"
            confidence = 0.82
        elif rms > 0.25 and zcr < 0.08:
            detected_event = "explosion"
            confidence = 0.78
        elif rms < 0.1 and 0.05 < zcr < 0.15:
            if spectral_centroid > 2000:
                detected_event = "crying"
                confidence = 0.71
            else:
                detected_event = "speech"
                confidence = 0.75
        elif 0.1 < rms < 0.25:
            detected_event = "alarm"
            confidence = 0.65
        elif rms < 0.02:
            detected_event = "silence"
            confidence = 0.95
        else:
            detected_event = "speech"
            confidence = 0.60

        event_info = SOUND_EVENTS.get(detected_event, SOUND_EVENTS["unknown"])

        return {
            "detected_event": detected_event,
            "confidence": round(confidence, 2),
            "threat_level": event_info["threat"],
            "threat_score": event_info["score"],
            "threat_color": event_info["color"],
            "model_source": "rule_based",
            "audio_features": {
                "rms_energy": round(rms, 4),
                "zero_crossing_rate": round(zcr, 4),
                "spectral_centroid": round(spectral_centroid, 2),
            },
        }
    except Exception as e:
        return {
            "error": str(e),
            "detected_event": "unknown",
            "threat_level": "WARNING",
            "threat_score": 5,
            "model_source": "fallback_error",
        }


def extract_voice_embedding(audio_path: str) -> np.ndarray:
    try:
        y, sr = librosa.load(audio_path, sr=16000)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
        return np.mean(mfcc, axis=1)
    except Exception:
        return np.zeros(40)


def enroll_speaker(name: str, audio_path: str) -> dict:
    embedding = extract_voice_embedding(audio_path)
    voice_profiles[name] = embedding.tolist()

    profile_path = VOICE_PROFILES_PATH / name
    profile_path.mkdir(parents=True, exist_ok=True)
    np.save(str(profile_path / "embedding.npy"), embedding)

    return {
        "status": "enrolled",
        "speaker_name": name,
        "message": f"Speaker '{name}' enrolled successfully",
    }


def load_voice_profiles() -> None:
    if not VOICE_PROFILES_PATH.exists():
        return

    for speaker_dir in VOICE_PROFILES_PATH.iterdir():
        if not speaker_dir.is_dir():
            continue
        emb_path = speaker_dir / "embedding.npy"
        if emb_path.exists():
            voice_profiles[speaker_dir.name] = np.load(str(emb_path)).tolist()


def run_voice_identification(audio_path: str) -> dict:
    load_voice_profiles()
    embedding = extract_voice_embedding(audio_path)

    if not voice_profiles:
        return {
            "identified_speaker": "Unknown",
            "is_known_speaker": False,
            "confidence": 0.0,
            "threat_note": "No voice profiles enrolled yet",
            "all_scores": {},
        }

    scores = {}
    for name, profile_emb in voice_profiles.items():
        profile_arr = np.array(profile_emb).reshape(1, -1)
        current_arr = embedding.reshape(1, -1)
        similarity = float(cosine_similarity(profile_arr, current_arr)[0][0])
        scores[name] = round(similarity, 3)

    best_match = max(scores, key=scores.get)
    best_score = float(scores[best_match])

    is_known = best_score > 0.85
    identified = best_match if is_known else "Unknown Speaker"

    return {
        "identified_speaker": identified,
        "is_known_speaker": is_known,
        "confidence": round(best_score * 100, 2),
        "threat_note": "Known speaker identified" if is_known else "Unidentified speaker detected",
        "all_scores": scores,
    }


def _infer_emotions(sound_event: str, sentiment_label: str | None, threat_level: str) -> dict:
    base = {"neutral": 0.45, "happy": 0.12, "angry": 0.22, "fear": 0.21}

    if sound_event in {"gunshot", "explosion", "screaming"}:
        base = {"neutral": 0.15, "happy": 0.03, "angry": 0.42, "fear": 0.40}
    elif sound_event in {"crying", "alarm"}:
        base = {"neutral": 0.25, "happy": 0.05, "angry": 0.18, "fear": 0.52}
    elif sound_event == "speech":
        base = {"neutral": 0.55, "happy": 0.15, "angry": 0.15, "fear": 0.15}

    if (sentiment_label or "").upper() == "NEGATIVE" and threat_level in {"WARNING", "DANGER"}:
        base["angry"] += 0.08
        base["fear"] += 0.08
        base["neutral"] = max(0.0, base["neutral"] - 0.10)
        base["happy"] = max(0.0, base["happy"] - 0.06)

    total = sum(base.values()) or 1.0
    return {k: round(v / total, 3) for k, v in base.items()}


def analyze_audio(audio_path: str, text_analyzer=None) -> dict:
    print(f"Analyzing audio: {audio_path}")

    stt_result = run_speech_to_text(audio_path)
    lang_result = run_language_detection(audio_path, stt_result)
    sound_result = run_sound_detection(audio_path)
    voice_result = run_voice_identification(audio_path)

    transcription = stt_result.get("transcribed_text", "")
    translation = lang_result.get("translated_text", "")
    analysis_text = translation or transcription

    text_analysis = None
    if text_analyzer and analysis_text.strip():
        try:
            text_analysis = text_analyzer(analysis_text)
        except Exception:
            text_analysis = None

    sound_score = float(sound_result.get("threat_score", 0))
    has_voice_profiles = bool(voice_result.get("all_scores"))

    if voice_result.get("is_known_speaker"):
        voice_score = 0.0
    elif has_voice_profiles:
        voice_score = 2.0
    else:
        voice_score = 0.0

    lang_score = 0.0 if lang_result.get("is_english") else 1.5
    text_score = float(text_analysis.get("combined_score", 0)) if text_analysis else 0.0

    if text_analysis:
        combined_score = (sound_score * 0.45) + (text_score * 0.45) + (voice_score * 0.07) + (lang_score * 0.03)
    else:
        combined_score = (sound_score * 0.75) + (voice_score * 0.20) + (lang_score * 0.05)

    combined_score = round(min(10.0, max(0.0, combined_score)), 2)

    if combined_score >= 7:
        threat_level = "DANGER"
        threat_color = "red"
    elif combined_score >= 4:
        threat_level = "WARNING"
        threat_color = "amber"
    else:
        threat_level = "SAFE"
        threat_color = "green"

    sentiment = (text_analysis or {}).get("sentiment")
    keywords = (text_analysis or {}).get("keywords")
    clustering = (text_analysis or {}).get("clustering")

    speaker = None
    if voice_result.get("is_known_speaker"):
        speaker = {
            "name": voice_result.get("identified_speaker", "Unknown"),
            "confidence": round(float(voice_result.get("confidence", 0)) / 100.0, 4),
        }

    language_code = lang_result.get("detected_language", stt_result.get("language_detected", "unknown"))
    language_name = _lang_name(language_code)

    emotions = _infer_emotions(
        sound_result.get("detected_event", "unknown"),
        (sentiment or {}).get("sentiment", {}).get("label"),
        threat_level,
    )

    return {
        "audio_path": audio_path,
        "threat_level": threat_level,
        "threat_color": threat_color,
        "combined_score": combined_score,
        "transcription": transcription,
        "translation": translation or None,
        "language": language_name,
        "language_code": language_code,
        "language_confidence": round(float(lang_result.get("confidence", 0.0)) / 100.0, 4),
        "speaker": speaker,
        "emotions": emotions,
        "keywords": keywords or {"found_keywords": [], "keyword_count": 0, "danger_score": 0.0, "highest_category": "safe_context"},
        "danger_keywords": [k.get("word") for k in (keywords or {}).get("found_keywords", []) if isinstance(k, dict)],
        "sentiment": sentiment or {"sentiment": {"label": "NEUTRAL", "score": 0.5}, "urgency_score": 0.0, "threat_sentiment": "low_urgency", "urgency_keywords_found": 0},
        "clustering": clustering,
        "speech_to_text": stt_result,
        "language_details": lang_result,
        "sound_detection": sound_result,
        "voice_identification": voice_result,
        "text_analysis": text_analysis,
    }
