import json
from pathlib import Path

import joblib
import numpy as np
import spacy
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from transformers import pipeline
import warnings

warnings.filterwarnings("ignore")

# Paths
BASE_DIR = Path(__file__).parent.parent
KEYWORDS_PATH = BASE_DIR / "datasets/keywords/danger_words.json"
SENTIMENT_MODEL_PATH = BASE_DIR / "models/own/sentiment"
SENTIMENT_BUNDLE_PATH = SENTIMENT_MODEL_PATH / "sentiment_bundle.joblib"


# Load spaCy model with graceful fallback
print("Loading spaCy model...")
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = spacy.blank("en")


# Load keyword dictionary
print("Loading keyword dictionary...")
with open(KEYWORDS_PATH, "r", encoding="utf-8") as f:
    KEYWORDS = json.load(f)


# Load sentiment model (prefer locally trained model)
print("Loading sentiment model...")
custom_sentiment_bundle = None
hf_sentiment_analyzer = None

try:
    if SENTIMENT_BUNDLE_PATH.exists():
        custom_sentiment_bundle = joblib.load(SENTIMENT_BUNDLE_PATH)
        print("Custom sentiment model loaded")
    else:
        hf_sentiment_analyzer = pipeline(
            "text-classification",
            model="distilbert-base-uncased-finetuned-sst-2-english",
            device=-1,
        )
        print("Pretrained sentiment model loaded")
except Exception as e:
    print(f"Sentiment model error: {e}")


# Clustering setup
vectorizer = TfidfVectorizer(max_features=500, stop_words="english")
cluster_labels = {
    0: "Threat/Attack",
    1: "Surveillance/Recon",
    2: "Casualty/Medical",
    3: "Safe/Routine",
    4: "Warning/Alert",
}


def run_ner(text: str) -> dict:
    doc = nlp(text)
    entities = []
    danger_locations = []

    for ent in getattr(doc, "ents", []):
        entities.append(
            {
                "text": ent.text,
                "label": ent.label_,
                "description": spacy.explain(ent.label_),
            }
        )
        if ent.label_ in ["GPE", "LOC", "FAC"]:
            danger_locations.append(ent.text)

    return {
        "entities": entities,
        "danger_locations": danger_locations,
        "location_count": len(danger_locations),
    }


def run_keyword_spotting(text: str) -> dict:
    text_lower = text.lower()
    found_keywords = []
    total_score = 0.0
    highest_category = "safe_context"

    category_priority = {
        "critical": 4,
        "high": 3,
        "medium": 2,
        "low": 1,
        "safe_context": 0,
    }

    for category, data in KEYWORDS.items():
        for word in data.get("words", []):
            if isinstance(word, str) and word.lower() in text_lower:
                score = float(data.get("score", 0))
                found_keywords.append({"word": word, "category": category, "score": score})
                total_score += score
                if category_priority.get(category, 0) > category_priority.get(highest_category, 0):
                    highest_category = category

    normalized_score = (
        min(10.0, max(0.0, total_score / max(1, len(found_keywords)))) if found_keywords else 0.0
    )

    return {
        "found_keywords": found_keywords,
        "keyword_count": len(found_keywords),
        "danger_score": round(normalized_score, 2),
        "highest_category": highest_category,
    }


def run_sentiment(text: str) -> dict:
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
        "fast",
        "hurry",
        "rush",
        "backup",
        "surrounded",
        "trapped",
    ]

    text_lower = text.lower()
    urgency_count = sum(1 for w in urgency_words if w in text_lower)
    urgency_score = min(10.0, urgency_count * 2.5)

    sentiment_result = {"label": "NEUTRAL", "score": 0.5}
    model_source = "rule_fallback"

    if custom_sentiment_bundle:
        try:
            sentiment_vectorizer = custom_sentiment_bundle["vectorizer"]
            classifier = custom_sentiment_bundle["classifier"]
            urgency_regressor = custom_sentiment_bundle.get("urgency_regressor")

            x = sentiment_vectorizer.transform([text[:2000]])
            predicted_threat_label = str(classifier.predict(x)[0]).lower()

            if hasattr(classifier, "predict_proba"):
                confidence = float(np.max(classifier.predict_proba(x)))
            else:
                confidence = 0.75

            if urgency_regressor is not None:
                predicted_urgency = float(urgency_regressor.predict(x)[0])
                urgency_score = min(10.0, max(0.0, max(urgency_score, predicted_urgency)))

            sentiment_result = {
                "label": "NEUTRAL" if predicted_threat_label == "safe" else "NEGATIVE",
                "score": round(confidence, 3),
                "threat_label": predicted_threat_label.upper(),
            }
            model_source = "custom_local"
        except Exception:
            pass

    elif hf_sentiment_analyzer:
        try:
            result = hf_sentiment_analyzer(text[:512])[0]
            sentiment_result = {
                "label": result["label"],
                "score": round(float(result["score"]), 3),
            }
            model_source = "hf_sst2"
        except Exception:
            pass

    if urgency_score >= 7:
        threat_sentiment = "critical_urgency"
    elif urgency_score >= 4:
        threat_sentiment = "high_urgency"
    elif urgency_score >= 2:
        threat_sentiment = "moderate_urgency"
    else:
        threat_sentiment = "low_urgency"

    return {
        "sentiment": sentiment_result,
        "urgency_score": round(urgency_score, 2),
        "threat_sentiment": threat_sentiment,
        "urgency_keywords_found": urgency_count,
        "model_source": model_source,
    }


def run_clustering(text: str, n_clusters: int = 5) -> dict:
    sample_texts = [
        "enemy attack bomb explosion gunfire",
        "surveillance recon patrol monitoring scout",
        "casualty wounded medical evacuation injured",
        "routine inspection clear safe normal",
        "warning alert suspicious unknown threat",
    ]

    all_texts = sample_texts + [text]

    try:
        tfidf_matrix = vectorizer.fit_transform(all_texts)
        km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        km.fit(tfidf_matrix)
        cluster_id = int(km.labels_[-1])
        cluster_name = cluster_labels.get(cluster_id, "Unknown")
    except Exception:
        cluster_id = 0
        cluster_name = "Unclassified"

    return {
        "cluster_id": cluster_id,
        "cluster_name": cluster_name,
        "cluster_description": f"Message classified under: {cluster_name}",
    }


def analyze_text(text: str) -> dict:
    print(f"Analyzing text: {text[:50]}...")

    ner_results = run_ner(text)
    keyword_results = run_keyword_spotting(text)
    sentiment_results = run_sentiment(text)
    cluster_results = run_clustering(text)

    danger_score = keyword_results["danger_score"]
    urgency_score = sentiment_results["urgency_score"]
    combined_score = (danger_score * 0.6) + (urgency_score * 0.4)

    if combined_score >= 7:
        threat_level = "DANGER"
        threat_color = "red"
    elif combined_score >= 4:
        threat_level = "WARNING"
        threat_color = "amber"
    else:
        threat_level = "SAFE"
        threat_color = "green"

    return {
        "input_text": text,
        "threat_level": threat_level,
        "threat_color": threat_color,
        "combined_score": round(combined_score, 2),
        "ner": ner_results,
        "keywords": keyword_results,
        "sentiment": sentiment_results,
        "clustering": cluster_results,
    }
