# utils/csv_logger.py
import csv
import os
from datetime import datetime

LOGS_DIR = "logs"
SIGNALS_FILE = os.path.join(LOGS_DIR, "signals.csv")

# Ensure logs directory exists
os.makedirs(LOGS_DIR, exist_ok=True)

def log_signal(symbol, signal_type, confidence, extra_info=None):
    """
    Logs trading signals to CSV file.
    """
    file_exists = os.path.exists(SIGNALS_FILE)

    with open(SIGNALS_FILE, mode="a", newline="") as file:
        writer = csv.writer(file)

        # Write header if file is new
        if not file_exists:
            writer.writerow(["Timestamp", "Symbol", "Signal", "Confidence", "Extra Info"])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            symbol,
            signal_type,
            confidence,
            extra_info if extra_info else ""
        ])

