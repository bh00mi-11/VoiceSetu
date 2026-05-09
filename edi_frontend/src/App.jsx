import { useState, useRef, useEffect, useCallback } from "react";
import "./app.css";
import { ToastContainer, SkeletonCard, TypingIndicator, WaveformPlayer, ScrollReveal } from "./components/UIHelpers";

const API = "http://localhost:8000";
const LANGS = [
  { value: "english", label: "English", flag: "🇬🇧" },
  { value: "hindi", label: "हिंदी", flag: "🇮🇳" },
  { value: "marathi", label: "मराठी", flag: "🟠" },
];
const SCHEMES_META = {
  "PM Kisan": { color: "#16a34a", icon: "🌾", desc: "₹6,000/year financial aid to farmer families" },
  "Ladki Bahin Yojana": { color: "#db2777", icon: "👩", desc: "₹1,500/month for women aged 21-65" },
  "MahaDBT": { color: "#2563eb", icon: "🧑‍🌾", desc: "Subsidy for farm machinery, seeds & irrigation" },
};
const QUICK_QS = [
  { t: "How to apply for PM Kisan?", ic: "🌾" },
  { t: "Ladki Bahin Yojana documents?", ic: "📄" },
  { t: "MahaDBT eligibility?", ic: "🧑‍🌾" },
  { t: "Check PM Kisan status", ic: "💰" },
];
const LIGHT = {
  bg: "linear-gradient(160deg,#fdf6ee 0%,#eef2f7 40%,#f0fdf4 100%)",
  headerBg: "linear-gradient(135deg,#1e3a5f,#0f2844)",
  cardBg: "rgba(255,255,255,0.72)", cardBorder: "rgba(255,255,255,0.35)",
  text: "#1e293b", sub: "#475569", muted: "#94a3b8", dim: "#64748b",
  inputBg: "rgba(255,255,255,0.7)", border: "#e2e8f0",
  skeletonBase: "#e2e8f0", skeletonShine: "#f1f5f9",
  userBubble: "linear-gradient(135deg,#1e3a5f,#0f2844)", userText: "#fff",
  langBg: "rgba(255,255,255,0.6)", schemeBg: "rgba(255,255,255,0.7)",
  chipBg: "rgba(255,255,255,0.6)", mutedText: "#94a3b8",
};
const DARK = {
  bg: "linear-gradient(160deg,#0c1222 0%,#1a2332 40%,#0f1a2e 100%)",
  headerBg: "linear-gradient(135deg,#0f1d30,#081425)",
  cardBg: "rgba(30,41,59,0.65)", cardBorder: "rgba(51,65,85,0.4)",
  text: "#f1f5f9", sub: "#cbd5e1", muted: "#64748b", dim: "#94a3b8",
  inputBg: "rgba(30,41,59,0.7)", border: "#334155",
  skeletonBase: "#1e293b", skeletonShine: "#334155",
  userBubble: "linear-gradient(135deg,#f97316,#ea580c)", userText: "#fff",
  langBg: "rgba(30,41,59,0.5)", schemeBg: "rgba(30,41,59,0.5)",
  chipBg: "rgba(30,41,59,0.5)", mutedText: "#64748b",
};

