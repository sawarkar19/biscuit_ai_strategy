# web_app.py
import os
import sqlite3
import pandas as pd
from flask import Flask, jsonify, request, render_template_string
from datetime import datetime

DB_PATH = "biscuit_ai.db"
CANDLES_FILE = os.getenv("CANDLES_FILE", "latest_candles.csv")
SIGNALS_FILE = os.getenv("SIGNALS_FILE", "signals.csv")

app = Flask(__name__)

# ---------- DB Helpers ----------
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY CHECK(id=1),
        symbol TEXT DEFAULT 'BTCUSDT',
        interval TEXT DEFAULT '1m',
        running INTEGER DEFAULT 1,        -- 1=running, 0=stopped
        alerts INTEGER DEFAULT 1,         -- 1=on, 0=off
        autotrade INTEGER DEFAULT 0       -- 1=on, 0=off
    );
    """)
    cur.execute("INSERT OR IGNORE INTO settings (id) VALUES (1);")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        symbol TEXT,
        signal TEXT,
        price REAL,
        confidence TEXT,
        trend TEXT
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        source TEXT,
        headline TEXT,
        sentiment TEXT,   -- bullish/bearish/neutral
        impact TEXT       -- high/medium/low
    );
    """)
    conn.commit()
    conn.close()

def row_to_dict(row):
    return {k: row[k] for k in row.keys()}

init_db()

# ---------- Basic KPI calculators ----------
def compute_kpis():
    # Accuracy: naive “next candle move vs signal direction” using CSV candles (if available)
    # PnL: +1 or -1 unit per signal outcome (very simple). This is illustrative and runs without broker.
    acc = 0.0
    pnl = 0.0
    total = 0

    try:
        if os.path.exists(SIGNALS_FILE) and os.path.exists(CANDLES_FILE):
            sigs = pd.read_csv(SIGNALS_FILE)
            cnd = pd.read_csv(CANDLES_FILE)
            if len(sigs) >= 5 and len(cnd) >= 10:
                # map by nearest next candle
                cnd['ts'] = pd.to_datetime(cnd['timestamp'], errors='coerce')
                for _, s in sigs.tail(100).iterrows():
                    try:
                        s_ts = pd.to_datetime(s['timestamp'], errors='coerce')
                        after = cnd[cnd['ts'] > s_ts]
                        if after.empty: 
                            continue
                        next_c = after.iloc[0]
                        direction_up = float(next_c['close']) > float(s['price'])
                        direction_dn = float(next_c['close']) < float(s['price'])
                        if s['signal'] == 'BUY':
                            win = 1 if direction_up else 0
                            pnl += 1 if direction_up else -1
                        elif s['signal'] == 'SELL':
                            win = 1 if direction_dn else 0
                            pnl += 1 if direction_dn else -1
                        else:
                            continue
                        total += 1
                        acc += win
                    except Exception:
                        continue
        accuracy = (acc/total*100.0) if total > 0 else 0.0
        return round(accuracy, 2), round(pnl, 2), int(total)
    except Exception:
        return 0.0, 0.0, 0

# ---------- News sentiment (rule-based, local) ----------
BULLISH_WORDS = {'beat', 'growth', 'surge', 'rally', 'bullish', 'upgrade', 'record', 'ETF approval', 'ETF inflow', 'partnership'}
BEARISH_WORDS = {'hack', 'ban', 'lawsuit', 'bearish', 'downgrade', 'outage', 'default', 'selloff', 'regulatory action', 'sanction'}
HIGH_IMPACT = {'regulatory', 'sec', 'fed', 'binance', 'coinbase', 'hack', 'ban', 'etf'}

def classify_news(headline: str):
    h = (headline or '').lower()
    pos = any(w in h for w in BULLISH_WORDS)
    neg = any(w in h for w in BEARISH_WORDS)
    if pos and not neg:
        sentiment = 'bullish'
    elif neg and not pos:
        sentiment = 'bearish'
    else:
        sentiment = 'neutral'
    impact = 'high' if any(w in h for w in HIGH_IMPACT) else ('medium' if len(h) > 60 else 'low')
    return sentiment, impact

