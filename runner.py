import time
import pandas as pd
from ai_engine.biscuit_detector import BiscuitAI
from fetch_live_data import get_live_data
from utils.logger import log_info
# from telegram_alert import send_alert  # Uncomment if telegram_alert.py present
# from utils.csv_logger import log_signal  # Uncomment if csv_logger.py present

REFRESH_INTERVAL = 10  # seconds

if __name__ == "__main__":
    log_info("Starting Biscuit AI Runner...")

    # Load AI
    ai = BiscuitAI()

    while True:
        try:
            # Fetch latest market data
            latest_data = get_live_data()

            has_data = False
            if isinstance(latest_data, pd.DataFrame):
                has_data = not latest_data.empty
            elif latest_data is not None:
                has_data = bool(latest_data)

            if has_data:
                signal = ai.confirm_pattern(latest_data)

                if signal == 1:
                    log_info("[SIGNAL] BUY detected")
                    # send_alert("BUY signal detected!")  # Optional
                    # log_signal(latest_data, "BUY")
                elif signal == -1:
                    log_info("[SIGNAL] SELL detected")
                    # send_alert("SELL signal detected!")  # Optional
                    # log_signal(latest_data, "SELL")
                else:
                    log_info("[SIGNAL] No trade signal")
            else:
                log_info("No live data fetched.")

        except Exception as e:
            log_info(f"[ERROR] {e}")

        time.sleep(REFRESH_INTERVAL)

