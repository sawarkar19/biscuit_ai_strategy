#!/bin/bash

cd ~/biscuit_ai_backend || exit

mkdir -p ai_engine
mkdir -p broker
mkdir -p data
mkdir -p logs
mkdir -p models
mkdir -p signals
mkdir -p telegram
mkdir -p training
mkdir -p utils

touch ai_engine/predict.py
touch broker/send_order.py
touch data/fetch_binance.py
touch logs/.keep
touch models/.keep
touch signals/signal_logger.py
touch telegram/telegram_alert.py
touch training/train_model.py
touch utils/helpers.py
touch fetch_live_data.py
touch requirements.txt
touch README.md

echo "✅ Folder structure and placeholder files created successfully."