# ---------- HTML (embedded) ----------
HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Biscuit AI Pro Dashboard</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50">
  <div class="max-w-7xl mx-auto p-4">
    <h1 class="text-2xl font-bold mb-4">Biscuit AI — Pro Dashboard</h1>

    <!-- Controls -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
      <div class="bg-white rounded-xl shadow p-4">
        <h3 class="font-semibold mb-2">Strategy Controls</h3>
        <div class="flex items-center gap-2 mb-2">
          <button id="btnStart" class="px-3 py-1 rounded bg-green-600 text-white">Start</button>
          <button id="btnStop" class="px-3 py-1 rounded bg-rose-600 text-white">Stop</button>
          <span id="runState" class="text-sm text-slate-600"></span>
        </div>
        <div class="flex items-center gap-2">
          <label class="text-sm">Alerts</label>
          <button id="btnAlerts" class="px-3 py-1 rounded bg-slate-800 text-white">Toggle</button>
          <label class="text-sm ml-4">Auto-Trade</label>
          <button id="btnAuto" class="px-3 py-1 rounded bg-slate-800 text-white">Toggle</button>
        </div>
      </div>

      <div class="bg-white rounded-xl shadow p-4">
        <h3 class="font-semibold mb-2">Symbol & Timeframe</h3>
        <div class="flex items-center gap-3">
          <select id="symbol" class="border rounded p-2">
            <option>BTCUSDT</option>
            <option>ETHUSDT</option>
            <option>XAUUSD</option>
          </select>
          <select id="interval" class="border rounded p-2">
            <option>1m</option>
            <option>3m</option>
            <option>5m</option>
            <option>15m</option>
            <option>1h</option>
          </select>
          <button id="btnApply" class="px-3 py-2 rounded bg-blue-600 text-white">Apply</button>
        </div>
      </div>

      <div class="bg-white rounded-xl shadow p-4">
        <h3 class="font-semibold mb-2">KPIs</h3>
        <div class="grid grid-cols-3 gap-2 text-center">
          <div>
            <div class="text-xs text-slate-500">Accuracy</div>
            <div id="kpiAcc" class="text-xl font-bold">-</div>
          </div>
          <div>
            <div class="text-xs text-slate-500">PnL (units)</div>
            <div id="kpiPnl" class="text-xl font-bold">-</div>
          </div>
          <div>
            <div class="text-xs text-slate-500">Signals</div>
            <div id="kpiCnt" class="text-xl font-bold">-</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Chart + Signals -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div class="bg-white rounded-xl shadow p-4 lg:col-span-2">
        <canvas id="priceChart" height="120"></canvas>
        <div id="chartMeta" class="text-xs text-slate-500 mt-2"></div>
      </div>
      <div class="bg-white rounded-xl shadow p-4">
        <h3 class="font-semibold mb-2">Latest Signals</h3>
        <table class="w-full text-sm">
          <thead>
            <tr class="text-left text-slate-500">
              <th class="py-1">Time</th><th>Sym</th><th>Sig</th><th>Price</th><th>Conf</th><th>Trend</th>
            </tr>
          </thead>
          <tbody id="sigBody"></tbody>
        </table>
      </div>
    </div>

    <!-- News -->
    <div class="bg-white rounded-xl shadow p-4 mt-4">
      <div class="flex items-center justify-between mb-2">
        <h3 class="font-semibold">News Sentiment & Impact</h3>
        <div>
          <input id="newsSrc" placeholder="source" class="border rounded p-1 text-sm">
          <input id="newsTxt" placeholder="Paste headline here…" class="border rounded p-1 text-sm w-72">
          <button id="newsBtn" class="px-2 py-1 rounded bg-indigo-600 text-white text-sm">Classify</button>
        </div>
      </div>
      <table class="w-full text-sm">
        <thead>
          <tr class="text-left text-slate-500">
            <th class="py-1">Time</th><th>Source</th><th>Headline</th><th>Sentiment</th><th>Impact</th>
          </tr>
        </thead>
        <tbody id="newsBody"></tbody>
      </table>
    </div>

  </div>

<script>
let chart;

async function jget(u){ const r = await fetch(u); return r.json(); }
async function jpost(u, body){ const r = await fetch(u,{method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)}); return r.json(); }
function fmt(n){ return (+n).toFixed(2); }

async function loadSettings(){
  const s = await jget('/api/settings');
  document.getElementById('symbol').value = s.symbol;
  document.getElementById('interval').value = s.interval;
  document.getElementById('runState').innerText = s.running ? 'Running' : 'Stopped';
}

async function refreshKPIs(){
  const k = await jget('/api/kpis');
  document.getElementById('kpiAcc').innerText = k.accuracy + '%';
  document.getElementById('kpiPnl').innerText = k.pnl;
  document.getElementById('kpiCnt').innerText = k.count;
}

