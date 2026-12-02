import { useState } from 'react';
import { Mic, Send, Sprout, TrendingUp, CloudRain, CheckCircle2, Terminal, Truck, AlertTriangle } from 'lucide-react';

// Sample fallback response so you can test the UI immediately even before starting FastAPI
const DEMO_DATA = {
  farmer_intent: { crop: "Red Chilli", quantity_quintals: 50, location: "Guntur, Andhra Pradesh" },
  recommended_action: "REROUTE_MANDI",
  summary_vernacular: "Guntur lo varsham padela undi. Khammam mandi lo quintal ki ₹1,200 ekkuva vasthundi. Transport kharchu teesesina ₹65,000 adanapu labham untundi.",
  weather_alert: { max_rain_prob_next_3_days: 75, high_spoilage_risk: true },
  scenarios: [
    { option: "Sell Locally (Guntur Mandi)", gross_revenue: 900000, transport_cost: 1500, spoilage_risk_cost: 72000, net_profit: 826500, is_best: false },
    { option: "Reroute to Khammam Mandi (110 km)", gross_revenue: 960000, transport_cost: 12100, spoilage_risk_cost: 0, net_profit: 947900, is_best: true },
    { option: "Cold Storage (7 Days)", gross_revenue: 936000, transport_cost: 6000, spoilage_risk_cost: 0, net_profit: 930000, is_best: false }
  ],
  agent_logs: [
    "Step 1 [Intent Extracted]: 50 quintals of Red Chilli near Guntur, AP.",
    "Step 2 [Live Weather API]: Next 3-day rain probability is 75% (High Spoilage Risk).",
    "Step 3 [Mandi Comparison]: Guntur ₹18,000/q vs Khammam ₹19,200/q.",
    "Step 4 [Decision Engine]: Rerouting to Khammam yields highest net profit (₹9,47,900)."
  ],
  draft_dispatch: {
    recipient: "Guntur-Khammam FPO Logistics Desk",
    message: "DISPATCH ALERT: 50 Quintals Red Chilli | Action: REROUTE_MANDI | Expected Net: ₹9,47,900. Farmer Confirmed."
  }
};

