import os
import sys
import uuid
import shutil
import tempfile
import json
from pathlib import Path
from typing import Optional
import joblib

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# ── Add parent to path ────────────────────────────────
sys.path.append(str(Path(__file__).parent.parent))

TEXT_PIPELINE_ERROR = None
AUDIO_PIPELINE_ERROR = None

try:
    from pipelines.text_pipeline import analyze_text as analyze_text_pipeline
except Exception as exc:
    analyze_text_pipeline = None
    TEXT_PIPELINE_ERROR = f"{type(exc).__name__}: {exc}"

try:
    from pipelines.audio_pipeline import (
        analyze_audio as analyze_audio_pipeline,
        enroll_speaker as enroll_speaker_pipeline,
    )
except Exception as exc:
    analyze_audio_pipeline = None
    enroll_speaker_pipeline = None
    AUDIO_PIPELINE_ERROR = f"{type(exc).__name__}: {exc}"

# ── App Setup ─────────────────────────────────────────
app = FastAPI(
    title="Threat Intelligence API",
    description="Hybrid ML system for text and audio threat analysis",
    version="1.0.0"
)

# ── CORS ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Temp folder for uploads ───────────────────────────
UPLOAD_DIR = Path(__file__).parent.parent / "temp_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# ── Analysis Log (in memory) ──────────────────────────
analysis_log = []

FALLBACK_KEYWORDS_PATH = Path(__file__).parent.parent / "datasets" / "keywords" / "danger_words.json"
FALLBACK_SENTIMENT_BUNDLE_PATH = Path(__file__).parent.parent / "models" / "own" / "sentiment" / "sentiment_bundle.joblib"


def _load_fallback_keywords():
    default = {
        "critical": {"score": 10, "words": ["bomb", "explosive", "hostage", "attack"]},
        "high": {"score": 8, "words": ["threat", "weapon", "kill", "gunfire", "ambush"]},
        "medium": {"score": 5, "words": ["warning", "suspicious", "alert", "riot"]},
        "low": {"score": 2, "words": ["unknown", "incident", "unusual"]},
        "safe_context": {"score": -3, "words": ["drill", "exercise", "training", "simulation"]},
    }
    try:
        with open(FALLBACK_KEYWORDS_PATH, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, dict) and loaded:
                return loaded
    except Exception:
        pass
    return default


FALLBACK_KEYWORDS = _load_fallback_keywords()


def _load_fallback_sentiment_bundle():
    try:
        if FALLBACK_SENTIMENT_BUNDLE_PATH.exists():
            return joblib.load(FALLBACK_SENTIMENT_BUNDLE_PATH)
    except Exception:
        pass
    return None


FALLBACK_SENTIMENT_BUNDLE = _load_fallback_sentiment_bundle()


