# utils/data_fetcher.py
import pandas as pd
import os

def get_latest_data(symbol="BTCUSDT", timeframe="1m"):
    """
    Fetch the latest market data from csv/data directory.
    This is a placeholder — replace with your actual live data fetch logic.
    """
    file_path = f"data/{symbol}_{timeframe}.csv"

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No data file found for {symbol} {timeframe}")

    df = pd.read_csv(file_path)
    
    if df.empty:
        raise ValueError(f"Data file for {symbol} {timeframe} is empty")

    return df.tail(100)  # Return last 100 rows for analysis

