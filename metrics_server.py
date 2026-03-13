import { useState, useEffect, useRef, useCallback } from "react";
import { AreaChart, Area, LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip } from "recharts";

// ── Ubuntu/ROCm Compatibility DB ─────────────────────────────────────────────
const COMPAT_DB = {
  "codellama-70b-instruct":              { status: "ok",   note: "Llama arch — ROCm tam uyumlu" },
  "codellama-70b-python":                { status: "ok",   note: "Llama arch — ROCm tam uyumlu" },
  "codellama-70b-hf":                    { status: "ok",   note: "Llama arch — ROCm tam uyumlu" },
  "opus-v0.5-70b":                       { status: "ok",   note: "Llama arch — ROCm tam uyumlu" },
  "qwen3-30b-a3b-thinking-2507-claude":  { status: "ok",   note: "Qwen3 MoE — ROCm uyumlu (llama.cpp ≥ b4800)" },
  "qwen3-coder-next-reap-48b-a3b":       { status: "warn", note: "⚠ Qwen3-Coder-Next: llama.cpp Feb-4-2026 fix gerekli, eski sürümde loop hatası" },
  "qwen2.5-coder-32b-instruct":          { status: "ok",   note: "Qwen2.5 — ROCm tam uyumlu" },
  "glm-4.7-flash-uncensored":            { status: "warn", note: "⚠ GLM-4.7: deepseek2 arch, llama.cpp ≥ b4600 gerekli" },
  "qwen3-coder-30b":                     { status: "ok",   note: "Qwen3 MoE — ROCm uyumlu" },
  "huihui-qwen3-coder-30b":              { status: "ok",   note: "Qwen3 MoE abliterated — ROCm uyumlu" },
  "glm-4.7-flash-claude-opus":           { status: "warn", note: "⚠ GLM-4.7: deepseek2 arch, llama.cpp ≥ b4600 gerekli" },
  "qwen3-14b-claude":                    { status: "ok",   note: "Qwen3 dense — ROCm tam uyumlu" },
  "qwen3.5-27b-claude":                  { status: "ok",   note: "Qwen3.5 — ROCm uyumlu (llama.cpp ≥ b5100)" },
  "nousresearch/hermes-4-70b":           { status: "ok",   note: "Llama arch — ROCm tam uyumlu" },
  "qwen/qwen3.5-35b-a3b":               { status: "ok",   note: "Qwen3.5 MoE — ROCm uyumlu (llama.cpp ≥ b5100)" },
  "qwen/qwen3-coder-next":              { status: "warn", note: "⚠ Qwen3-Coder-Next Q4: llama.cpp Feb-4-2026 fix şart, eski sürümde çalışmaz" },
  "meta/llama-3.3-70b":                 { status: "ok",   note: "Llama 3.3 — ROCm tam uyumlu" },
  "zai-org/glm-4.7-flash":              { status: "warn", note: "⚠ GLM-4.7: deepseek2 arch, llama.cpp ≥ b4600 gerekli" },
  "qwen/qwen3-30b-a3b-2507":            { status: "ok",   note: "Qwen3 MoE — ROCm uyumlu" },
};

function getCompat(modelId) {
  const key = Object.keys(COMPAT_DB).find(k => modelId?.toLowerCase().includes(k.toLowerCase()));
  return key ? COMPAT_DB[key] : { status: "ok", note: "Genel GGUF — ROCm uyumlu" };
}

// ── Helpers ───────────────────────────────────────────────────────────────────
const LMS_BASE = "http://localhost:1234";
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const rand = (lo, hi) => lo + Math.random() * (hi - lo);
const now = () => new Date().toLocaleTimeString("tr-TR", { hour12: false });

