import requests
import pandas as pd
from datetime import datetime

def fetch_binance_candles(symbol="BTCUSDT", interval="1m", limit=10):
    url = f"https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        raw_data = response.json()

        # Parse and format data
        data = []
        for entry in raw_data:
            data.append({
                "timestamp": datetime.fromtimestamp(entry[0] / 1000),
                "open": float(entry[1]),
                "high": float(entry[2]),
                "low": float(entry[3]),
                "close": float(entry[4]),
                "volume": float(entry[5])
            })

        df = pd.DataFrame(data)
        return df

    except requests.exceptions.RequestException as e:
        print(f"Error fetching {symbol} candles: {e}")
        return None