async function refreshSignals(){
  const sigs = await jget('/api/signals');
  const tb = document.getElementById('sigBody');
  tb.innerHTML = '';
  sigs.slice(0,20).forEach(s=>{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td class="py-1">${s.timestamp}</td><td>${s.symbol}</td><td>${s.signal}</td><td>${fmt(s.price)}</td><td>${s.confidence}</td><td>${s.trend}</td>`;
    tb.appendChild(tr);
  });
}

async function refreshChart(){
  const candles = await jget('/api/candles');
  const labels = candles.map(c=>c.timestamp);
  const closes = candles.map(c=>+c.close);
  const ctx = document.getElementById('priceChart').getContext('2d');
  if(chart) chart.destroy();
  chart = new Chart(ctx, {
    type:'line',
    data:{ labels, datasets:[{ label:'Close', data:closes, borderWidth:1, pointRadius:0, tension:0.15 }]},
    options:{ plugins:{legend:{display:false}}, scales:{x:{display:false}} }
  });
  const meta = document.getElementById('chartMeta');
  if(candles.length){
    const last = candles[candles.length-1];
    meta.innerText = `Last: ${last.timestamp} | Close: ${fmt(last.close)} (auto-refresh 5s)`;
  }else meta.innerText = 'No candles.';
}

async function applySettings(patch){
  const res = await jpost('/api/settings', patch);
  await loadSettings();
}

document.getElementById('btnStart').onclick = ()=>applySettings({running:1});
document.getElementById('btnStop').onclick  = ()=>applySettings({running:0});
document.getElementById('btnAlerts').onclick= ()=>applySettings({toggle:'alerts'});
document.getElementById('btnAuto').onclick  = ()=>applySettings({toggle:'autotrade'});
document.getElementById('btnApply').onclick = ()=>{
  const symbol = document.getElementById('symbol').value;
  const interval = document.getElementById('interval').value;
  applySettings({symbol, interval});
};

document.getElementById('newsBtn').onclick = async ()=>{
  const source = document.getElementById('newsSrc').value || 'manual';
  const headline = document.getElementById('newsTxt').value || '';
  if(!headline) return;
  await jpost('/api/news_ingest', {source, headline});
  await refreshNews();
  document.getElementById('newsTxt').value = '';
};

async function refreshAll(){
  await loadSettings();
  await refreshKPIs();
  await refreshSignals();
  await refreshChart();
  await refreshNews();
}
async function refreshNews(){
  const n = await jget('/api/news');
  const tb = document.getElementById('newsBody');
  tb.innerHTML = '';
  n.slice(0,25).forEach(r=>{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td class="py-1">${r.timestamp}</td><td>${r.source}</td><td>${r.headline}</td><td>${r.sentiment}</td><td>${r.impact}</td>`;
    tb.appendChild(tr);
  });
}

refreshAll();
setInterval(refreshAll, 5000);
</script>
</body>
</html>
"""

# ---------- Routes ----------
@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/candles")
def api_candles():
    if not os.path.exists(CANDLES_FILE):
        return jsonify([])
    try:
        df = pd.read_csv(CANDLES_FILE)
        return jsonify(df.tail(500).to_dict(orient='records'))
    except Exception:
        return jsonify([])

@app.route("/api/signals")
def api_signals():
    # prefer DB if present; else CSV fallback
    conn = db()
    try:
        rows = conn.execute("SELECT * FROM signals ORDER BY timestamp DESC LIMIT 200").fetchall()
        if rows:
            return jsonify([row_to_dict(r) for r in rows])
    except Exception:
        pass
    finally:
        conn.close()

    if os.path.exists(SIGNALS_FILE):
        try:
            df = pd.read_csv(SIGNALS_FILE)
            df = df.sort_values(by="timestamp", ascending=False)
            return jsonify(df.to_dict(orient='records'))
        except Exception:
            return jsonify([])
    return jsonify([])

@app.route("/api/kpis")
def api_kpis():
    acc, pnl, count = compute_kpis()
    return jsonify({"accuracy": acc, "pnl": pnl, "count": count})

@app.route("/api/settings", methods=["GET", "POST"])
def api_settings():
    conn = db()
    cur = conn.cursor()
    if request.method == "POST":
        data = request.get_json(force=True)
        # toggles
        if data.get("toggle") == "alerts":
            cur.execute("UPDATE settings SET alerts = 1 - alerts WHERE id=1")
        elif data.get("toggle") == "autotrade":
            cur.execute("UPDATE settings SET autotrade = 1 - autotrade WHERE id=1")
        else:
            # explicit fields
            if "running" in data:
                cur.execute("UPDATE settings SET running=? WHERE id=1", (int(data["running"]),))
            if "symbol" in data:
                cur.execute("UPDATE settings SET symbol=? WHERE id=1", (data["symbol"],))
            if "interval" in data:
                cur.execute("UPDATE settings SET interval=? WHERE id=1", (data["interval"],))
        conn.commit()

    row = conn.execute("SELECT symbol, interval, running, alerts, autotrade FROM settings WHERE id=1").fetchone()
    conn.close()
    return jsonify(row_to_dict(row))

@app.route("/api/news", methods=["GET"])
def api_news():
    conn = db()
    rows = conn.execute("SELECT * FROM news ORDER BY timestamp DESC LIMIT 200").fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])

@app.route("/api/news_ingest", methods=["POST"])
def api_news_ingest():
    data = request.get_json(force=True)
    headline = data.get("headline","")
    source = data.get("source","manual")
    sentiment, impact = classify_news(headline)
    ts = datetime.utcnow().isoformat()
    conn = db()
    conn.execute("INSERT INTO news (timestamp, source, headline, sentiment, impact) VALUES (?,?,?,?,?)",
                 (ts, source, headline, sentiment, impact))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "sentiment": sentiment, "impact": impact, "timestamp": ts})

# No app.run() — use Gunicorn

