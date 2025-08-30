# utils/logger.py
import os
from datetime import datetime

# Ensure logs folder exists
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

LOG_FILE = os.path.join(LOG_DIR, "app.log")

def _write_log(level, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] [{level}] {message}"
    print(log_line)
    with open(LOG_FILE, "a") as f:
        f.write(log_line + "\n")

def log_info(message):
    _write_log("INFO", message)

def log_warning(message):
    _write_log("WARNING", message)

def log_error(message):
    _write_log("ERROR", message)

