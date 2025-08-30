from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, FileResponse
import os
import csv

app = FastAPI()

# Global switches (simulate memory-based config)
settings = {
    "telegram_alerts": True,
    "webhook_trading": False,
    "tp": 50,
    "sl": 20,
    "live_monitoring": False
}

@app.get("/", response_class=HTMLResponse)
def control_panel():
    return f"""
    <html>
        <head><title>Biscuit AI Control Panel</title></head>
        <body style='font-family:Arial'>
            <h2>🥠 Biscuit AI Strategy Control Panel</h2>
            <form method="post" action="/update_settings">
                <p>
                    <label>📢 Telegram Alerts:</label>
                    <input type="checkbox" name="telegram_alerts" {'checked' if settings['telegram_alerts'] else ''}>
                </p>
                <p>
                    <label>🤖 Webhook Auto-Trading:</label>
                    <input type="checkbox" name="webhook_trading" {'checked' if settings['webhook_trading'] else ''}>
                </p>
                <p>
                    <label>🎯 Take Profit (pips):</label>
                    <input type="number" name="tp" value="{settings['tp']}">
                </p>
                <p>
                    <label>🛡️ Stop Loss (pips):</label>
                    <input type="number" name="sl" value="{settings['sl']}">
                </p>
                <p>
                    <label>📡 Live Signal Monitoring:</label>
                    <input type="checkbox" name="live_monitoring" {'checked' if settings['live_monitoring'] else ''}>
                </p>
                <input type="submit" value="💾 Save Settings">
            </form>
            <br>
            <a href="/signal-log" target="_blank">📂 View Signal Log</a>
        </body>
    </html>
    """

@app.post("/update_settings")
def update_settings(
    telegram_alerts: str = Form(None),
    webhook_trading: str = Form(None),
    tp: int = Form(...),
    sl: int = Form(...),
    live_monitoring: str = Form(None),
):
    settings['telegram_alerts'] = bool(telegram_alerts)
    settings['webhook_trading'] = bool(webhook_trading)
    settings['tp'] = tp
    settings['sl'] = sl
    settings['live_monitoring'] = bool(live_monitoring)
    return HTMLResponse("<h3>✅ Settings Updated! <a href='/'>Back</a></h3>")

@app.get("/signal-log")
def get_signal_log():
    filepath = "signals/signal_log.csv"
    if os.path.exists(filepath):
        return FileResponse(filepath, media_type='text/csv', filename="signal_log.csv")
    return {"message": "No signal log found."}

