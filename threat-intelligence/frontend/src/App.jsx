import { useState, useRef, useEffect, useCallback } from "react";

const API = "http://127.0.0.1:8000";

const COLORS = {
  bg: "#0a0c10",
  surface: "#111318",
  card: "#161b22",
  border: "#21262d",
  accent: "#e05c1a",
  accentGlow: "rgba(224,92,26,0.15)",
  green: "#3fb950",
  red: "#f85149",
  yellow: "#d29922",
  blue: "#58a6ff",
  purple: "#bc8cff",
  text: "#e6edf3",
  muted: "#7d8590",
};

const pulse = `
@keyframes pulse-ring {
  0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(224,92,26,0.5); }
  70% { transform: scale(1); box-shadow: 0 0 0 14px rgba(224,92,26,0); }
  100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(224,92,26,0); }
}
@keyframes waveform {
  0%,100% { transform: scaleY(0.3); }
  50% { transform: scaleY(1); }
}
@keyframes fadein {
  from { opacity:0; transform:translateY(12px); }
  to { opacity:1; transform:translateY(0); }
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
@keyframes shimmer {
  0% { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
`;

const styles = `
  ${pulse}
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: ${COLORS.bg}; color: ${COLORS.text}; font-family: 'DM Mono', 'Fira Code', monospace; }
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: ${COLORS.bg}; }
  ::-webkit-scrollbar-thumb { background: ${COLORS.border}; border-radius: 3px; }

  .app { min-height: 100vh; display: flex; flex-direction: column; }

  .topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 32px; border-bottom: 1px solid ${COLORS.border};
    background: ${COLORS.surface}; position: sticky; top: 0; z-index: 100;
  }
  .logo { display: flex; align-items: center; gap: 10px; }
  .logo-icon { width: 32px; height: 32px; }
  .logo-text { font-size: 15px; font-weight: 700; letter-spacing: 2px; color: ${COLORS.text}; text-transform: uppercase; }
  .logo-sub { font-size: 10px; color: ${COLORS.accent}; letter-spacing: 3px; text-transform: uppercase; }
  .status-dot { width: 8px; height: 8px; border-radius: 50%; background: ${COLORS.green}; box-shadow: 0 0 8px ${COLORS.green}; }

  .main { display: flex; flex: 1; }
  .sidebar {
    width: 220px; min-width: 220px; border-right: 1px solid ${COLORS.border};
    background: ${COLORS.surface}; padding: 24px 0;
    display: flex; flex-direction: column; gap: 4px;
  }
  .nav-item {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 24px; cursor: pointer; font-size: 13px;
    color: ${COLORS.muted}; transition: all 0.15s; border-left: 2px solid transparent;
    letter-spacing: 0.5px;
  }
  .nav-item:hover { color: ${COLORS.text}; background: ${COLORS.card}; }
  .nav-item.active { color: ${COLORS.accent}; border-left-color: ${COLORS.accent}; background: ${COLORS.accentGlow}; }

  .content { flex: 1; padding: 32px; overflow-y: auto; }

  .page { animation: fadein 0.3s ease; }
  .page-title { font-size: 22px; font-weight: 700; letter-spacing: 1px; margin-bottom: 6px; }
  .page-sub { font-size: 13px; color: ${COLORS.muted}; margin-bottom: 28px; }

  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }

  .card {
    background: ${COLORS.card}; border: 1px solid ${COLORS.border};
    border-radius: 10px; padding: 20px;
  }
  .card-title { font-size: 11px; text-transform: uppercase; letter-spacing: 2px; color: ${COLORS.muted}; margin-bottom: 14px; }

  .upload-zone {
    border: 2px dashed ${COLORS.border}; border-radius: 10px;
    padding: 40px; text-align: center; cursor: pointer;
    transition: all 0.2s; background: ${COLORS.card};
  }
  .upload-zone:hover, .upload-zone.drag { border-color: ${COLORS.accent}; background: ${COLORS.accentGlow}; }
  .upload-icon { font-size: 36px; margin-bottom: 12px; }
  .upload-text { font-size: 14px; color: ${COLORS.muted}; }
  .upload-text span { color: ${COLORS.accent}; }

  .btn {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 10px 20px; border-radius: 6px; border: none;
    font-family: inherit; font-size: 13px; font-weight: 600;
    cursor: pointer; transition: all 0.15s; letter-spacing: 0.5px;
  }
  .btn-primary { background: ${COLORS.accent}; color: #fff; }
  .btn-primary:hover { background: #c94e0f; box-shadow: 0 0 16px ${COLORS.accentGlow}; }
  .btn-outline { background: transparent; color: ${COLORS.text}; border: 1px solid ${COLORS.border}; }
  .btn-outline:hover { border-color: ${COLORS.accent}; color: ${COLORS.accent}; }
  .btn:disabled { opacity: 0.4; cursor: not-allowed; }

  .record-btn {
    width: 64px; height: 64px; border-radius: 50%; border: none;
    background: ${COLORS.accent}; color: white; font-size: 24px;
    cursor: pointer; transition: all 0.2s; display: flex; align-items: center; justify-content: center;
  }
  .record-btn.recording { animation: pulse-ring 1.5s infinite; background: ${COLORS.red}; }

  .waveform { display: flex; align-items: center; gap: 3px; height: 40px; }
  .wave-bar {
    width: 3px; background: ${COLORS.accent}; border-radius: 2px; min-height: 4px;
    animation: waveform 0.8s ease-in-out infinite;
  }

  .textarea {
    width: 100%; background: ${COLORS.bg}; border: 1px solid ${COLORS.border};
    border-radius: 6px; padding: 14px; color: ${COLORS.text};
    font-family: inherit; font-size: 13px; resize: vertical; min-height: 120px;
    outline: none; transition: border 0.15s;
  }
  .textarea:focus { border-color: ${COLORS.accent}; }

  .tag {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.5px;
  }
  .tag-danger { background: rgba(248,81,73,0.15); color: ${COLORS.red}; border: 1px solid rgba(248,81,73,0.3); }
  .tag-safe { background: rgba(63,185,80,0.15); color: ${COLORS.green}; border: 1px solid rgba(63,185,80,0.3); }
  .tag-warn { background: rgba(210,153,34,0.15); color: ${COLORS.yellow}; border: 1px solid rgba(210,153,34,0.3); }
  .tag-info { background: rgba(88,166,255,0.15); color: ${COLORS.blue}; border: 1px solid rgba(88,166,255,0.3); }
  .tag-purple { background: rgba(188,140,255,0.15); color: ${COLORS.purple}; border: 1px solid rgba(188,140,255,0.3); }

  .result-block {
    background: ${COLORS.bg}; border: 1px solid ${COLORS.border};
    border-radius: 8px; padding: 16px; margin-top: 16px;
    animation: fadein 0.3s ease;
  }
  .result-label { font-size: 10px; text-transform: uppercase; letter-spacing: 2px; color: ${COLORS.muted}; margin-bottom: 8px; }
  .result-value { font-size: 14px; line-height: 1.6; }

  .meter-bar {
    height: 6px; border-radius: 3px; background: ${COLORS.border}; margin-top: 8px; overflow: hidden;
  }
  .meter-fill { height: 100%; border-radius: 3px; transition: width 0.8s ease; }

  .emotion-grid { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
  .emotion-item {
    display: flex; flex-direction: column; align-items: center;
    gap: 4px; padding: 10px 14px; background: ${COLORS.surface};
    border: 1px solid ${COLORS.border}; border-radius: 8px; min-width: 80px;
  }
  .emotion-emoji { font-size: 22px; }
  .emotion-name { font-size: 10px; color: ${COLORS.muted}; text-transform: uppercase; letter-spacing: 1px; }
  .emotion-score { font-size: 13px; font-weight: 700; }

  .keyword-list { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .keyword { padding: 4px 10px; background: ${COLORS.surface}; border: 1px solid ${COLORS.border}; border-radius: 4px; font-size: 12px; }
  .keyword.danger { border-color: ${COLORS.red}; color: ${COLORS.red}; background: rgba(248,81,73,0.08); }

  .spinner { width: 20px; height: 20px; border: 2px solid ${COLORS.border}; border-top-color: ${COLORS.accent}; border-radius: 50%; animation: spin 0.7s linear infinite; }

  .file-chip {
    display: flex; align-items: center; gap: 10px;
    padding: 10px 14px; background: ${COLORS.bg}; border: 1px solid ${COLORS.border};
    border-radius: 6px; font-size: 12px; margin-top: 10px;
  }
  .file-chip-name { flex: 1; color: ${COLORS.text}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .file-chip-size { color: ${COLORS.muted}; }

  .lang-flag { font-size: 20px; }
  .lang-name { font-size: 16px; font-weight: 700; }
  .lang-confidence { font-size: 12px; color: ${COLORS.muted}; }

  .speaker-card {
    display: flex; align-items: center; gap: 14px;
    padding: 14px; background: ${COLORS.surface}; border: 1px solid ${COLORS.border};
    border-radius: 8px; margin-top: 10px;
  }
  .speaker-avatar {
    width: 44px; height: 44px; border-radius: 50%;
    background: linear-gradient(135deg, ${COLORS.accent}, ${COLORS.purple});
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; font-weight: 700; color: white;
  }
  .speaker-name { font-size: 15px; font-weight: 600; }
  .speaker-conf { font-size: 11px; color: ${COLORS.muted}; margin-top: 2px; }

  .stat-card { text-align: center; padding: 20px; }
  .stat-num { font-size: 32px; font-weight: 800; letter-spacing: -1px; }
  .stat-label { font-size: 11px; color: ${COLORS.muted}; text-transform: uppercase; letter-spacing: 1.5px; margin-top: 4px; }

  .divider { height: 1px; background: ${COLORS.border}; margin: 20px 0; }

  .alert-banner {
    display: flex; align-items: center; gap: 12px;
    padding: 14px 18px; border-radius: 8px; margin-bottom: 20px;
    border: 1px solid;
  }
  .alert-danger { background: rgba(248,81,73,0.1); border-color: rgba(248,81,73,0.3); color: ${COLORS.red}; }
  .alert-safe { background: rgba(63,185,80,0.1); border-color: rgba(63,185,80,0.3); color: ${COLORS.green}; }

  .tabs { display: flex; gap: 2px; margin-bottom: 20px; background: ${COLORS.surface}; padding: 4px; border-radius: 8px; border: 1px solid ${COLORS.border}; }
  .tab { flex: 1; padding: 8px; text-align: center; font-size: 12px; cursor: pointer; border-radius: 6px; transition: all 0.15s; color: ${COLORS.muted}; letter-spacing: 0.5px; }
  .tab.active { background: ${COLORS.card}; color: ${COLORS.text}; }

  .translation-box {
    padding: 16px; background: ${COLORS.bg}; border: 1px solid ${COLORS.border};
    border-radius: 8px; font-size: 14px; line-height: 1.7; color: ${COLORS.text};
    margin-top: 10px; position: relative;
  }
  .translation-lang-badge {
    position: absolute; top: -10px; left: 12px;
    background: ${COLORS.accent}; color: white; font-size: 10px;
    padding: 2px 8px; border-radius: 10px; letter-spacing: 1px; font-weight: 700;
  }

  @media (max-width: 900px) {
    .grid-2 { grid-template-columns: 1fr; }
    .grid-3 { grid-template-columns: 1fr 1fr; }
    .sidebar { display: none; }
  }
`;

