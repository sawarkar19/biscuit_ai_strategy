import os
import requests
import pandas as pd
from datetime import datetime, timezone
from typing import Optional

BINANCE_BASE = "https://api.binance.com"

def _binance_klines(symbol: str, interval: str = "1m", limit: int = 100):
    """
    Fetch klines from Binance public API (no API key needed).
    """
    url = f"{BINANCE_BASE}/api/v3/klines"
    params = {"symbol": symbol.upper(), "interval": interval, "limit": limit}
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"⚠️ Binance fetch error: {e}")
        return None

def fetch_live_data(symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 120) -> Optional[pd.DataFrame]:
    """
    Returns a DataFrame with columns: timestamp, open, high, low, close, volume (UTC timestamps).
    """
    raw = _binance_klines(symbol, interval=interval, limit=limit)
    if not raw:
        return None

    rows = []
    for k in raw:
        try:
            ts = datetime.fromtimestamp(k[0] / 1000, tz=timezone.utc).replace(tzinfo=None)
            rows.append({
                "timestamp": ts,
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "volume": float(k[5]),
            })
        except Exception:
            continue

    if not rows:
        print("⚠️ No rows parsed from Binance response.")
        return None

    df = pd.DataFrame(rows)
    return df

if __name__ == "__main__":
    symbol = os.getenv("SYMBOL", "BTCUSDT")
    interval = os.getenv("INTERVAL", "1m")
    try:
        limit = int(os.getenv("LIMIT", "120"))
    except Exception:
        limit = 120

    df = fetch_live_data(symbol, interval=interval, limit=limit)
    if df is None:
        print("⚠️ Failed to fetch data.")
    else:
        print(df.tail())

