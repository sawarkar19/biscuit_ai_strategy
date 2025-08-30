from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

# Import strategy and telegram alert
# Yeh dono files aapke project me honi chahiye
try:
    from strategy.strategy import run_strategy, stop_strategy
except ImportError:
    def run_strategy(): return "Mock Strategy Started"
    def stop_strategy(): return "Mock Strategy Stopped"

try:
    from telegram.telegram_alert import enable_alerts, disable_alerts
except ImportError:
    def enable_alerts(): return "Mock Alerts Enabled"
    def disable_alerts(): return "Mock Alerts Disabled"

app = FastAPI(title="Biscuit AI Backend Dashboard")

class TradeSettings(BaseModel):
    take_profit: float
    stop_loss: float
    lot_size: float
    auto_trade: bool

@app.get("/")
def home():
    return {"status": "Biscuit AI Backend Running"}

@app.post("/start")
def start_strategy():
    return {"message": run_strategy()}

@app.post("/stop")
def stop_strategy_api():
    return {"message": stop_strategy()}

@app.post("/alerts/on")
def alerts_on():
    return {"message": enable_alerts()}

@app.post("/alerts/off")
def alerts_off():
    return {"message": disable_alerts()}

@app.post("/trade/settings")
def update_trade_settings(settings: TradeSettings):
    with open("../config/trade_settings.json", "w") as f:
        f.write(settings.json())
    return {"message": "Trade settings updated", "settings": settings.dict()}

if __name__ == "__main__":
    uvicorn.run("dashboard.server:app", host="0.0.0.0", port=8000, reload=True)

