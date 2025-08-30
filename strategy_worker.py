# biscuit_ai_backend/strategy_worker.py
import os, time, sqlite3
from datetime import datetime
import pandas as pd

from fetch_live_data import fetch_live_data
from ai_engine.biscuit_detector import BiscuitDetector
from ai_engine.ai_filters import AIFilters

try:
    from telegram.telegram_alert import send_telegram_message
except Exception:
    def send_telegram_message(msg): print("TELEGRAM NOT CONFIGURED:", msg)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "biscuit_ai.db"))
CANDLES_CSV = os.getenv("CANDLES_FILE", os.path.join(BASE_DIR, "latest_candles.csv"))
SIGNALS_CSV = os.getenv("SIGNALS_FILE", os.path.join(BASE_DIR, "signals.csv"))
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "10"))

detector = BiscuitDetector()
filters = AIFilters()

def db():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; return conn

def read_settings():
    conn = db(); cur = conn.cursor(); cur.execute("SELECT k,v FROM settings"); rows = cur.fetchall(); conn.close()
    st = {r["k"]: r["v"] for r in rows} if rows else {}
    return {
        "trading_active": st.get("trading_active","false")=="true",
        "alerts_active": st.get("alerts_active","true")=="true",
        "autotrade_active": st.get("autotrade_active","false")=="true",
        "symbol": st.get("symbol","BTCUSDT"),
        "interval": st.get("interval","1m")
    }

def ensure_files():
    if not os.path.exists(SIGNALS_CSV):
        pd.DataFrame(columns=["timestamp","symbol","signal","price","confidence","trend","reason","pnl"]).to_csv(SIGNALS_CSV, index=False)
    # create DB and tables if not exist
    conn = db(); cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS signals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT, symbol TEXT, signal TEXT, price REAL, confidence TEXT, trend TEXT, reason TEXT, pnl REAL
    )""")
    # ensure settings table exists (but do not overwrite)
    cur.execute("""CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL)""")
    # ensure defaults
    for k,v in [("trading_active","false"),("alerts_active","true"),("autotrade_active","false"),("symbol","BTCUSDT"),("interval","1m")]:
        cur.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", (k,v))
    conn.commit(); conn.close()

def append_signal_db(ts, symbol, signal, price, confidence, trend, reason=None, pnl=None):
    # CSV append
    row = {"timestamp": ts, "symbol": symbol, "signal": signal, "price": price, "confidence": confidence, "trend": trend, "reason": reason or "", "pnl": pnl}
    pd.DataFrame([row]).to_csv(SIGNALS_CSV, mode="a", header=False, index=False)
    # DB insert
    conn = db(); cur = conn.cursor()
    cur.execute("INSERT INTO signals(timestamp,symbol,signal,price,confidence,trend,reason,pnl) VALUES(?,?,?,?,?,?,?,?)",
                (ts,symbol,signal,price,confidence,trend,reason,pnl))
    conn.commit(); conn.close()

def run_loop():
    ensure_files()
    last_key = None
    print("🚀 Strategy worker started.")
    while True:
        try:
            S = read_settings()
            if not S["trading_active"]:
                # worker paused
                time.sleep(POLL_SECONDS); continue
            symbol = S["symbol"]; interval = S["interval"]; alerts_on = S["alerts_active"]

            df = fetch_live_data(symbol, interval=interval.replace("m",""), limit=200) if isinstance(interval,str) and interval.endswith("m") else fetch_live_data(symbol, interval=interval, limit=200)
            # Note: fetch_live_data expects 'interval' format per your function. Adjust if needed.
            if df is None or df.empty:
                print(datetime.utcnow().isoformat(), "- no data")
                time.sleep(POLL_SECONDS); continue

            # write candles CSV (for dashboard)
            try:
                out = df.copy()
                if "timestamp" in out.columns:
                    out["timestamp"] = out["timestamp"].astype(str)
                out.to_csv(CANDLES_CSV, index=False)
            except Exception as e:
                print("write candles error:", e)

            # detect
            sig = detector.detect(df)  # returns "BUY"/"SELL"/"NONE"
            if not sig or sig == "NONE":
                time.sleep(POLL_SECONDS); continue

            trend = filters.trend_filter(df)
            vol_ok = filters.volatility_filter(df)
            sess_ok = filters.session_filter(df, symbol)

            price = float(df['close'].iloc[-1])
            ts_iso = str(df['timestamp'].iloc[-1]) if 'timestamp' in df.columns else datetime.utcnow().isoformat()

            if not (vol_ok and sess_ok):
                confidence = "rejected"
            else:
                confidence = "high" if ((sig=="BUY" and trend=="bullish") or (sig=="SELL" and trend=="bearish")) else "medium"

            key = f"{ts_iso[:16]}-{symbol}-{sig}"
            if key == last_key and confidence!="rejected":
                time.sleep(POLL_SECONDS); continue

            # compute simple pnl placeholder (later replace with trade outcome)
            pnl = None

            append_signal_db(ts_iso, symbol, sig, price, confidence, trend, reason="biscuit", pnl=pnl)
            print(f"{datetime.utcnow().isoformat()} | {symbol} | {sig} | {price} | {confidence} | {trend}")

            if alerts_on and confidence!="rejected":
                try:
                    send_telegram_message(f"Biscuit Signal: {sig} {symbol} @{price} confidence={confidence}")
                except Exception as e:
                    print("telegram send error:", e)

            if confidence!="rejected":
                last_key = key

            time.sleep(POLL_SECONDS)

        except Exception as e:
            print("loop error:", e)
            time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    run_loop()