def analyze_text_fallback(text: str) -> dict:
    text_lower = text.lower()
    found_keywords = []
    total_score = 0.0

    category_priority = {"safe_context": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    highest_category = "safe_context"

    for category, data in FALLBACK_KEYWORDS.items():
        words = data.get("words", [])
        score = float(data.get("score", 0))
        for word in words:
            if isinstance(word, str) and word.lower() in text_lower:
                found_keywords.append(
                    {
                        "word": word,
                        "category": category,
                        "score": score,
                    }
                )
                total_score += score
                if category_priority.get(category, 0) > category_priority.get(highest_category, 0):
                    highest_category = category

    keyword_count = len(found_keywords)
    danger_score = min(10.0, max(0.0, total_score / max(1, keyword_count))) if keyword_count else 0.0

    urgency_words = [
        "urgent",
        "immediate",
        "now",
        "emergency",
        "critical",
        "asap",
        "quickly",
        "help",
        "mayday",
        "sos",
        "hurry",
        "rush",
        "backup",
        "trapped",
    ]
    urgency_count = sum(1 for w in urgency_words if w in text_lower)
    urgency_score = min(10.0, urgency_count * 2.5)

    sentiment_label = "NEUTRAL"
    sentiment_score = 0.5
    predicted_threat_label = "SAFE"
    model_source = "rule_fallback"

    if FALLBACK_SENTIMENT_BUNDLE:
        try:
            vectorizer = FALLBACK_SENTIMENT_BUNDLE["vectorizer"]
            classifier = FALLBACK_SENTIMENT_BUNDLE["classifier"]
            urgency_regressor = FALLBACK_SENTIMENT_BUNDLE.get("urgency_regressor")

            x = vectorizer.transform([text[:2000]])
            predicted_threat_label = str(classifier.predict(x)[0]).upper()

            if hasattr(classifier, "predict_proba"):
                sentiment_score = float(max(classifier.predict_proba(x)[0]))
            else:
                sentiment_score = 0.75

            sentiment_label = "NEUTRAL" if predicted_threat_label == "SAFE" else "NEGATIVE"

            if urgency_regressor is not None:
                predicted_urgency = float(urgency_regressor.predict(x)[0])
                urgency_score = min(10.0, max(0.0, max(urgency_score, predicted_urgency)))

            model_source = "custom_local"
        except Exception:
            pass

    combined_score = (danger_score * 0.6) + (urgency_score * 0.4)

    if combined_score >= 7:
        threat_level = "DANGER"
        threat_color = "red"
        cluster_id = 0
        cluster_name = "Threat/Attack"
    elif combined_score >= 4:
        threat_level = "WARNING"
        threat_color = "amber"
        cluster_id = 4
        cluster_name = "Warning/Alert"
    else:
        threat_level = "SAFE"
        threat_color = "green"
        cluster_id = 3
        cluster_name = "Safe/Routine"

    if model_source == "rule_fallback":
        predicted_threat_label = "DANGER" if combined_score >= 7 else "WARNING" if combined_score >= 4 else "SAFE"
        sentiment_label = "NEGATIVE" if combined_score >= 4 else "NEUTRAL"
    threat_sentiment = (
        "critical_urgency"
        if urgency_score >= 7
        else "high_urgency"
        if urgency_score >= 4
        else "moderate_urgency"
        if urgency_score >= 2
        else "low_urgency"
    )

    return {
        "input_text": text,
        "threat_level": threat_level,
        "threat_color": threat_color,
        "combined_score": round(combined_score, 2),
        "ner": {
            "entities": [],
            "danger_locations": [],
            "location_count": 0,
        },
        "keywords": {
            "found_keywords": found_keywords,
            "keyword_count": keyword_count,
            "danger_score": round(danger_score, 2),
            "highest_category": highest_category,
        },
        "sentiment": {
            "sentiment": {
                "label": sentiment_label,
                "score": round(sentiment_score, 3),
                "threat_label": predicted_threat_label,
            },
            "urgency_score": round(urgency_score, 2),
            "threat_sentiment": threat_sentiment,
            "urgency_keywords_found": urgency_count,
            "model_source": model_source,
        },
        "clustering": {
            "cluster_id": cluster_id,
            "cluster_name": cluster_name,
            "cluster_description": f"Message classified under: {cluster_name}",
        },
    }


# ════════════════════════════════════════════════════
#  Models
# ════════════════════════════════════════════════════
class TextInput(BaseModel):
    text: str


class SpeakerEnrollInput(BaseModel):
    speaker_name: str


# ════════════════════════════════════════════════════
#  Routes — Health
# ════════════════════════════════════════════════════
@app.get("/")
def root():
    return {
        "status": "running",
        "message": "Threat Intelligence API is live",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "pipelines": {
            "text": "ready" if analyze_text_pipeline else "fallback",
            "audio": "ready" if analyze_audio_pipeline else "unavailable",
        },
        "details": {
            "text_pipeline_error": TEXT_PIPELINE_ERROR,
            "audio_pipeline_error": AUDIO_PIPELINE_ERROR,
        },
    }


# ════════════════════════════════════════════════════
#  Routes — Text Analysis
# ════════════════════════════════════════════════════
@app.post("/analyze/text")
async def analyze_text_route(input: TextInput):
    try:
        if not input.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")

        result = (
            analyze_text_pipeline(input.text)
            if analyze_text_pipeline
            else analyze_text_fallback(input.text)
        )

        # Log it
        log_entry = {
            "id": str(uuid.uuid4())[:8],
            "type": "text",
            "input": input.text[:100],
            "threat_level": result["threat_level"],
            "score": result["combined_score"]
        }
        analysis_log.append(log_entry)

        return JSONResponse(content={
            "success": True,
            "data": result,
            "log_id": log_entry["id"],
            "pipeline_used": "full" if analyze_text_pipeline else "fallback",
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ════════════════════════════════════════════════════
#  Routes — Audio Analysis
# ════════════════════════════════════════════════════
@app.post("/analyze/audio")
async def analyze_audio_route(file: UploadFile = File(...)):
    tmp_path = None
    try:
        if not analyze_audio_pipeline:
            raise HTTPException(
                status_code=503,
                detail=f"Audio pipeline is unavailable: {AUDIO_PIPELINE_ERROR or 'not loaded'}",
            )

        # Validate file type
        allowed = [".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"]
        ext = Path(file.filename).suffix.lower()
        if ext not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"File type {ext} not supported. Use: {allowed}"
            )

        # Save temp file
        tmp_path = UPLOAD_DIR / f"{uuid.uuid4()}{ext}"
        with open(tmp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        text_analyzer_fn = analyze_text_pipeline if analyze_text_pipeline else analyze_text_fallback
        result = analyze_audio_pipeline(str(tmp_path), text_analyzer=text_analyzer_fn)

        # Log it
        log_entry = {
            "id": str(uuid.uuid4())[:8],
            "type": "audio",
            "input": file.filename,
            "threat_level": result["threat_level"],
            "score": result["combined_score"]
        }
        analysis_log.append(log_entry)

        return JSONResponse(content={
            "success": True,
            "data": result,
            "log_id": log_entry["id"]
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


# ════════════════════════════════════════════════════
#  Routes — Voice Enrollment
# ════════════════════════════════════════════════════
@app.post("/enroll/speaker")
async def enroll_speaker_route(
    speaker_name: str = Form(...),
    file: UploadFile = File(...)
):
    tmp_path = None
    try:
        if not enroll_speaker_pipeline:
            raise HTTPException(
                status_code=503,
                detail=f"Speaker enrollment is unavailable: {AUDIO_PIPELINE_ERROR or 'not loaded'}",
            )

        ext = Path(file.filename).suffix.lower()
        tmp_path = UPLOAD_DIR / f"{uuid.uuid4()}{ext}"
        with open(tmp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        result = enroll_speaker_pipeline(speaker_name, str(tmp_path))

        return JSONResponse(content={
            "success": True,
            "data": result
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


# ════════════════════════════════════════════════════
#  Routes — Logs
# ════════════════════════════════════════════════════
@app.get("/logs")
def get_logs():
    return {
        "success": True,
        "total": len(analysis_log),
        "logs": analysis_log[-50:]  # last 50
    }


@app.delete("/logs")
def clear_logs():
    analysis_log.clear()
    return {"success": True, "message": "Logs cleared"}


# ════════════════════════════════════════════════════
#  Routes — Stats
# ════════════════════════════════════════════════════
@app.get("/stats")
def get_stats():
    if not analysis_log:
        return {
            "total_analyses": 0,
            "danger_count": 0,
            "warning_count": 0,
            "safe_count": 0,
            "text_count": 0,
            "audio_count": 0
        }

    danger = sum(1 for l in analysis_log if l["threat_level"] == "DANGER")
    warning = sum(1 for l in analysis_log if l["threat_level"] == "WARNING")
    safe = sum(1 for l in analysis_log if l["threat_level"] == "SAFE")
    text_count = sum(1 for l in analysis_log if l["type"] == "text")
    audio_count = sum(1 for l in analysis_log if l["type"] == "audio")

    return {
        "total_analyses": len(analysis_log),
        "danger_count": danger,
        "warning_count": warning,
        "safe_count": safe,
        "text_count": text_count,
        "audio_count": audio_count
    }


# ════════════════════════════════════════════════════
#  Run
# ════════════════════════════════════════════════════
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