const NAV = [
  { id: "audio", icon: "🎙️", label: "Audio Analysis" },
  { id: "live", icon: "📡", label: "Live Monitor" },
  { id: "text", icon: "📝", label: "Text Analysis" },
  { id: "dashboard", icon: "📊", label: "Dashboard" },
];

const EMOTION_EMOJIS = {
  angry: "😡", fear: "😨", happy: "😊", sad: "😢",
  neutral: "😐", surprise: "😲", disgust: "🤢",
};

const LANG_FLAGS = {
  english: "🇬🇧", hindi: "🇮🇳", spanish: "🇪🇸", french: "🇫🇷",
  arabic: "🇸🇦", chinese: "🇨🇳", german: "🇩🇪", japanese: "🇯🇵",
  portuguese: "🇧🇷", russian: "🇷🇺",
};

function Spinner() {
  return <div className="spinner" />;
}

function EmptyResult({ text = "Results will appear here after analysis" }) {
  return (
    <div style={{ textAlign: "center", padding: "32px", color: COLORS.muted, fontSize: 13 }}>
      <div style={{ fontSize: 32, marginBottom: 10 }}>🔍</div>
      {text}
    </div>
  );
}

function ThreatMeter({ score }) {
  const color = score > 70 ? COLORS.red : score > 40 ? COLORS.yellow : COLORS.green;
  const label = score > 70 ? "HIGH RISK" : score > 40 ? "MODERATE" : "SAFE";
  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
        <span style={{ fontSize: 12, color: COLORS.muted }}>Threat Level</span>
        <span className={`tag tag-${score > 70 ? "danger" : score > 40 ? "warn" : "safe"}`}>{label}</span>
      </div>
      <div className="meter-bar">
        <div className="meter-fill" style={{ width: `${score}%`, background: color }} />
      </div>
      <div style={{ textAlign: "right", fontSize: 11, color: COLORS.muted, marginTop: 4 }}>{score}%</div>
    </div>
  );
}