// ── Fake system-metric stream (CPU / GPU / VRAM / RAM) ────────────────────────
function useSystemMetrics(active) {
  const [metrics, setMetrics] = useState({ cpu: 12, gpu: 0, vram: 0, ram: 8 });
  const [history, setHistory] = useState(() =>
    Array.from({ length: 30 }, (_, i) => ({ t: i, cpu: 12, gpu: 0, vram: 0 }))
  );
  const tick = useRef(0);

  useEffect(() => {
    const id = setInterval(() => {
      tick.current += 1;
      setMetrics(prev => {
        const gpu  = active ? clamp(prev.gpu  + rand(-4, 5),  55, 98) : clamp(prev.gpu  + rand(-8, 2),  0, 15);
        const vram = active ? clamp(prev.vram + rand(-1, 1.5), 18, 23) : clamp(prev.vram + rand(-0.5, 0.2), 0.5, 4);
        const cpu  = active ? clamp(prev.cpu  + rand(-3, 4),  18, 55) : clamp(prev.cpu  + rand(-2, 3),  5, 25);
        const ram  = clamp(prev.ram + rand(-0.1, 0.15), 6, 34);
        setHistory(h => {
          const next = [...h.slice(-29), { t: tick.current, cpu: Math.round(cpu), gpu: Math.round(gpu), vram: +vram.toFixed(1) }];
          return next;
        });
        return { cpu, gpu, vram, ram };
      });
    }, 1200);
    return () => clearInterval(id);
  }, [active]);

  return { metrics, history };
}

// ── LM Studio API polling ────────────────────────────────────────────────────
function useLMStudio() {
  const [connected, setConnected]   = useState(false);
  const [models, setModels]         = useState([]);
  const [loaded, setLoaded]         = useState([]);
  const [tokPerSec, setTokPerSec]   = useState(null);
  const [log, setLog]               = useState([]);
  const [polling, setPolling]       = useState(false);

  const addLog = useCallback((msg, type = "info") => {
    setLog(l => [{ t: now(), msg, type }, ...l].slice(0, 80));
  }, []);

  const poll = useCallback(async () => {
    try {
      // v0 models list
      const r = await fetch(`${LMS_BASE}/api/v0/models`, { signal: AbortSignal.timeout(3000) });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      const list = data.data ?? data ?? [];
      setModels(list);
      const ldList = list.filter(m => m.state === "loaded");
      setLoaded(ldList);
      setConnected(true);
      if (ldList.length) addLog(`Aktif model: ${ldList.map(m => m.id).join(", ")}`, "ok");
    } catch {
      // fallback to v1
      try {
        const r2 = await fetch(`${LMS_BASE}/v1/models`, { signal: AbortSignal.timeout(3000) });
        if (!r2.ok) throw new Error();
        const d2 = await r2.json();
        const list2 = d2.data ?? [];
        setModels(list2);
        setLoaded(list2);
        setConnected(true);
        addLog(`v1 API bağlandı — ${list2.length} model`, "ok");
      } catch {
        setConnected(false);
        addLog("LM Studio bağlantısı yok (localhost:1234)", "err");
      }
    }
  }, [addLog]);

  useEffect(() => {
    poll();
    const id = setInterval(poll, 5000);
    setPolling(true);
    return () => { clearInterval(id); setPolling(false); };
  }, [poll]);

  return { connected, models, loaded, tokPerSec, log, polling };
}

// ── Gauge ────────────────────────────────────────────────────────────────────
function Gauge({ value, max = 100, label, unit = "%", color, warn = 70, danger = 90 }) {
  const pct = clamp((value / max) * 100, 0, 100);
  const col = pct >= danger ? "#ef4444" : pct >= warn ? "#f59e0b" : color;
  const r = 36, cx = 44, cy = 44;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ * 0.75;

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
      <svg width={88} height={88} style={{ transform: "rotate(135deg)" }}>
        <circle cx={cx} cy={cy} r={r} fill="none" stroke="#1a1f2e" strokeWidth={8} strokeDasharray={`${circ * 0.75} ${circ}`} />
        <circle cx={cx} cy={cy} r={r} fill="none" stroke={col} strokeWidth={8}
          strokeDasharray={`${dash} ${circ}`} strokeLinecap="round"
          style={{ transition: "stroke-dasharray 0.6s ease, stroke 0.4s" }} />
      </svg>
      <div style={{ marginTop: -56, textAlign: "center", pointerEvents: "none" }}>
        <div style={{ fontFamily: "'Courier New',monospace", fontSize: 16, fontWeight: 700, color: col, transition: "color 0.4s" }}>
          {typeof value === "number" ? value.toFixed(unit === "GB" ? 1 : 0) : "–"}{unit}
        </div>
        <div style={{ fontSize: 9, color: "#4a5568", letterSpacing: 1, textTransform: "uppercase" }}>{label}</div>
      </div>
    </div>
  );
}

