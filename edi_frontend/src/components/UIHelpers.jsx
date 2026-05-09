import { useState, useRef, useEffect } from "react";

/* ── Toast Notification ───────────────────────────────────────────────────── */
export function ToastContainer({ toasts, onDismiss }) {
  return (
    <div className="toast-container">
      {toasts.map(t => (
        <div key={t.id} className={`toast toast-${t.type} ${t.exiting ? "exiting" : ""}`}>
          <span style={{ fontSize: 18, flexShrink: 0 }}>
            {t.type === "error" ? "⚠️" : t.type === "warning" ? "⏳" : t.type === "success" ? "✅" : "ℹ️"}
          </span>
          <span style={{ flex: 1 }}>{t.message}</span>
          <button onClick={() => onDismiss(t.id)}
            style={{ background: "none", border: "none", cursor: "pointer", fontSize: 16, opacity: 0.5, padding: 4, color: "inherit" }}>✕</button>
        </div>
      ))}
    </div>
  );
}

/* ── Skeleton Loading Card ────────────────────────────────────────────────── */
export function SkeletonCard({ theme }) {
  const base = theme.skeletonBase;
  const shine = theme.skeletonShine;
  const style = (w, h = 14, mb = 10) => ({
    width: w, height: h, marginBottom: mb, borderRadius: 6,
    background: `linear-gradient(90deg, ${base} 25%, ${shine} 50%, ${base} 75%)`,
    backgroundSize: "200% 100%", animation: "shimmer 1.5s infinite",
  });
  return (
    <div style={{ background: theme.cardBg, border: `1px solid ${theme.cardBorder}`,
      borderRadius: 16, padding: 20, display: "flex", flexDirection: "column", gap: 6,
      backdropFilter: "blur(16px)" }}>
      <div style={style("40%", 10, 12)} />
      <div style={style("100%", 16, 8)} />
      <div style={style("85%", 16, 8)} />
      <div style={style("60%", 16, 0)} />
    </div>
  );
}

/* ── Typing Indicator ─────────────────────────────────────────────────────── */
export function TypingIndicator({ theme }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 14, animation: "slideUp 0.3s ease forwards" }}>
      <div style={{ background: theme.cardBg, border: `1px solid ${theme.cardBorder}`,
        borderRadius: 18, padding: "12px 20px", backdropFilter: "blur(16px)",
        display: "inline-flex", alignItems: "center", gap: 10 }}>
        <div style={{ display: "flex", gap: 5 }}>
          {[0, 0.15, 0.3].map((d, i) => (
            <div key={i} className="typing-dot" style={{ animationDelay: `${d}s` }} />
          ))}
        </div>
        <span style={{ fontSize: 13, color: theme.dim, fontWeight: 500 }}>VoiceSetu is thinking…</span>
      </div>
    </div>
  );
}

/* ── Waveform Audio Player ────────────────────────────────────────────────── */
export function WaveformPlayer({ src, schemeColor, theme }) {
  const audioRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);
  const BARS = 28;

  const heights = useRef(
    Array.from({ length: BARS }, (_, i) => {
      const v = Math.sin(i * 0.7) * 0.3 + Math.sin(i * 1.9 + 0.5) * 0.2 + 0.5;
      return Math.max(0.2, Math.min(1, v));
    })
  ).current;

  useEffect(() => {
    const a = audioRef.current;
    if (!a) return;
    const onPlay = () => setPlaying(true);
    const onPause = () => setPlaying(false);
    const onEnd = () => { setPlaying(false); setProgress(0); };
    const onTime = () => { if (a.duration) setProgress(a.currentTime / a.duration); };
    const onMeta = () => setDuration(a.duration || 0);
    a.addEventListener("play", onPlay);
    a.addEventListener("pause", onPause);
    a.addEventListener("ended", onEnd);
    a.addEventListener("timeupdate", onTime);
    a.addEventListener("loadedmetadata", onMeta);
    return () => {
      a.removeEventListener("play", onPlay);
      a.removeEventListener("pause", onPause);
      a.removeEventListener("ended", onEnd);
      a.removeEventListener("timeupdate", onTime);
      a.removeEventListener("loadedmetadata", onMeta);
    };
  }, []);

  const toggle = () => {
    const a = audioRef.current;
    if (!a) return;
    playing ? a.pause() : a.play();
  };

  const fmt = (s) => {
    if (!s || isNaN(s)) return "0:00";
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, "0")}`;
  };

  const accent = schemeColor || "#f97316";

  return (
    <div style={{ background: theme.cardBg, border: `1px solid ${theme.cardBorder}`,
      borderRadius: 16, padding: 18, backdropFilter: "blur(16px)" }}>
      <div style={{ fontSize: 11, color: theme.mutedText, marginBottom: 12,
        textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 600 }}>🔊 Audio Response</div>
      <audio ref={audioRef} src={src} />
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        <button className="wave-play-btn" onClick={toggle}
          style={{ background: accent, color: "white", boxShadow: `0 4px 16px ${accent}44` }}>
          {playing ? "⏸" : "▶"}
        </button>
        <div style={{ flex: 1, display: "flex", alignItems: "flex-end", gap: 2, height: 36 }}>
          {heights.map((h, i) => {
            const filled = i / BARS <= progress;
            return (
              <div key={i} className={`wave-bar ${playing && filled ? "playing" : ""}`}
                style={{
                  height: `${h * 100}%`,
                  background: filled ? accent : theme.mutedText + "40",
                  flex: 1,
                  animationDelay: playing ? `${i * 0.04}s` : undefined,
                }} />
            );
          })}
        </div>
        <span style={{ fontSize: 11, color: theme.mutedText, fontFamily: "'Space Mono',monospace", flexShrink: 0, minWidth: 65, textAlign: "right" }}>
          {fmt(audioRef.current?.currentTime)} / {fmt(duration)}
        </span>
      </div>
    </div>
  );
}

/* ── Scroll Reveal Wrapper ────────────────────────────────────────────────── */
export function ScrollReveal({ children, delay = 0 }) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      ([e]) => { if (e.isIntersecting) { setVisible(true); obs.disconnect(); } },
      { threshold: 0.08 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  return (
    <div ref={ref} style={{
      opacity: visible ? 1 : 0,
      transform: visible ? "translateY(0)" : "translateY(24px)",
      transition: `opacity 0.55s cubic-bezier(.22,1,.36,1) ${delay}s, transform 0.55s cubic-bezier(.22,1,.36,1) ${delay}s`,
    }}>
      {children}
    </div>
  );
}
