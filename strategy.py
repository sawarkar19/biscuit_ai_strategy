# strategy.py
import subprocess
import pandas as pd
import io
import sys
from telegram.telegram_alert import send_telegram_message
#from telegram_alert import send_telegram_message   # 🔹 Import added

def run_fetch(symbol="BTCUSDT"):
    result = subprocess.run(
        ["python3", "fetch_live_data.py", symbol],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        print("Error fetching data:", result.stderr)
        sys.exit(1)
    return pd.read_csv(io.StringIO(result.stdout), delim_whitespace=True)

def analyze(df: pd.DataFrame):
    last_row = df.iloc[-1]
    print("\n📊 Latest Candle:")
    print(last_row)

    # Dummy AI Biscuit logic (example)
    if float(last_row["close"]) > float(last_row["open"]):
        signal = "BUY"
    elif float(last_row["close"]) < float(last_row["open"]):
        signal = "SELL"
    else:
        signal = "NO TRADE"

    message = f"✅ Biscuit AI Signal: {signal}\nSymbol: {sys.argv[1]}\nPrice: {last_row['close']}"
    print(message)

    # 🔹 Send Telegram Alert
    send_telegram_message(message)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 strategy.py <SYMBOL>")
        sys.exit(1)

    df = run_fetch(sys.argv[1])
    analyze(df)