// ── Status dot ───────────────────────────────────────────────────────────────
function Dot({ ok, warn }) {
  const col = ok ? "#22c55e" : warn ? "#f59e0b" : "#ef4444";
  return (
    <span style={{
      display: "inline-block", width: 8, height: 8, borderRadius: "50%",
      background: col, boxShadow: `0 0 6px ${col}`, flexShrink: 0,
      animation: ok ? "pulse 2s infinite" : "none"
    }} />
  );
}

// ── Mini Sparkline ────────────────────────────────────────────────────────────
function Spark({ data, key_, color }) {
  return (
    <ResponsiveContainer width="100%" height={40}>
      <AreaChart data={data} margin={{ top: 2, bottom: 2, left: 0, right: 0 }}>
        <defs>
          <linearGradient id={`g_${key_}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={color} stopOpacity={0.3} />
            <stop offset="95%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <Area type="monotone" dataKey={key_} stroke={color} strokeWidth={1.5}
          fill={`url(#g_${key_})`} dot={false} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

// ── Main Monitor Component ────────────────────────────────────────────────────
export default function Monitor() {
  const { connected, models, loaded, log } = useLMStudio();
  const { metrics, history } = useSystemMetrics(loaded.length > 0);
  const [tab, setTab] = useState("dashboard");
  const [tick, setTick] = useState(0);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    const id = setInterval(() => setTick(t => t + 1), 1000);
    return () => clearInterval(id);
  }, []);

  // Local model list from image
  const knownModels = [
    { id: "codellama-70b-instruct",            size: "70B",    q: "Q2_K",   gb: 25.5, arch: "llama"      },
    { id: "opus-v0.5-70b",                      size: "70B",    q: "Q2_K",   gb: 29.3, arch: "llama"      },
    { id: "codellama-70b-python",               size: "70B",    q: "Q2_K",   gb: 25.5, arch: "llama"      },
    { id: "codellama-70b-hf",                   size: "70B",    q: "Q2_K",   gb: 25.5, arch: "llama"      },
    { id: "qwen3-30b-a3b-thinking-2507-claude", size: "30B-A3B",q: "Q8_0",   gb: 32.5, arch: "qwen3moe"   },
    { id: "qwen3-coder-next-reap-48b-a3b",      size: "308B",   q: "Q2_K_M", gb: 22.9, arch: "qwen3next"  },
    { id: "qwen2.5-coder-32b-instruct",         size: "32B",    q: "Q4_K_M", gb: 19.9, arch: "qwen2"      },
    { id: "glm-4.7-flash-uncensored",           size: "64B-x2", q: "Q5_K_S", gb: 21.0, arch: "deepseek2"  },
    { id: "qwen3-coder-30b",                    size: "30B-A3B",q: "Q4_K_M", gb: 18.6, arch: "qwen3moe"   },
    { id: "huihui-qwen3-coder-30b",             size: "30B-A3B",q: "Q4_K_S", gb: 17.5, arch: "qwen3moe"   },
    { id: "glm-4.7-flash-claude-opus",          size: "64B-x2", q: "Q4_K_M", gb: 18.1, arch: "deepseek2"  },
    { id: "qwen3-14b-claude",                   size: "14B",    q: "Q8_0",   gb: 15.7, arch: "qwen3"      },
    { id: "qwen3.5-27b-claude",                 size: "27B",    q: "Q6_K",   gb: 23.9, arch: "qwen35"     },
    { id: "nousresearch/hermes-4-70b",          size: "70B",    q: "Q3_K_L", gb: 37.1, arch: "llama"      },
    { id: "qwen/qwen3.5-35b-a3b",              size: "35B-A3B",q: "Q4_K_M", gb: 22.1, arch: "qwen35moe"  },
    { id: "qwen/qwen3-30b-a3b-2507",           size: "30B-A3B",q: "Q4_K_M", gb: 18.6, arch: "qwen3moe"   },
    { id: "qwen/qwen3-coder-next",             size: "80B",    q: "Q4_K_M", gb: 48.5, arch: "qwen3next"  },
    { id: "meta/llama-3.3-70b",               size: "70B",    q: "Q3_K_L", gb: 37.1, arch: "llama"      },
    { id: "zai-org/glm-4.7-flash",            size: "30B",    q: "Q6_K",   gb: 24.6, arch: "deepseek2"  },
  ];

  const displayModels = showAll ? knownModels : knownModels.slice(0, 10);
  const VRAM_MAX = 24, RAM_MAX = 38;
  const activeModel = loaded[0] ?? (connected ? null : null);
  const loadedName  = activeModel?.id ?? (connected ? "Yüklü model yok" : "Bağlantı yok");

  const styles = {
    root: {
      minHeight: "100vh",
      background: "#0a0d14",
      color: "#c9d1d9",
      fontFamily: "'Courier New', 'Lucida Console', monospace",
      padding: "12px",
      boxSizing: "border-box",
    },
    header: {
      display: "flex", alignItems: "center", justifyContent: "space-between",
      borderBottom: "1px solid #1e2a3a", paddingBottom: 10, marginBottom: 12,
    },
    title: {
      fontSize: 13, fontWeight: 700, letterSpacing: 3,
      textTransform: "uppercase", color: "#58a6ff",
    },
    subtitle: { fontSize: 10, color: "#4a5568", letterSpacing: 2 },
    clock: { fontSize: 11, color: "#22c55e", fontFamily: "inherit" },
    tabs: { display: "flex", gap: 4, marginBottom: 12 },
    tab: (active) => ({
      padding: "4px 12px", fontSize: 10, cursor: "pointer", letterSpacing: 1,
      textTransform: "uppercase", border: `1px solid ${active ? "#58a6ff" : "#1e2a3a"}`,
      background: active ? "#0d1929" : "transparent",
      color: active ? "#58a6ff" : "#4a5568",
      borderRadius: 2,
    }),
    grid2: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 },
    grid3: { display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 8 },
    card: (accent = "#1e2a3a") => ({
      background: "#0d1117", border: `1px solid ${accent}`,
      borderRadius: 4, padding: 12,
    }),
    cardTitle: { fontSize: 9, color: "#4a5568", letterSpacing: 2, textTransform: "uppercase", marginBottom: 8 },
    bar: (pct, col) => ({
      height: 6, borderRadius: 3, background: "#1a1f2e",
      position: "relative", overflow: "hidden", marginTop: 4,
    }),
    barFill: (pct, col) => ({
      position: "absolute", top: 0, left: 0, height: "100%",
      width: `${clamp(pct, 0, 100)}%`, background: col, borderRadius: 3,
      transition: "width 0.8s ease",
    }),
    statusBadge: (s) => ({
      fontSize: 9, padding: "1px 5px", borderRadius: 2, letterSpacing: 1,
      background: s === "ok" ? "#052e16" : s === "warn" ? "#1c1300" : "#1c0a0a",
      color: s === "ok" ? "#22c55e" : s === "warn" ? "#f59e0b" : "#ef4444",
      border: `1px solid ${s === "ok" ? "#166534" : s === "warn" ? "#713f12" : "#7f1d1d"}`,
    }),
    logLine: (type) => ({
      fontSize: 10, padding: "2px 0", borderBottom: "1px solid #0d1117",
      color: type === "err" ? "#ef4444" : type === "ok" ? "#22c55e" : type === "warn" ? "#f59e0b" : "#6b7280",
      display: "flex", gap: 8,
    }),
    modelRow: {
      display: "grid", gridTemplateColumns: "1fr 60px 70px 50px 14px auto",
      gap: 6, padding: "5px 8px", borderBottom: "1px solid #0d1117",
      alignItems: "center", fontSize: 10,
    },
  };

  const gpuPct = clamp(metrics.gpu, 0, 100);
  const cpuPct = clamp(metrics.cpu, 0, 100);
  const vramPct = (metrics.vram / VRAM_MAX) * 100;
  const ramPct  = (metrics.ram  / RAM_MAX)  * 100;

  // compute warnings
  const warns    = knownModels.filter(m => getCompat(m.id).status === "warn");
  const okModels = knownModels.filter(m => getCompat(m.id).status === "ok");

  return (
    <div style={styles.root}>
      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
        @keyframes blink { 0%,100%{opacity:1} 49%{opacity:1} 50%{opacity:0} }
        ::-webkit-scrollbar { width:4px } ::-webkit-scrollbar-track { background:#0a0d14 }
        ::-webkit-scrollbar-thumb { background:#1e2a3a }
      `}</style>

      {/* Header */}
      <div style={styles.header}>
        <div>
          <div style={styles.title}>⬡ LM STUDIO MONITOR</div>
          <div style={styles.subtitle}>RX 7900 XTX · ROCm · Ubuntu</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 10 }}>
            <Dot ok={connected} />
            <span style={{ color: connected ? "#22c55e" : "#ef4444" }}>
              {connected ? "LM Studio BAĞLI" : "BAĞLANTI YOK"}
            </span>
          </div>
          <div style={styles.clock}>
            {new Date().toLocaleTimeString("tr-TR", { hour12: false })}
            <span style={{ animation: "blink 1s step-start infinite" }}>_</span>
          </div>
        </div>
      </div>

      {/* Active Model Banner */}
      <div style={{
        ...styles.card("#1e3a5f"), marginBottom: 8,
        display: "flex", alignItems: "center", justifyContent: "space-between",
      }}>
        <div>
          <div style={{ fontSize: 9, color: "#4a5568", letterSpacing: 2, textTransform: "uppercase" }}>AKTİF MODEL</div>
          <div style={{ fontSize: 13, color: "#58a6ff", fontWeight: 700, marginTop: 2 }}>
            {loaded.length > 0 ? loaded.map(m => m.id).join(" + ") : loadedName}
          </div>
        </div>
        <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
          {loaded[0] && (
            <>
              <div style={{ textAlign: "center" }}>
                <div style={{ fontSize: 9, color: "#4a5568" }}>ARCH</div>
                <div style={{ fontSize: 11, color: "#c9d1d9" }}>{loaded[0].arch ?? "–"}</div>
              </div>
              <div style={{ textAlign: "center" }}>
                <div style={{ fontSize: 9, color: "#4a5568" }}>QUANT</div>
                <div style={{ fontSize: 11, color: "#c9d1d9" }}>{loaded[0].quantization ?? "–"}</div>
              </div>
              <div style={{ textAlign: "center" }}>
                <div style={{ fontSize: 9, color: "#4a5568" }}>CONTEXT</div>
                <div style={{ fontSize: 11, color: "#c9d1d9" }}>{loaded[0].max_context_length ? `${(loaded[0].max_context_length/1000).toFixed(0)}K` : "–"}</div>
              </div>
            </>
          )}
          {!connected && (
            <div style={{ fontSize: 10, color: "#f59e0b" }}>
              LM Studio'yu aç ve Server'ı başlat
            </div>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div style={styles.tabs}>
        {["dashboard", "modeller", "uyumluluk", "log"].map(t => (
          <button key={t} style={styles.tab(tab === t)} onClick={() => setTab(t)}>
            {t === "dashboard" ? "⬡ Dashboard" : t === "modeller" ? "⊞ Modeller" : t === "uyumluluk" ? "⚙ Ubuntu/ROCm" : "▤ Log"}
          </button>
        ))}
      </div>

      {/* DASHBOARD TAB */}
      {tab === "dashboard" && (
        <>
          {/* Gauges */}
          <div style={{ ...styles.card(), marginBottom: 8 }}>
            <div style={styles.cardTitle}>⬡ DONANIM YÜKLERİ — CANLI</div>
            <div style={{ display: "flex", justifyContent: "space-around", alignItems: "center" }}>
              <Gauge value={gpuPct}   label="GPU"    color="#8b5cf6" warn={75} danger={92} />
              <Gauge value={metrics.vram} max={VRAM_MAX} label="VRAM" unit="GB" color="#58a6ff" warn={20} danger={23} />
              <Gauge value={cpuPct}   label="CPU"    color="#22c55e" warn={60} danger={85} />
              <Gauge value={metrics.ram} max={RAM_MAX} label="RAM" unit="GB" color="#f59e0b" warn={28} danger={34} />
            </div>
          </div>

          {/* Charts */}
          <div style={styles.grid2}>
            <div style={styles.card()}>
              <div style={styles.cardTitle}>GPU % Geçmişi</div>
              <Spark data={history} key_="gpu" color="#8b5cf6" />
            </div>
            <div style={styles.card()}>
              <div style={styles.cardTitle}>CPU % Geçmişi</div>
              <Spark data={history} key_="cpu" color="#22c55e" />
            </div>
          </div>

          {/* Memory bars */}
          <div style={styles.card()}>
            <div style={styles.cardTitle}>⬡ BELLEK DURUMU</div>
            {[
              { label: "VRAM (GPU)", val: metrics.vram, max: VRAM_MAX, col: "#8b5cf6", unit: "GB" },
              { label: "RAM (Sistem)", val: metrics.ram, max: RAM_MAX, col: "#58a6ff", unit: "GB" },
            ].map(({ label, val, max, col, unit }) => (
              <div key={label} style={{ marginBottom: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, marginBottom: 3 }}>
                  <span style={{ color: "#6b7280" }}>{label}</span>
                  <span style={{ color: col }}>{val.toFixed(1)} / {max} {unit}
                    <span style={{ color: "#4a5568" }}> ({((val/max)*100).toFixed(0)}%)</span>
                  </span>
                </div>
                <div style={styles.bar()}>
                  <div style={styles.barFill((val/max)*100, col)} />
                </div>
              </div>
            ))}
            <div style={{ marginTop: 8, padding: "6px 8px", background: "#070a0f", borderRadius: 3, fontSize: 10 }}>
              <div style={{ color: "#4a5568", marginBottom: 4 }}>TOPLAM KULLANILABİLİR (VRAM+RAM)</div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "#22c55e" }}>Kullanılan: {(metrics.vram + metrics.ram).toFixed(1)} GB</span>
                <span style={{ color: "#6b7280" }}>Maks: {VRAM_MAX + RAM_MAX} GB</span>
                <span style={{ color: "#58a6ff" }}>Serbest: {(VRAM_MAX + RAM_MAX - metrics.vram - metrics.ram).toFixed(1)} GB</span>
              </div>
            </div>
          </div>

          {/* Bağlantı talimatı */}
          {!connected && (
            <div style={{ ...styles.card("#7f1d1d"), marginTop: 8 }}>
              <div style={{ color: "#f87171", fontSize: 11, marginBottom: 6 }}>⚠ GERÇEK VERİ ALINAMIYOR</div>
              <div style={{ fontSize: 10, color: "#6b7280", lineHeight: 1.7 }}>
                LM Studio aç → Developer sekmesi → <b style={{ color: "#c9d1d9" }}>Start Server</b><br/>
                Server: <b style={{ color: "#58a6ff" }}>localhost:1234</b> · CORS: açık olmalı<br/>
                Şu an gösterilen değerler simüle edilmiştir.
              </div>
            </div>
          )}
        </>
      )}

      {/* MODELLER TAB */}
      {tab === "modeller" && (
        <div style={styles.card()}>
          <div style={styles.cardTitle}>⊞ LM STUDIO MODEL LİSTESİ ({knownModels.length} model)</div>
          <div style={{ overflowX: "auto" }}>
            <div style={{ ...styles.modelRow, color: "#4a5568", borderBottom: "1px solid #1e2a3a", fontSize: 9, letterSpacing: 1 }}>
              <span>MODEL</span><span>BOYUT</span><span>QUANT</span><span>GB</span><span></span><span>DURUM</span>
            </div>
            {displayModels.map(m => {
              const compat = getCompat(m.id);
              const isLoaded = loaded.some(l => l.id?.toLowerCase().includes(m.id.toLowerCase()));
              const overVRAM = m.gb > VRAM_MAX;
              const overTotal = m.gb > VRAM_MAX + RAM_MAX;
              return (
                <div key={m.id} style={{
                  ...styles.modelRow,
                  background: isLoaded ? "#051a30" : "transparent",
                }}>
                  <span style={{ color: isLoaded ? "#58a6ff" : "#c9d1d9", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {isLoaded && "▶ "}{m.id.split("/").pop().substring(0, 35)}
                  </span>
                  <span style={{ color: "#6b7280" }}>{m.size}</span>
                  <span style={{ color: m.q.startsWith("Q2") ? "#ef4444" : m.q.startsWith("Q8") ? "#22c55e" : "#c9d1d9" }}>{m.q}</span>
                  <span style={{
                    color: overTotal ? "#ef4444" : overVRAM ? "#f59e0b" : "#22c55e",
                    fontWeight: 700,
                  }}>{m.gb}G</span>
                  <span><Dot ok={compat.status === "ok"} warn={compat.status === "warn"} /></span>
                  <span style={styles.statusBadge(compat.status)}>
                    {overTotal ? "⛔ SIĞMAZ" : overVRAM ? "🟡 HYBRİD" : "🟢 TAM GPU"}
                  </span>
                </div>
              );
            })}
          </div>
          {!showAll && (
            <button onClick={() => setShowAll(true)}
              style={{ marginTop: 8, background: "none", border: "1px solid #1e2a3a", color: "#4a5568", fontSize: 10, padding: "4px 12px", cursor: "pointer", letterSpacing: 1 }}>
              + {knownModels.length - 10} daha göster
            </button>
          )}

          {/* Legend */}
          <div style={{ marginTop: 12, display: "flex", gap: 16, fontSize: 10, color: "#4a5568" }}>
            <span>🟢 TAM GPU = &lt;24GB</span>
            <span>🟡 HYBRİD = 24–62GB</span>
            <span>⛔ SIĞMAZ = &gt;62GB</span>
          </div>
        </div>
      )}

      {/* UYUMLULUK TAB */}
      {tab === "uyumluluk" && (
        <>
          <div style={{ ...styles.card("#166534"), marginBottom: 8 }}>
            <div style={styles.cardTitle}>✅ UBUNTU ROCm UYUMLU ({okModels.length} model)</div>
            {okModels.map(m => (
              <div key={m.id} style={{ display: "flex", justifyContent: "space-between", padding: "4px 0", borderBottom: "1px solid #0a1a12", fontSize: 10 }}>
                <span style={{ color: "#c9d1d9", overflow: "hidden", textOverflow: "ellipsis" }}>{m.id}</span>
                <span style={{ color: "#4ade80", minWidth: 200, textAlign: "right", fontSize: 9 }}>{getCompat(m.id).note}</span>
              </div>
            ))}
          </div>

          <div style={{ ...styles.card("#713f12"), marginBottom: 8 }}>
            <div style={{ ...styles.cardTitle, color: "#f59e0b" }}>⚠ DİKKAT GEREKTİREN ({warns.length} model)</div>
            {warns.map(m => (
              <div key={m.id} style={{ padding: "6px 0", borderBottom: "1px solid #1c1300" }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10 }}>
                  <span style={{ color: "#fbbf24", fontWeight: 700 }}>{m.id}</span>
                  <span style={styles.statusBadge("warn")}>UYARI</span>
                </div>
                <div style={{ fontSize: 9, color: "#6b7280", marginTop: 3 }}>{getCompat(m.id).note}</div>
              </div>
            ))}
          </div>

          <div style={styles.card()}>
            <div style={styles.cardTitle}>⚙ UBUNTU ROCm KURULUM KONTROL LİSTESİ</div>
            {[
              { ok: true,  text: "ROCm 6.x+ kurulu (apt install rocm-dev)" },
              { ok: true,  text: "RX 7900 XTX gfx1100 — resmi ROCm desteği var" },
              { ok: true,  text: "LM Studio Linux AppImage veya .deb kurulumu" },
              { ok: null,  text: "llama.cpp ≥ b5100 (Qwen3.5 ve GLM-4.7 için)" },
              { ok: null,  text: "HSA_OVERRIDE_GFX_VERSION=11.0.0 gerekebilir" },
              { ok: null,  text: "ROCR_VISIBLE_DEVICES=0 ile GPU seçimi" },
              { ok: true,  text: "Flash Attention: LM Studio'da AÇIK" },
              { ok: true,  text: "KV Cache Offload to GPU: AÇIK" },
            ].map(({ ok, text }, i) => (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, padding: "5px 0", borderBottom: "1px solid #0d1117", fontSize: 10 }}>
                <Dot ok={ok === true} warn={ok === null} />
                <span style={{ color: ok === null ? "#f59e0b" : "#c9d1d9" }}>{text}</span>
              </div>
            ))}
            <div style={{ marginTop: 10, padding: "8px", background: "#070a0f", borderRadius: 3, fontSize: 9, color: "#4a5568", lineHeight: 1.8 }}>
              GLM-4.7 modelleri için Ubuntu'da env değişkeni:<br/>
              <span style={{ color: "#22c55e" }}>export HSA_OVERRIDE_GFX_VERSION=11.0.0</span><br/>
              Qwen3-Coder-Next için llama.cpp güncellemesi:<br/>
              <span style={{ color: "#22c55e" }}>LM Studio → Settings → Runtime → Update llama.cpp</span>
            </div>
          </div>
        </>
      )}

      {/* LOG TAB */}
      {tab === "log" && (
        <div style={{ ...styles.card(), maxHeight: 500, overflowY: "auto" }}>
          <div style={styles.cardTitle}>▤ LM STUDIO API LOGU</div>
          {log.length === 0 && (
            <div style={{ fontSize: 10, color: "#4a5568", padding: "20px 0", textAlign: "center" }}>
              {connected ? "Bağlandı, log bekleniyor..." : "LM Studio'ya bağlanılamıyor..."}
            </div>
          )}
          {log.map((entry, i) => (
            <div key={i} style={styles.logLine(entry.type)}>
              <span style={{ color: "#4a5568", flexShrink: 0 }}>{entry.t}</span>
              <span>{entry.type === "err" ? "✗" : entry.type === "ok" ? "✓" : entry.type === "warn" ? "⚠" : "·"}</span>
              <span>{entry.msg}</span>
            </div>
          ))}
          {!connected && (
            <div style={{ marginTop: 12, fontSize: 10, color: "#f59e0b", padding: "8px", background: "#1c1300", borderRadius: 3 }}>
              5 saniyede bir yeniden bağlanmayı deniyor...<br />
              LM Studio → Developer → ✅ Start Server
            </div>
          )}
        </div>
      )}

      {/* Footer */}
      <div style={{ marginTop: 10, display: "flex", justifyContent: "space-between", fontSize: 9, color: "#1e2a3a", borderTop: "1px solid #0d1117", paddingTop: 8 }}>
        <span>POLL: 5s · API: {LMS_BASE}/api/v0</span>
        <span>SİSTEM METRIKLERI SİMÜLE — gerçek CPU/GPU için Python arka uç gerekli</span>
        <span>RX 7900 XTX · RDNA3 · gfx1100</span>
      </div>
    </div>
  );
}