export default function App() {
  const [query, setQuery] = useState("Naa daggara 50 quintals mirchi undi, Guntur lo eppudu ammali?");
  const [language, setLanguage] = useState("te-IN");
  const [backendUrl, setBackendUrl] = useState("http://127.0.0.1:8000");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(DEMO_DATA);
  const [dispatched, setDispatched] = useState(false);
  const [dispatching, setDispatching] = useState(false);
  const [dispatchError, setDispatchError] = useState("");
  const [showLogs, setShowLogs] = useState(true);
  const [statusNote, setStatusNote] = useState("Showing live preview data (connect FastAPI URL above for real-time AI).");

  // Browser built-in speech recognition (works in Chrome with zero extra API keys!)
  const handleVoiceInput = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Voice input works best in Google Chrome. You can also type your query!");
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = language;
    recognition.onresult = (event) => {
      setQuery(event.results[0][0].transcript);
    };
    recognition.start();
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setDispatched(false);
    setDispatchError("");

    try {
      const res = await fetch(`${backendUrl.replace(/\/$/, '')}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query_text: query, language })
      });
      if (!res.ok) throw new Error("Backend not reachable");
      const data = await res.json();
      setResult(data);
      setStatusNote("✅ Live response from MandiMitra AI Backend");
    } catch {
      setResult(DEMO_DATA);
      setStatusNote("⚠️ Backend offline — showing fallback demo data. Start FastAPI on port 8000 for live AI.");
    } finally {
      setLoading(false);
    }
  };

  const handleDispatch = async () => {
    if (!result?.draft_dispatch || dispatching) return;

    setDispatching(true);
    setDispatchError("");
    setDispatched(false);

    try {
      const res = await fetch(`${backendUrl.replace(/\/$/, '')}/api/dispatch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(result.draft_dispatch)
      });
      if (!res.ok) throw new Error("Dispatch request failed");
      setDispatched(true);
    } catch {
      setDispatchError("Dispatch could not be sent. Please verify the backend and try again.");
    } finally {
      setDispatching(false);
    }
  };

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', padding: '24px', fontFamily: 'system-ui, sans-serif', color: '#1e293b', backgroundColor: '#f8fafc', minHeight: '100vh' }}>
      {/* Header */}
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '2px solid #e2e8f0', paddingBottom: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Sprout size={32} color="#16a34a" />
          <div>
            <h1 style={{ margin: 0, fontSize: '24px', color: '#0f172a' }}>MandiMitra AI</h1>
            <p style={{ margin: 0, fontSize: '13px', color: '#64748b' }}>Autonomous Vernacular Mandi & Harvest Decision Agent</p>
          </div>
        </div>
        <select value={language} onChange={(e) => setLanguage(e.target.value)} style={{ padding: '8px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontWeight: '600' }}>
          <option value="te-IN">తెలుగు (Telugu)</option>
          <option value="hi-IN">हिंदी (Hindi)</option>
          <option value="en-IN">English (India)</option>
        </select>
      </header>

      {/* Backend URL Bar (Helpful for Codespaces Port 8000 URL) */}
      <div style={{ marginBottom: '16px', display: 'flex', gap: '8px', alignItems: 'center', fontSize: '12px', color: '#475569' }}>
        <span>Backend API URL:</span>
        <input
          value={backendUrl}
          onChange={(e) => setBackendUrl(e.target.value)}
          style={{ flex: 1, padding: '6px 10px', borderRadius: '6px', border: '1px solid #cbd5e1', fontSize: '12px' }}
          placeholder="http://127.0.0.1:8000"
        />
      </div>

      {/* Query Input Box */}
      <form onSubmit={handleAnalyze} style={{ display: 'flex', gap: '10px', marginBottom: '12px' }}>
        <button type="button" onClick={handleVoiceInput} title="Speak Query" style={{ padding: '12px 16px', borderRadius: '10px', border: 'none', backgroundColor: '#dcfce7', color: '#15803d', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px', fontWeight: '600' }}>
          <Mic size={20} /> Speak
        </button>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask about crop prices, weather, or when/where to sell..."
          style={{ flex: 1, padding: '12px 16px', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '15px' }}
        />
        <button type="submit" disabled={loading} style={{ padding: '12px 20px', borderRadius: '10px', border: 'none', backgroundColor: '#16a34a', color: 'white', fontWeight: '600', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Send size={18} /> {loading ? "Agent Thinking..." : "Analyze"}
        </button>
      </form>
      <p style={{ fontSize: '12px', color: '#64748b', marginBottom: '24px' }}>{statusNote}</p>

      {/* Vernacular Recommendation Banner */}
      {result && (
        <>
          <div style={{ backgroundColor: '#ecfdf5', border: '1px solid #86efac', borderRadius: '12px', padding: '18px', marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontWeight: '700', color: '#166534', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <TrendingUp size={20} /> Recommended: {result.recommended_action}
              </span>
              {result.weather_alert?.high_spoilage_risk && (
                <span style={{ backgroundColor: '#fef2f2', color: '#dc2626', padding: '4px 10px', borderRadius: '999px', fontSize: '12px', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <CloudRain size={14} /> {result.weather_alert.max_rain_prob_next_3_days}% Rain Risk
                </span>
              )}
            </div>
            <p style={{ margin: 0, fontSize: '16px', lineHeight: '1.5', color: '#064e3b' }}>{result.summary_vernacular}</p>
          </div>

          {/* 3 Profit Scenarios */}
          <h3 style={{ fontSize: '16px', marginBottom: '12px' }}>Net Profit Comparison ({result.farmer_intent?.quantity_quintals} Quintals {result.farmer_intent?.crop})</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '16px', marginBottom: '24px' }}>
            {result.scenarios?.map((s, idx) => (
              <div key={`${s.option}-${idx}`} style={{ backgroundColor: 'white', borderRadius: '12px', padding: '16px', border: s.is_best ? '2px solid #16a34a' : '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                {s.is_best && <span style={{ backgroundColor: '#16a34a', color: 'white', fontSize: '11px', fontWeight: '700', padding: '2px 8px', borderRadius: '6px' }}>BEST NET PROFIT</span>}
                <h4 style={{ margin: '8px 0', fontSize: '15px' }}>{s.option}</h4>
                <p style={{ fontSize: '22px', fontWeight: '800', color: s.is_best ? '#15803d' : '#0f172a', margin: '8px 0' }}>₹{s.net_profit?.toLocaleString('en-IN')}</p>
                <div style={{ fontSize: '12px', color: '#64748b', lineHeight: '1.6' }}>
                  <div>Gross: ₹{s.gross_revenue?.toLocaleString('en-IN')}</div>
                  <div>Transport: -₹{s.transport_cost?.toLocaleString('en-IN')}</div>
                  <div>Spoilage Risk: -₹{s.spoilage_risk_cost?.toLocaleString('en-IN')}</div>
                </div>
              </div>
            ))}
          </div>

          {/* Human-in-the-Loop Dispatch Approval */}
          <div style={{ backgroundColor: 'white', border: '1px solid #cbd5e1', borderRadius: '12px', padding: '18px', marginBottom: '20px' }}>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '15px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Truck size={18} color="#2563eb" /> Autonomous FPO Logistics Action (Human-in-the-Loop)
            </h3>
            {result.draft_dispatch ? (
              <>
                <div style={{ backgroundColor: '#f8fafc', borderRadius: '8px', padding: '12px', marginBottom: '12px', fontSize: '13px', lineHeight: '1.6' }}>
                  <div><strong>Recipient:</strong> {result.draft_dispatch.recipient}</div>
                  <div style={{ marginTop: '4px', color: '#475569' }}>{result.draft_dispatch.message}</div>
                </div>
                {dispatched ? (
                  <div role="status" style={{ color: '#15803d', display: 'flex', alignItems: 'center', gap: '6px', fontWeight: '600' }}>
                    <CheckCircle2 size={18} /> Dispatch confirmed
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleDispatch}
                    disabled={dispatching}
                    style={{ padding: '10px 16px', borderRadius: '8px', border: 'none', backgroundColor: '#2563eb', color: 'white', fontWeight: '700', cursor: dispatching ? 'wait' : 'pointer' }}
                  >
                    {dispatching ? "Sending..." : "Approve & Dispatch"}
                  </button>
                )}
                {dispatchError && (
                  <div role="alert" style={{ marginTop: '10px', color: '#b91c1c', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px' }}>
                    <AlertTriangle size={16} /> {dispatchError}
                  </div>
                )}
              </>
            ) : (
              <p style={{ margin: 0, color: '#64748b', fontSize: '13px' }}>No dispatch draft is available for this result.</p>
            )}
          </div>

          <div style={{ backgroundColor: '#0f172a', borderRadius: '12px', padding: '18px', color: '#e2e8f0', marginBottom: '20px' }}>
            <button
              type="button"
              onClick={() => setShowLogs((current) => !current)}
              aria-expanded={showLogs}
              style={{ width: '100%', padding: 0, border: 'none', background: 'transparent', color: 'inherit', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', fontWeight: '700' }}
            >
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Terminal size={18} /> Agent Decision Log
              </span>
              <span>{showLogs ? "Hide" : "Show"}</span>
            </button>
            {showLogs && (
              <div style={{ marginTop: '12px', display: 'grid', gap: '6px', fontFamily: 'ui-monospace, SFMono-Regular, monospace', fontSize: '12px', lineHeight: '1.5' }}>
                {result.agent_logs?.length ? result.agent_logs.map((log, idx) => (
                  <div key={`${log}-${idx}`} style={{ borderTop: idx === 0 ? 'none' : '1px solid #334155', paddingTop: idx === 0 ? 0 : '6px' }}>
                    {log}
                  </div>
                )) : (
                  <div>No agent steps are available.</div>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