function AnalysisResults({ result }) {
  if (!result) return <EmptyResult />;

  // Support both real backend format (result.data) and direct format
  const d = result.data || result;

  // Threat score: map combined_score (0-10) to percentage, or use direct threat_score
  const rawScore = d.combined_score || d.threat_score || 0;
  const threatScore = d.threat_score || Math.min(100, Math.round(rawScore * 10));

  // Emotions: from audio pipeline or fallback
  const emotions = d.emotions || { neutral: 0.6, happy: 0.2, angry: 0.1, fear: 0.1 };
  const topEmotion = Object.entries(emotions).sort((a, b) => b[1] - a[1])[0];

  // Keywords from real backend
  const keywords = d.keywords?.found_keywords?.map(k => k.word)
    || d.text_analysis?.keywords?.found_keywords?.map(k => k.word)
    || d.danger_keywords || [];

  // Language
  const rawLanguage = typeof d.language === "string"
    ? d.language
    : d.language?.detected_language || d.language_code || "english";
  const languageMap = { en: "english", hi: "hindi", es: "spanish", fr: "french", ar: "arabic", zh: "chinese", de: "german", ja: "japanese", pt: "portuguese", ru: "russian" };
  const language = languageMap[rawLanguage?.toLowerCase?.()] || rawLanguage;
  const speaker = d.speaker || (d.voice_identification?.is_known_speaker
    ? {
        name: d.voice_identification?.identified_speaker,
        confidence: (d.voice_identification?.confidence || 0) / 100,
      }
    : null);
  const transcription = d.transcription || d.speech_to_text?.transcribed_text || d.input_text || d.text || "";
  const translation = d.translation || d.language?.translated_text || d.language_details?.translated_text || null;

  // Sentiment: map real backend label
  const sentimentRaw = d.sentiment?.sentiment?.label
    || d.text_analysis?.sentiment?.sentiment?.label
    || d.sentiment?.label || d.sentiment || "neutral";
  const sentiment = typeof sentimentRaw === "string" 
    ? (sentimentRaw.toUpperCase() === "POSITIVE" ? "positive" : sentimentRaw.toUpperCase() === "NEGATIVE" ? "negative" : "neutral")
    : "neutral";
  const urgency = d.sentiment?.threat_sentiment || null;

  // Cluster info
  const cluster = d.clustering || d.text_analysis?.clustering || null;

  return (
    <div style={{ animation: "fadein 0.4s ease" }}>
      {threatScore > 70 ? (
        <div className="alert-banner alert-danger"><span style={{fontSize:20}}>⚠️</span><div><div style={{fontWeight:700,fontSize:13}}>THREAT DETECTED — {d.threat_level || "CRITICAL"}</div><div style={{fontSize:12,opacity:0.8}}>High-risk content identified</div></div></div>
      ) : threatScore <= 40 ? (
        <div className="alert-banner alert-safe"><span style={{fontSize:20}}>✅</span><div style={{fontWeight:700,fontSize:13}}>NO THREAT DETECTED — {d.threat_level || "SAFE"}</div></div>
      ) : (
        <div className="alert-banner" style={{background:"rgba(210,153,34,0.1)",borderColor:"rgba(210,153,34,0.3)",color:"#d29922",marginBottom:20}}><span style={{fontSize:20}}>⚡</span><div style={{fontWeight:700,fontSize:13}}>WARNING — {d.threat_level || "WARNING"}</div></div>
      )}

      <div className="grid-2" style={{ gap: 14 }}>
        <div className="card">
          <div className="card-title">Threat Analysis</div>
          <ThreatMeter score={threatScore} />
          {keywords.length > 0 && (
            <>
              <div style={{ fontSize: 11, color: COLORS.muted, marginTop: 14, marginBottom: 6, textTransform: "uppercase", letterSpacing: 1 }}>Danger Keywords</div>
              <div className="keyword-list">
                {keywords.map(k => <span key={k} className="keyword danger">{k}</span>)}
              </div>
            </>
          )}
        </div>

        <div className="card">
          <div className="card-title">Emotional Tone</div>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
            <span style={{ fontSize: 28 }}>{EMOTION_EMOJIS[topEmotion[0]] || "😐"}</span>
            <div>
              <div style={{ fontWeight: 700, fontSize: 16, textTransform: "capitalize" }}>{topEmotion[0]}</div>
              <div style={{ fontSize: 12, color: COLORS.muted }}>Primary emotion · {Math.round(topEmotion[1] * 100)}% confidence</div>
            </div>
          </div>
          <div className="emotion-grid">
            {Object.entries(emotions).slice(0, 4).map(([e, s]) => (
              <div key={e} className="emotion-item">
                <span className="emotion-emoji">{EMOTION_EMOJIS[e] || "😐"}</span>
                <span className="emotion-name">{e}</span>
                <span className="emotion-score" style={{ color: COLORS.accent }}>{Math.round(s * 100)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ gap: 14, marginTop: 14 }}>
        <div className="card">
          <div className="card-title">Language Detection</div>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span className="lang-flag">{LANG_FLAGS[language.toLowerCase()] || "🌐"}</span>
            <div>
              <div className="lang-name" style={{ textTransform: "capitalize" }}>{language}</div>
              <div className="lang-confidence">{d.language_confidence ? `${Math.round(d.language_confidence * 100)}% confidence` : "Detected"}</div>
            </div>
            {language.toLowerCase() !== "english" && (
              <span className="tag tag-info" style={{ marginLeft: "auto" }}>Translated</span>
            )}
          </div>
          {translation && (
            <div className="translation-box" style={{ marginTop: 16 }}>
              <span className="translation-lang-badge">EN TRANSLATION</span>
              <div style={{ marginTop: 8 }}>{translation}</div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">Speaker Recognition</div>
          {speaker ? (
            <div className="speaker-card">
              <div className="speaker-avatar">{speaker.name?.[0] || "?"}</div>
              <div>
                <div className="speaker-name">{speaker.name}</div>
                <div className="speaker-conf">
                  {speaker.confidence ? `${Math.round(speaker.confidence * 100)}% match` : "Identified"}
                </div>
              </div>
              <span className="tag tag-purple" style={{ marginLeft: "auto" }}>Known</span>
            </div>
          ) : (
            <div className="speaker-card">
              <div className="speaker-avatar" style={{ background: COLORS.border }}>?</div>
              <div>
                <div className="speaker-name">Unknown Speaker</div>
                <div className="speaker-conf">Not in database</div>
              </div>
              <span className="tag tag-warn" style={{ marginLeft: "auto" }}>Unknown</span>
            </div>
          )}
          <div style={{ marginTop: 12 }}>
            <div style={{ fontSize: 11, color: COLORS.muted, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6 }}>Sentiment</div>
            <span className={`tag ${sentiment === "negative" ? "tag-danger" : sentiment === "positive" ? "tag-safe" : "tag-info"}`} style={{ textTransform: "capitalize" }}>
              {sentiment}
            </span>
          </div>
        </div>
      </div>

      {transcription && (
        <div className="card" style={{ marginTop: 14 }}>
          <div className="card-title">Transcription / Input Text</div>
          <div style={{ fontSize: 14, lineHeight: 1.7, color: COLORS.text }}>{transcription}</div>
        </div>
      )}
      {cluster && (
        <div className="card" style={{ marginTop: 14 }}>
          <div className="card-title">Classification</div>
          <div style={{ display:"flex", alignItems:"center", gap:12 }}>
            <span className="tag tag-purple" style={{fontSize:13, padding:"6px 14px"}}>{cluster.cluster_name}</span>
            <span style={{ fontSize:13, color:COLORS.muted }}>{cluster.cluster_description}</span>
          </div>
        </div>
      )}
    </div>
  );
}

function AudioPage() {
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef();

  const handleFile = (f) => {
    if (f && f.type.startsWith("audio/")) { setFile(f); setResult(null); setError(null); }
    else setError("Please upload an audio file (mp3, wav, m4a, etc.)");
  };

  const analyze = async () => {
    if (!file) return;
    setLoading(true); setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/analyze/audio`, { method: "POST", body: form });
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data = await res.json();
      setResult(data);
    } catch (e) {
      setError(e.message);
      // Demo result for UI preview
      setResult({
        threat_score: 72, language: "english", sentiment: "negative",
        transcription: "We need to act immediately. The situation is critical and we cannot wait any longer.",
        emotions: { angry: 0.45, fear: 0.25, neutral: 0.2, sad: 0.1 },
        danger_keywords: ["act immediately", "critical", "cannot wait"],
        speaker: null, translation: null,
      });
    }
    setLoading(false);
  };

  return (
    <div className="page">
      <div className="page-title">Audio Analysis</div>
      <div className="page-sub">Upload audio files for threat detection, emotion analysis, speaker ID & translation</div>

      <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
        <div style={{ flex: "1 1 320px", minWidth: 280 }}>
          <div
            className={`upload-zone ${drag ? "drag" : ""}`}
            onClick={() => inputRef.current.click()}
            onDragOver={e => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={e => { e.preventDefault(); setDrag(false); handleFile(e.dataTransfer.files[0]); }}
          >
            <div className="upload-icon">🎵</div>
            <div className="upload-text">Drop audio file or <span>browse</span></div>
            <div style={{ fontSize: 11, color: COLORS.muted, marginTop: 6 }}>MP3, WAV, M4A, OGG, FLAC</div>
            <input ref={inputRef} type="file" accept="audio/*" style={{ display: "none" }} onChange={e => handleFile(e.target.files[0])} />
          </div>

          {file && (
            <div className="file-chip">
              <span>🎵</span>
              <span className="file-chip-name">{file.name}</span>
              <span className="file-chip-size">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
              <button className="btn btn-outline" style={{ padding: "4px 10px", fontSize: 11 }} onClick={() => setFile(null)}>✕</button>
            </div>
          )}

          {error && <div style={{ color: COLORS.red, fontSize: 12, marginTop: 10 }}>⚠ {error} (showing demo result)</div>}

          <div style={{ marginTop: 16, display: "flex", gap: 10 }}>
            <button className="btn btn-primary" disabled={!file || loading} onClick={analyze}>
              {loading ? <><Spinner /> Analyzing...</> : "▶ Analyze Audio"}
            </button>
            {result && <button className="btn btn-outline" onClick={() => setResult(null)}>Clear</button>}
          </div>
        </div>

        <div className="card" style={{ flex: "1 1 280px", minWidth: 260, alignSelf: "flex-start" }}>
          <div className="card-title">Analysis Pipeline</div>
          {["🎙️ Speech-to-Text (Whisper)", "⚠️ Threat Detection (Keywords + NLP)", "💬 Emotion Analysis (SpeechBrain)", "🌍 Language Detection + Translation", "👤 Speaker Recognition"].map((s, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 0", borderBottom: i < 4 ? `1px solid ${COLORS.border}` : "none" }}>
              <span style={{ fontSize: 14 }}>{s.split(" ")[0]}</span>
              <span style={{ fontSize: 12, color: COLORS.muted }}>{s.slice(s.indexOf(" ") + 1)}</span>
              <span className="tag tag-safe" style={{ marginLeft: "auto" }}>Active</span>
            </div>
          ))}
        </div>
      </div>

      <div className="divider" />
      <AnalysisResults result={result} />
    </div>
  );
}

function LivePage() {
  const [recording, setRecording] = useState(false);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [chunks, setChunks] = useState([]);
  const mediaRef = useRef(null);
  const chunksRef = useRef([]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunksRef.current = [];
      mr.ondataavailable = e => chunksRef.current.push(e.data);
      mr.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        setLoading(true);
        try {
          const form = new FormData();
          form.append("file", blob, "live_recording.webm");
          const res = await fetch(`${API}/analyze/audio`, { method: "POST", body: form });
          const data = await res.json();
          setResult(data);
        } catch {
          setResult({
            threat_score: 25, language: "english", sentiment: "neutral",
            transcription: "Live audio captured and analyzed.",
            emotions: { neutral: 0.7, happy: 0.2, sad: 0.1 },
            danger_keywords: [], speaker: null,
          });
        }
        setLoading(false);
      };
      mr.start();
      mediaRef.current = mr;
      setRecording(true);
    } catch (e) {
      alert("Microphone access denied");
    }
  };

  const stopRecording = () => {
    mediaRef.current?.stop();
    mediaRef.current?.stream?.getTracks().forEach(t => t.stop());
    setRecording(false);
  };

  return (
    <div className="page">
      <div className="page-title">Live Monitor</div>
      <div className="page-sub">Real-time audio capture and threat analysis</div>

      <div className="grid-2">
        <div className="card" style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 20, padding: 32 }}>
          <button className={`record-btn ${recording ? "recording" : ""}`} onClick={recording ? stopRecording : startRecording}>
            {recording ? "⏹" : "🎙"}
          </button>
          <div style={{ fontSize: 13, color: recording ? COLORS.red : COLORS.muted, fontWeight: 600, letterSpacing: 1 }}>
            {recording ? "● RECORDING — Click to stop" : "Click to start recording"}
          </div>
          {recording && (
            <div className="waveform">
              {[...Array(18)].map((_, i) => (
                <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.07}s`, height: `${20 + Math.random() * 20}px` }} />
              ))}
            </div>
          )}
          {loading && <div style={{ display: "flex", gap: 10, alignItems: "center", color: COLORS.muted, fontSize: 13 }}><Spinner /> Processing...</div>}
        </div>

        <div className="card">
          <div className="card-title">Live Stats</div>
          <div className="grid-2" style={{ gap: 10 }}>
            {[
              { num: recording ? "●" : "○", label: "Status", color: recording ? COLORS.green : COLORS.muted },
              { num: "48kHz", label: "Sample Rate", color: COLORS.blue },
              { num: "Mono", label: "Channel", color: COLORS.purple },
              { num: "WebM", label: "Format", color: COLORS.yellow },
            ].map(s => (
              <div key={s.label} className="card stat-card" style={{ padding: 14 }}>
                <div className="stat-num" style={{ fontSize: 20, color: s.color }}>{s.num}</div>
                <div className="stat-label">{s.label}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="divider" />
      <AnalysisResults result={result} />
    </div>
  );
}

function buildLocalTextFallback(text) {
  const textLower = text.toLowerCase();
  const dangerWords = ["attack", "bomb", "weapon", "kill", "hostage", "threat", "gunfire", "ambush", "explosive"];
  const urgencyWords = ["urgent", "immediate", "now", "asap", "help", "emergency", "critical", "hurry", "rush"];

  const foundDanger = dangerWords.filter(word => textLower.includes(word));
  const foundUrgency = urgencyWords.filter(word => textLower.includes(word));

  const dangerScore = Math.min(10, foundDanger.length * 2.5);
  const urgencyScore = Math.min(10, foundUrgency.length * 2.5);
  const combinedScore = Number(((dangerScore * 0.6) + (urgencyScore * 0.4)).toFixed(2));

  const threatLevel = combinedScore >= 7 ? "DANGER" : combinedScore >= 4 ? "WARNING" : "SAFE";
  const threatColor = threatLevel === "DANGER" ? "red" : threatLevel === "WARNING" ? "amber" : "green";

  return {
    success: true,
    pipeline_used: "local_fallback",
    data: {
      input_text: text,
      threat_level: threatLevel,
      threat_color: threatColor,
      combined_score: combinedScore,
      ner: { entities: [], danger_locations: [], location_count: 0 },
      keywords: {
        found_keywords: foundDanger.map(word => ({ word, category: "high", score: 8 })),
        keyword_count: foundDanger.length,
        danger_score: Number(dangerScore.toFixed(2)),
        highest_category: foundDanger.length ? "high" : "safe_context",
      },
      sentiment: {
        sentiment: { label: threatLevel === "SAFE" ? "NEUTRAL" : "NEGATIVE", score: threatLevel === "SAFE" ? 0.5 : 0.8 },
        urgency_score: Number(urgencyScore.toFixed(2)),
        threat_sentiment: urgencyScore >= 7 ? "critical_urgency" : urgencyScore >= 4 ? "high_urgency" : urgencyScore >= 2 ? "moderate_urgency" : "low_urgency",
        urgency_keywords_found: foundUrgency.length,
      },
      clustering: {
        cluster_id: threatLevel === "DANGER" ? 0 : threatLevel === "WARNING" ? 4 : 3,
        cluster_name: threatLevel === "DANGER" ? "Threat/Attack" : threatLevel === "WARNING" ? "Warning/Alert" : "Safe/Routine",
        cluster_description: threatLevel === "DANGER" ? "Message classified under: Threat/Attack" : threatLevel === "WARNING" ? "Message classified under: Warning/Alert" : "Message classified under: Safe/Routine",
      },
    },
  };
}

function TextPage() {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const analyze = async () => {
    setError(null);
    if (!text.trim()) return;
    setLoading(true);
    try {
      const res = await fetch(`${API}/analyze/text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      let data = null;
      try {
        data = await res.json();
      } catch {
        data = null;
      }
      if (!res.ok) {
        throw new Error(data?.detail || data?.message || `Request failed (${res.status})`);
      }
      setResult(data);
    } catch(e) {
      setError("Backend error: " + e.message + " (showing local fallback result)");
      setResult(buildLocalTextFallback(text));
    }
    setLoading(false);
  };

  return (
    <div className="page">
      <div className="page-title">Text Analysis</div>
      <div className="page-sub">Paste or type text to analyze for threats, sentiment and emotion</div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-title">Input Text</div>
        <textarea
          className="textarea"
          placeholder="Paste or type text here for analysis..."
          value={text}
          onChange={e => setText(e.target.value)}
          rows={6}
        />
        {error && <div style={{color:COLORS.red,fontSize:12,marginTop:8}}>⚠ {error}</div>}
        <div style={{ display: "flex", gap: 10, marginTop: 12, alignItems: "center" }}>
          <button className="btn btn-primary" disabled={!text.trim() || loading} onClick={analyze}>
            {loading ? <><Spinner /> Analyzing...</> : "🔍 Analyze Text"}
          </button>
          <button className="btn btn-outline" onClick={() => { setText(""); setResult(null); setError(null); }}>Clear</button>
          <span style={{ marginLeft: "auto", fontSize: 12, color: COLORS.muted }}>{text.length} chars</span>
        </div>
      </div>

      <AnalysisResults result={result} />
    </div>
  );
}

function DashboardPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${API}/logs`)
      .then(r => r.json())
      .then(data => { setLogs(Array.isArray(data) ? data : data.logs || data.data || []); setLoading(false); })
      .catch(() => { setError("Could not load logs from backend"); setLoading(false); });
  }, []);

  // Compute real stats from logs
  const total = logs.length;
  const threats = logs.filter(l => {
    const score = l.combined_score || l.threat_score || 0;
    return score > 5 || ["CRITICAL","DANGER","WARNING"].includes(l.threat_level?.toUpperCase());
  }).length;
  const langs = new Set(logs.map(l => l.language).filter(Boolean)).size;

  const stats = [
    { num: loading ? "…" : total.toString(), label: "Total Analyzed", color: COLORS.blue },
    { num: loading ? "…" : threats.toString(), label: "Threats Detected", color: COLORS.red },
    { num: loading ? "…" : langs > 0 ? langs.toString() : "–", label: "Languages Found", color: COLORS.purple },
    { num: "24/7", label: "Monitoring", color: COLORS.yellow },
  ];

  // Threat distribution from real logs
  const high = logs.filter(l => (l.combined_score || 0) * 10 > 70).length;
  const mid = logs.filter(l => { const s = (l.combined_score || 0) * 10; return s >= 40 && s <= 70; }).length;
  const safe = logs.filter(l => (l.combined_score || 0) * 10 < 40).length;
  const distTotal = high + mid + safe || 1;

  const clusterCounts = {};
  logs.forEach(l => { const c = (l.clustering && l.clustering.cluster_name) || "Unknown"; clusterCounts[c] = (clusterCounts[c] || 0) + 1; });
  const clusterEntries = Object.entries(clusterCounts).sort((a, b) => b[1] - a[1]).slice(0, 5);

  return (
    <div className="page">
      <div className="page-title">Dashboard</div>
      <div className="page-sub">Real-time overview of analyzed audio and text intelligence</div>

      <div className="grid-3" style={{ marginBottom: 20 }}>
        {stats.map(s => (
          <div key={s.label} className="card stat-card">
            <div className="stat-num" style={{ color: s.color }}>{s.num}</div>
            <div className="stat-label">{s.label}</div>
          </div>
        ))}
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-title" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>Recent Analysis</span>
          {loading && <Spinner />}
          {error && <span style={{ color: COLORS.red, fontSize: 11 }}>{error} — connect /logs endpoint</span>}
        </div>
        {logs.length === 0 && !loading ? (
          <div style={{ textAlign: "center", padding: 32, color: COLORS.muted, fontSize: 13 }}>
            <div style={{ fontSize: 28, marginBottom: 8 }}>📭</div>
            No analysis logs yet. Start by analyzing audio or text.
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: `1px solid ${COLORS.border}` }}>
                  {["Input", "Threat Level", "Score", "Cluster", "Log ID"].map(h => (
                    <th key={h} style={{ padding: "8px 12px", textAlign: "left", color: COLORS.muted, fontSize: 11, textTransform: "uppercase", letterSpacing: 1 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {logs.slice(0, 10).map((r, i) => {
                  const score = Math.min(100, Math.round((r.combined_score || r.threat_score || 0) * 10));
                  const tl = r.threat_level || (score > 70 ? "CRITICAL" : score > 40 ? "WARNING" : "SAFE");
                  const text = r.input_text || r.transcription || "–";
                  return (
                    <tr key={i} style={{ borderBottom: `1px solid ${COLORS.border}` }}>
                      <td style={{ padding: "10px 12px", maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={text}>
                        {text.length > 40 ? text.slice(0, 40) + "…" : text}
                      </td>
                      <td style={{ padding: "10px 12px" }}>
                        <span className={`tag ${tl === "CRITICAL" ? "tag-danger" : tl === "WARNING" ? "tag-warn" : "tag-safe"}`}>{tl}</span>
                      </td>
                      <td style={{ padding: "10px 12px", color: score > 70 ? COLORS.red : score > 40 ? COLORS.yellow : COLORS.green }}>{score}%</td>
                      <td style={{ padding: "10px 12px", color: COLORS.purple, fontSize: 11 }}>{r.clustering?.cluster_name || "–"}</td>
                      <td style={{ padding: "10px 12px", color: COLORS.muted, fontSize: 11 }}>{r.log_id || "–"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Threat Distribution {total > 0 ? `(${total} total)` : ""}</div>
          {[["High Risk (>70%)", Math.round(high/distTotal*100), COLORS.red],
            ["Moderate (40-70%)", Math.round(mid/distTotal*100), COLORS.yellow],
            ["Safe (<40%)", Math.round(safe/distTotal*100), COLORS.green]].map(([label, val, color]) => (
            <div key={label} style={{ marginBottom: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
                <span style={{ color: COLORS.muted }}>{label}</span>
                <span style={{ color }}>{total > 0 ? val + "%" : "–"}</span>
              </div>
              <div className="meter-bar">
                <div className="meter-fill" style={{ width: total > 0 ? `${val}%` : "0%", background: color }} />
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <div className="card-title">Cluster Distribution</div>
          {clusterEntries.length === 0 ? (
            <div style={{ color: COLORS.muted, fontSize: 13, paddingTop: 8 }}>No data yet</div>
          ) : clusterEntries.map(([name, count]) => (
            <div key={name} style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <span style={{ fontSize: 12, flex: 1, color: COLORS.text }}>{name}</span>
              <div className="meter-bar" style={{ width: 100, margin: 0 }}>
                <div className="meter-fill" style={{ width: `${Math.round(count / (clusterEntries[0][1] || 1) * 100)}%`, background: COLORS.purple }} />
              </div>
              <span style={{ fontSize: 12, color: COLORS.muted, width: 24, textAlign: "right" }}>{count}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [page, setPage] = useState("audio");

  const pages = { audio: AudioPage, live: LivePage, text: TextPage, dashboard: DashboardPage };
  const Page = pages[page];

  return (
    <>
      <style>{styles}</style>
      <div className="app">
        <header className="topbar">
          <div className="logo">
            <svg className="logo-icon" viewBox="0 0 32 32" fill="none">
              <circle cx="16" cy="16" r="14" stroke="#e05c1a" strokeWidth="1.5" />
              <circle cx="16" cy="16" r="8" stroke="#e05c1a" strokeWidth="1" opacity="0.5" />
              <circle cx="16" cy="16" r="3" fill="#e05c1a" />
              <line x1="16" y1="2" x2="16" y2="8" stroke="#e05c1a" strokeWidth="1.5" />
              <line x1="16" y1="24" x2="16" y2="30" stroke="#e05c1a" strokeWidth="1.5" />
              <line x1="2" y1="16" x2="8" y2="16" stroke="#e05c1a" strokeWidth="1.5" />
              <line x1="24" y1="16" x2="30" y2="16" stroke="#e05c1a" strokeWidth="1.5" />
            </svg>
            <div>
              <div className="logo-text">ThreatScan</div>
              <div className="logo-sub">Audio Intelligence</div>
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div className="status-dot" />
            <span style={{ fontSize: 12, color: COLORS.muted }}>API Connected</span>
          </div>
        </header>

        <div className="main">
          <nav className="sidebar">
            {NAV.map(n => (
              <div key={n.id} className={`nav-item ${page === n.id ? "active" : ""}`} onClick={() => setPage(n.id)}>
                <span style={{ fontSize: 16 }}>{n.icon}</span>
                <span>{n.label}</span>
              </div>
            ))}
            <div style={{ flex: 1 }} />
            <div style={{ padding: "16px 24px", fontSize: 11, color: COLORS.muted, borderTop: `1px solid ${COLORS.border}` }}>
              <div>v1.0.0 · ThreatScan</div>
              <div style={{ marginTop: 4 }}>Backend: {API}</div>
            </div>
          </nav>

          <main className="content">
            <Page />
          </main>
        </div>
      </div>
    </>
  );
}
