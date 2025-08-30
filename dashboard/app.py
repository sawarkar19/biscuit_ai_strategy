<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <title>Biscuit AI Pro Dashboard</title>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <link rel="preconnect" href="https://fonts.gstatic.com"/>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet"/>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    :root { --bg:#0e1116; --card:#151923; --muted:#9aa4b2; --good:#14b85a; --bad:#ff4d4f; --brand:#3b82f6; }
    body{margin:0;font-family:Inter,system-ui;background:var(--bg);color:#fff;}
    .wrap{display:grid;grid-template-columns:260px 1fr; min-height:100vh;}
    .side{background:#0c0f15;border-right:1px solid #1d2230;padding:18px;}
    .main{padding:18px;display:grid;grid-template-rows:auto auto 1fr; gap:12px;}
    h1{margin:0 0 14px 0;font-size:20px;letter-spacing:.2px}
    .btn{display:inline-block;padding:10px 14px;border-radius:10px;background:#1e2433;border:1px solid #263049;color:#fff;cursor:pointer}
    .btn.primary{background:var(--brand);border-color:#3a6edc}
    .btn.good{background:var(--good)}
    .btn.bad{background:#c0392b}
    .row{display:flex;gap:8px;flex-wrap:wrap}
    .card{background:var(--card);border:1px solid #1d2230;border-radius:16px;padding:14px}
    .kpis{display:grid;grid-template-columns:repeat(4,1fr); gap:10px}
    .kpi .v{font-size:20px;font-weight:700;margin-top:6px}
    select{background:#1e2433;border:1px solid #2a3348;color:#fff;border-radius:10px;padding:8px 10px}
    table{width:100%;border-collapse:collapse;font-size:13px}
    th,td{border-bottom:1px solid #232a3b;padding:8px;text-align:left}
    .green{color:var(--good)} .red{color:var(--bad)} .muted{color:var(--muted)}
    .news-item{display:flex;justify-content:space-between;gap:10px;border-bottom:1px dashed #2a3348;padding:8px 0}
    .pill{padding:4px 8px;border-radius:999px;background:#1f2636;border:1px solid #2a3246;font-size:12px}
  </style>
</head>
<body>
<div class="wrap">
  <aside class="side">
    <h1>⚙️ Controls</h1>
    <div class="card">
      <div class="row" style="margin-bottom:10px">
        <button id="btnStart" class="btn good">▶ Start</button>
        <button id="btnStop" class="btn bad">⏹ Stop</button>
      </div>
      <div class="row" style="margin-bottom:10px">
        <button id="btnAlerts" class="btn">🔔 Alerts</button>
        <button id="btnAuto" class="btn">🤖 Auto-Trade</button>
      </div>
      <div class="row">
        <select id="symbol">
          <option>BTCUSDT</option>
          <option>ETHUSDT</option>
          <option>XAUUSD</option>
        </select>
        <select id="interval">
          <option>1m</option><option>3m</option><option>5m</option>
          <option>15m</option><option>1h</option><option>4h</option>
        </select>
        <button id="btnApply" class="btn primary">Apply</button>
      </div>
      <div id="state" class="muted" style="margin-top:10px"></div>
    </div>

    <h1 style="margin-top:18px">📰 AI News</h1>
    <div class="card">
      <form id="newsForm">
        <input id="headline" placeholder="Add headline..." style="width:100%;padding:10px;border-radius:10px;border:1px solid #2a3348;background:#0f1420;color:#fff;margin-bottom:8px"/>
        <button class="btn primary" type="submit">Classify & Save</button>
      </form>
      <div id="news" style="margin-top:10px"></div>
    </div>
  </aside>

  <main class="main">
    <div class="kpis">
      <div class="card kpi"><div class="muted">Trades</div><div class="v" id="k_trades">0</div></div>
      <div class="card kpi"><div class="muted">Wins</div><div class="v" id="k_wins">0</div></div>
      <div class="card kpi"><div class="muted">Win %</div><div class="v" id="k_winr">0%</div></div>
      <div class="card kpi"><div class="muted">P/L</div><div class="v" id="k_pnl">$0</div></div>
    </div>

    <div class="card">
      <canvas id="chart" height="140"></canvas>
    </div>

    <div class="card">
      <div class="row" style="justify-content:space-between;align-items:center">
        <h1>📈 Live Biscuit Signals</h1>
        <span class="muted" id="updated"></span>
      </div>
      <table id="sigTable">
        <thead><tr>
          <th>Time</th><th>Symbol</th><th>Signal</th><th>Price</th><th>Reason</th><th>PnL</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </main>
</div>

<script>
let chart, lastStamp="";

async function api(path, opts={}) {
  const r = await fetch(path, {headers:{'Content-Type':'application/json'}, ...opts});
  return r.json();
}
function fmtTs(t){ return new Date(t).toLocaleString() }

async function refreshAll(){
  const [state,kpis,candles,signals,news] = await Promise.all([
    api('/api/state'), api('/api/kpis'), api('/api/candles'), api('/api/signals'), api('/api/news')
  ]);

  // state
  document.getElementById('state').innerHTML =
    `Trading: <b>${state.trading_active?'Active ✅':'Stopped ❌'}</b> &nbsp; | ` +
    `Alerts: <b>${state.alerts_active?'On 🔔':'Off 🔕'}</b> &nbsp; | ` +
    `Auto-Trade: <b>${state.autotrade_active?'On 🤖':'Off'}</b> &nbsp; | ` +
    `Symbol: <b>${state.symbol}</b> &nbsp; | TF: <b>${state.interval}</b>`;
  document.getElementById('symbol').value = state.symbol;
  document.getElementById('interval').value = state.interval;

  // KPIs
  k_trades.textContent = kpis.trades;
  k_wins.textContent = kpis.wins;
  k_winr.textContent = kpis.win_rate + '%';
  k_pnl.textContent = (kpis.pnl_total>=0?'+$':'-$') + Math.abs(kpis.pnl_total);

  // Chart
  const labels = candles.map(c=>c.timestamp);
  const closes = candles.map(c=>c.close);
  const sigMarks = signals.map(s=>({x:s.timestamp, y:s.price, t:s.signal}));

  if(!chart){
    const ctx = document.getElementById('chart').getContext('2d');
    chart = new Chart(ctx,{
      type:'line',
      data:{
        labels, datasets:[
          {label:'Close', data: closes, pointRadius:0, borderWidth:1.6, tension:.2},
          {label:'Signals', data: sigMarks.map(m=>m.y), pointRadius:4, showLine:false}
        ]
      },
      options:{
        plugins:{legend:{display:false}},
        scales:{x:{display:false}}
      }
    });
  }else{
    chart.data.labels = labels;
    chart.data.datasets[0].data = closes;
    chart.data.datasets[1].data = sigMarks.map(m=>m.y);
    chart.update();
  }

  // Table
  const tb = document.querySelector('#sigTable tbody');
  tb.innerHTML='';
  signals.slice(-50).reverse().forEach(s=>{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${fmtTs(s.timestamp)}</td>
      <td>${s.symbol}</td>
      <td class="${s.signal==='BUY'?'green':(s.signal==='SELL'?'red':'')}">${s.signal}</td>
      <td>${s.price}</td>
      <td class="muted">${s.reason||''}</td>
      <td>${(s.pnl!=null)?s.pnl:''}</td>`;
    tb.appendChild(tr);
  });
  document.getElementById('updated').textContent = 'Updated: '+ new Date().toLocaleTimeString();

  // News
  const nbox = document.getElementById('news'); nbox.innerHTML='';
  news.slice(-8).reverse().forEach(n=>{
    const row = document.createElement('div');
    row.className='news-item';
    row.innerHTML = `<div><div>${n.headline}</div><div class="muted">${n.source||''}</div></div>
                     <div class="pill">${n.impact} (${n.score.toFixed(1)})</div>`;
    nbox.appendChild(row);
  });
}

btnStart.onclick = async()=>{ await api('/api/start',{method:'POST'}); refreshAll(); }
btnStop.onclick  = async()=>{ await api('/api/stop',{method:'POST'}); refreshAll(); }
btnAlerts.onclick= async()=>{ await api('/api/toggle', {method:'POST', body:JSON.stringify({key:'alerts_active'})}); refreshAll(); }
btnAuto.onclick  = async()=>{ await api('/api/toggle', {method:'POST', body:JSON.stringify({key:'autotrade_active'})}); refreshAll(); }
btnApply.onclick = async()=>{
  const symbol = document.getElementById('symbol').value;
  const interval = document.getElementById('interval').value;
  await api('/api/set',{method:'POST', body:JSON.stringify({symbol, interval})});
  refreshAll();
}
document.getElementById('newsForm').addEventListener('submit', async (e)=>{
  e.preventDefault();
  const headline = document.getElementById('headline').value.trim();
  if(!headline) return;
  await api('/api/news', {method:'POST', body:JSON.stringify({headline})});
  document.getElementById('headline').value='';
  refreshAll();
});

refreshAll();
setInterval(refreshAll, 5000);
</script>
</body>
</html>