export default function App() {
  const [lang, setLang] = useState("english");
  const [recording, setRecording] = useState(false);
  const [loading, setLoading] = useState(false);
  const [textInput, setTextInput] = useState("");
  const [pulseRing, setPulseRing] = useState(false);
  const [messages, setMessages] = useState([]);
  const [dark, setDark] = useState(() => { try { return localStorage.getItem("vs-dark")==="1"; } catch { return false; } });
  const [fontScale, setFontScale] = useState(() => { try { return parseFloat(localStorage.getItem("vs-fs"))||1; } catch { return 1; } });
  const [toasts, setToasts] = useState([]);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const stoppingRef = useRef(false);
  const langRef = useRef("english");
  const chatEndRef = useRef(null);

  const T = dark ? DARK : LIGHT;

  useEffect(() => { try { localStorage.setItem("vs-dark", dark?"1":"0"); } catch {} }, [dark]);
  useEffect(() => { try { localStorage.setItem("vs-fs", fontScale); } catch {} }, [fontScale]);
  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, loading]);

  const toast = useCallback((msg, type = "error") => {
    const id = Date.now() + Math.random();
    setToasts(p => [...p, { id, message: msg, type }]);
    setTimeout(() => setToasts(p => p.map(t => t.id === id ? { ...t, exiting: true } : t)), 4000);
    setTimeout(() => setToasts(p => p.filter(t => t.id !== id)), 4500);
  }, []);
  const dismissToast = useCallback((id) => {
    setToasts(p => p.map(t => t.id === id ? { ...t, exiting: true } : t));
    setTimeout(() => setToasts(p => p.filter(t => t.id !== id)), 300);
  }, []);

  const setLanguage = (v) => { langRef.current = v; setLang(v); };

  const schemeColor = (s) => SCHEMES_META[s]?.color || "#1e3a5f";

  const b64ToBlob = (b64, type) => {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Blob([bytes], { type });
  };

  const handleResponse = (data) => {
    if (!data.success) { toast(data.error || "Something went wrong."); return; }
    const sd = data.scheme_data || {};
    let audioSrc = null;
    if (data.audio_base64) {
      audioSrc = URL.createObjectURL(b64ToBlob(data.audio_base64, "audio/mp3"));
    }
    setMessages(p => [...p, {
      id: Date.now(), transcript: data.transcript || "", intent: data.intent || "",
      confidence: data.intent_confidence ?? null, responseText: data.response_text || "",
      steps: sd.steps || [], docs: sd.documents_required || [],
      scheme: sd.scheme || "", officialLink: sd.official_link || "",
      audioSrc, ts: new Date(),
    }]);
    if (audioSrc) {
      setTimeout(() => {
        const els = document.querySelectorAll(".wave-play-btn");
        els[els.length - 1]?.click();
      }, 500);
    }
  };

  // ── Recording (unchanged logic) ──
  const startRecording = async () => {
    if (recording || stoppingRef.current) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, sampleRate: 16000, echoCancellation: true, noiseSuppression: true }
      });
      streamRef.current = stream;
      chunksRef.current = [];
      stoppingRef.current = false;
      const types = ["audio/ogg;codecs=opus","audio/webm;codecs=opus","audio/webm","audio/mp4"];
      const mime = types.find(t => MediaRecorder.isTypeSupported(t)) || "";
      const mr = new MediaRecorder(stream, mime ? { mimeType: mime } : {});
      mediaRecorderRef.current = mr;
      mr.ondataavailable = (e) => { if (e.data?.size > 0) chunksRef.current.push(e.data); };
      mr.onstop = async () => {
        streamRef.current?.getTracks().forEach(t => t.stop());
        const chunks = chunksRef.current;
        const total = chunks.reduce((s, c) => s + c.size, 0);
        if (total < 500) { toast("Recording too short — hold for at least 2 seconds.", "warning"); setLoading(false); stoppingRef.current = false; return; }
        const blob = new Blob(chunks, { type: mr.mimeType || mime || "audio/webm" });
        const ext = (mr.mimeType || mime).includes("ogg") ? "audio.ogg" : "audio.webm";
        await sendAudio(blob, ext, langRef.current);
        stoppingRef.current = false;
      };
      mr.start(250);
      setRecording(true);
      setPulseRing(true);
    } catch (e) {
      toast(e.name === "NotAllowedError" ? "Microphone access denied — allow it in browser settings." : `Mic error: ${e.message}`);
    }
  };

  const stopRecording = () => {
    const mr = mediaRecorderRef.current;
    if (!mr || mr.state === "inactive" || stoppingRef.current) return;
    stoppingRef.current = true;
    setRecording(false);
    setPulseRing(false);
    setLoading(true);
    setTimeout(() => { if (mr.state !== "inactive") mr.stop(); }, 300);
  };

  const sendAudio = async (blob, filename, audioLang) => {
    try {
      const fd = new FormData();
      fd.append("audio", blob, filename);
      fd.append("language", audioLang);
      const res = await fetch(`${API}/voice/process`, { method: "POST", body: fd });
      if (!res.ok) { toast(`Server error ${res.status}`); return; }
      handleResponse(await res.json());
    } catch { toast("Cannot reach backend — make sure uvicorn is running on port 8000."); }
    finally { setLoading(false); }
  };

  const sendText = async (direct) => {
    const txt = direct || textInput;
    if (!txt.trim()) return;
    if (!direct) setTextInput("");
    setLoading(true);
    try {
      const res = await fetch(`${API}/voice/text`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: txt, language: lang }),
      });
      handleResponse(await res.json());
    } catch { toast("Cannot reach backend."); }
    finally { setLoading(false); }
  };

  const confColor = (c) => c > 0.8 ? "#16a34a" : c > 0.6 ? "#d97706" : "#dc2626";
  const FONT_SIZES = [{ l: "A−", s: 0.88 }, { l: "A", s: 1 }, { l: "A+", s: 1.15 }];

  return (
    <div className={dark ? "dark" : ""} style={{ minHeight: "100vh", background: T.bg, fontFamily: "'Inter','Noto Sans Devanagari',sans-serif", color: T.text, fontSize: 16 * fontScale, transition: "background 0.4s, color 0.3s" }}>
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
      <div className="tricolor-bar" />

      {/* Header */}
      <header style={{ background: T.headerBg, padding: "14px 24px", display: "flex", alignItems: "center", justifyContent: "space-between", boxShadow: "0 4px 20px rgba(15,40,68,0.25)", transition: "background 0.4s" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 40, height: 40, borderRadius: 12, background: "linear-gradient(135deg,#FF9933,#f97316)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 20, boxShadow: "0 2px 12px rgba(249,115,22,0.35)" }}>🏛️</div>
          <div>
            <div style={{ fontWeight: 800, fontSize: 16, color: "#fff", letterSpacing: 0.5 }}>VoiceSetu</div>
            <div style={{ fontSize: 10, color: "rgba(255,255,255,0.55)", letterSpacing: 0.3 }}>Maharashtra Government Welfare Schemes</div>
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div className="font-toggle">
            {FONT_SIZES.map(f => (
              <button key={f.s} className={fontScale === f.s ? "active" : ""} onClick={() => setFontScale(f.s)} style={{ fontSize: 11 }}>{f.l}</button>
            ))}
          </div>
          <button className="theme-toggle" onClick={() => setDark(d => !d)}>{dark ? "☀️" : "🌙"}</button>
          <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <div style={{ width: 7, height: 7, borderRadius: "50%", background: "#22c55e", boxShadow: "0 0 8px rgba(34,197,94,0.5)" }} />
            <span style={{ fontSize: 10, color: "rgba(255,255,255,0.45)" }}>Online</span>
          </div>
        </div>
      </header>

      <main style={{ maxWidth: 720, margin: "0 auto", padding: "32px 20px 60px" }}>

        {/* Language Selector */}
        <div style={{ marginBottom: 28 }}>
          <div style={{ fontSize: 11, color: T.dim, marginBottom: 10, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600, display: "flex", alignItems: "center", gap: 8 }}>
            <span>🌐</span> Select Language
            <span style={{ color: "#f97316", fontWeight: 700, textTransform: "none", fontSize: 12 }}>— {LANGS.find(l => l.value === lang)?.label}</span>
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            {LANGS.map(l => (
              <button key={l.value} className={`lang-btn ${lang === l.value ? "active" : ""}`}
                onClick={() => setLanguage(l.value)}
                style={{ flex: 1, padding: "12px 10px", textAlign: "center", background: T.langBg, color: T.text }}>
                <span style={{ fontSize: 22, display: "block" }}>{l.flag}</span>
                <div style={{ marginTop: 5, fontWeight: lang === l.value ? 700 : 500, fontSize: 13 }}>{l.label}</div>
                {lang === l.value && <div style={{ fontSize: 8, color: "#f97316", marginTop: 3, fontWeight: 700, letterSpacing: 1 }}>● SELECTED</div>}
              </button>
            ))}
          </div>
        </div>

        {/* Mic */}
        <div style={{ textAlign: "center", marginBottom: 32 }}>
          <div style={{ position: "relative", display: "inline-block" }}>
            {pulseRing && <>
              <div style={{ position: "absolute", inset: -18, borderRadius: "50%", background: "rgba(220,38,38,0.20)", animation: "pulse-ring 1.2s ease-in-out infinite" }} />
              <div style={{ position: "absolute", inset: -36, borderRadius: "50%", background: "rgba(220,38,38,0.08)", animation: "pulse-ring 1.2s ease-in-out infinite 0.3s" }} />
            </>}
            <button className="mic-btn"
              onMouseDown={startRecording} onMouseUp={stopRecording}
              onTouchStart={e => { e.preventDefault(); startRecording(); }}
              onTouchEnd={e => { e.preventDefault(); stopRecording(); }}
              disabled={loading}
              style={{
                width: 100, height: 100, borderRadius: "50%",
                background: recording ? "linear-gradient(135deg,#dc2626,#b91c1c)" : "linear-gradient(135deg,#1e3a5f,#0f2844)",
                border: recording ? "4px solid rgba(220,38,38,0.3)" : "4px solid rgba(255,255,255,0.15)",
                cursor: loading ? "not-allowed" : "pointer", fontSize: 36,
                display: "flex", alignItems: "center", justifyContent: "center",
                boxShadow: recording ? "0 0 50px rgba(220,38,38,0.35)" : "0 8px 40px rgba(15,40,68,0.35)",
                position: "relative",
              }}>
              {loading ? <div style={{ width: 32, height: 32, border: "3px solid rgba(255,255,255,0.25)", borderTopColor: "white", borderRadius: "50%", animation: "spin 0.8s linear infinite" }} />
                : recording ? "⏹" : "🎙️"}
            </button>
          </div>
          <div style={{ marginTop: 14, fontSize: 12, color: recording ? "#dc2626" : T.dim, fontWeight: 500 }}>
            {loading ? "⏳ Processing..." : recording ? `🔴 Recording in ${LANGS.find(l => l.value === lang)?.label}… release to stop` : "Hold to speak"}
          </div>
        </div>

        {/* Text Input */}
        <div style={{ display: "flex", gap: 10, marginBottom: 28 }}>
          <input value={textInput} onChange={e => setTextInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && sendText()}
            placeholder="Or type your question here..."
            className="text-input" style={{ background: T.inputBg, color: T.text, borderColor: T.border }} />
          <button onClick={() => sendText()} disabled={loading || !textInput.trim()} className="send-btn">Send →</button>
        </div>

        {/* Chat Messages */}
        <div className="chat-scroll" style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          {messages.map((m, idx) => {
            const sc = schemeColor(m.scheme);
            return (
              <ScrollReveal key={m.id} delay={0.05}>
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {/* User bubble */}
                  <div className="user-bubble" style={{ background: T.userBubble, color: T.userText, fontStyle: "italic" }}>
                    🗣️ "{m.transcript}"
                    <div style={{ fontSize: 10, opacity: 0.6, marginTop: 6 }}>{m.ts.toLocaleTimeString()}</div>
                  </div>

                  {/* Assistant response */}
                  <div className="assistant-card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    {/* Intent + Score */}
                    <div style={{ display: "flex", gap: 10 }}>
                      <div className="glass-card" style={{ flex: 1, padding: 14, background: T.cardBg, border: `1px solid ${T.cardBorder}` }}>
                        <div style={{ fontSize: 10, color: T.muted, marginBottom: 5, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>🎯 Intent</div>
                        <div style={{ fontWeight: 700, color: sc, fontSize: 14, fontFamily: "'Space Mono',monospace" }}>{m.intent}</div>
                        {m.scheme && <div style={{ fontSize: 11, color: T.dim, marginTop: 5, display: "flex", alignItems: "center", gap: 5 }}>
                          <span style={{ width: 7, height: 7, borderRadius: "50%", background: sc, display: "inline-block" }} />{m.scheme}
                        </div>}
                      </div>
                      {m.confidence !== null && (
                        <div className="glass-card" style={{ padding: 14, minWidth: 90, textAlign: "center", display: "flex", flexDirection: "column", justifyContent: "center", background: T.cardBg, border: `1px solid ${T.cardBorder}` }}>
                          <div style={{ fontSize: 10, color: T.muted, marginBottom: 5, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>Score</div>
                          <div style={{ fontWeight: 800, color: confColor(m.confidence), fontSize: 24, fontFamily: "'Space Mono',monospace" }}>{Math.round(m.confidence * 100)}%</div>
                        </div>
                      )}
                    </div>

                    {/* Response text */}
                    {m.responseText && (
                      <div className="glass-card" style={{ padding: 16, borderLeft: `4px solid ${sc}`, background: T.cardBg, border: `1px solid ${T.cardBorder}`, borderLeftColor: sc, borderLeftWidth: 4 }}>
                        <div style={{ fontSize: 10, color: T.muted, marginBottom: 7, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>💬 Response</div>
                        <div style={{ fontSize: 13, color: T.sub, lineHeight: 1.8 }}>{m.responseText}</div>
                      </div>
                    )}

                    {/* Steps */}
                    {m.steps.length > 0 && (
                      <div className="glass-card" style={{ padding: 16, background: T.cardBg, border: `1px solid ${T.cardBorder}` }}>
                        <div style={{ fontSize: 10, color: T.muted, marginBottom: 12, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>📋 Steps</div>
                        {m.steps.map((step, i) => (
                          <div key={i} style={{ display: "flex", gap: 12, alignItems: "flex-start", marginBottom: 8, padding: "7px 0", borderBottom: i < m.steps.length - 1 ? `1px solid ${T.cardBorder}` : "none" }}>
                            <div className="step-badge" style={{ background: sc }}>{i + 1}</div>
                            <div style={{ fontSize: 13, color: T.sub, lineHeight: 1.6, paddingTop: 3 }}>{step}</div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Documents */}
                    {m.docs.length > 0 && (
                      <div className="glass-card" style={{ padding: 16, background: T.cardBg, border: `1px solid ${T.cardBorder}` }}>
                        <div style={{ fontSize: 10, color: T.muted, marginBottom: 12, textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>📄 Documents Required</div>
                        {m.docs.map((doc, i) => (
                          <div key={i} style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6, padding: "5px 10px", borderRadius: 8, background: dark ? "rgba(255,255,255,0.03)" : "rgba(0,0,0,0.02)" }}>
                            <span style={{ color: sc, fontSize: 15 }}>✓</span>
                            <div style={{ fontSize: 13, color: T.sub }}>{doc}</div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Official Link */}
                    {m.officialLink && (
                      <a href={m.officialLink} target="_blank" rel="noreferrer"
                        style={{ display: "flex", alignItems: "center", gap: 8, background: `${sc}12`, border: `1.5px solid ${sc}33`, borderRadius: 14, padding: "12px 16px", textDecoration: "none", color: sc, fontSize: 13, fontWeight: 600, transition: "all 0.2s" }}>
                        🔗 Visit Official Portal → <span style={{ fontSize: 11, fontWeight: 400, opacity: 0.7 }}>{m.officialLink}</span>
                      </a>
                    )}

                    {/* Audio Waveform */}
                    {m.audioSrc && <WaveformPlayer src={m.audioSrc} schemeColor={sc} theme={T} />}
                  </div>
                </div>
              </ScrollReveal>
            );
          })}

          {/* Typing indicator */}
          {loading && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <SkeletonCard theme={T} />
              <TypingIndicator theme={T} />
            </div>
          )}

          <div ref={chatEndRef} />
        </div>

        {/* Empty State - Scheme Cards + Quick Questions */}
        {messages.length === 0 && !loading && (
          <div style={{ textAlign: "center", padding: "40px 0" }}>
            <div style={{ fontSize: 48, marginBottom: 14, animation: "float 3s ease-in-out infinite" }}>🏛️</div>
            <div style={{ fontSize: 17, fontWeight: 700, color: dark ? "#f1f5f9" : "#1e3a5f", marginBottom: 6 }}>Ask about Government Schemes</div>
            <div style={{ fontSize: 12, color: T.muted, marginBottom: 28 }}>Voice or text — get step-by-step guidance in your language</div>

            {/* Scheme Cards */}
            <div className="scheme-grid" style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 14, marginBottom: 28 }}>
              {Object.entries(SCHEMES_META).map(([name, info], i) => (
                <ScrollReveal key={name} delay={i * 0.1}>
                  <div className="scheme-card" style={{ background: T.schemeBg, "--scheme-color": info.color, border: `1.5px solid ${T.cardBorder}`, backdropFilter: "blur(12px)" }}
                    onClick={() => { setTextInput(`How to apply for ${name}?`); }}>
                    <div style={{ fontSize: 32, marginBottom: 8 }}>{info.icon}</div>
                    <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 5, color: info.color }}>{name}</div>
                    <div style={{ fontSize: 11, color: T.muted, lineHeight: 1.5 }}>{info.desc}</div>
                  </div>
                </ScrollReveal>
              ))}
            </div>

            {/* Quick Questions */}
            <div style={{ fontSize: 11, color: T.muted, marginBottom: 12, textTransform: "uppercase", letterSpacing: 1, fontWeight: 600 }}>Try asking</div>
            <div className="quick-chips-row" style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
              {QUICK_QS.map((q, i) => (
                <button key={i} className="quick-chip"
                  style={{ background: T.chipBg, color: T.text, borderColor: T.border, animationDelay: `${i * 0.08}s`, animation: `chipPop 0.4s cubic-bezier(.22,1,.36,1) ${0.3 + i * 0.08}s both` }}
                  onClick={() => sendText(q.t)}>
                  {q.ic} {q.t}
                </button>
              ))}
            </div>

            <div style={{ display: "flex", justifyContent: "center", gap: 8, marginTop: 28 }}>
              {["#FF9933", "#1e3a5f", "#138808"].map((c, i) => (
                <div key={i} style={{ width: 28, height: 3, borderRadius: 2, background: c }} />
              ))}
            </div>
          </div>
        )}
      </main>

      <footer style={{ textAlign: "center", padding: "18px 16px", borderTop: `1px solid ${T.border}`, color: T.muted, fontSize: 10, transition: "border-color 0.3s" }}>
        VoiceSetu — Empowering citizens through technology 🇮🇳
      </footer>
    </div>
  );
}
