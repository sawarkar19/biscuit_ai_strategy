# ai_engine/ai_filters.py
import pandas as pd

class AIFilters:
    def __init__(self, fast=20, slow=50, atr_len=14, vol_threshold=0.0005):
        self.fast = fast; self.slow = slow; self.atr_len = atr_len; self.vol_threshold = vol_threshold

    def _atr(self, df, n):
        hl = df['high'] - df['low']
        hc = (df['high'] - df['close'].shift()).abs()
        lc = (df['low'] - df['close'].shift()).abs()
        tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
        return tr.rolling(n).mean()

    def trend_filter(self, df):
        if len(df) < self.slow + 1: return "sideways"
        ma_fast = df['close'].rolling(window=self.fast).mean().iloc[-1]
        ma_slow = df['close'].rolling(window=self.slow).mean().iloc[-1]
        if pd.isna(ma_fast) or pd.isna(ma_slow): return "sideways"
        if ma_fast > ma_slow: return "bullish"
        if ma_fast < ma_slow: return "bearish"
        return "sideways"

    def volatility_filter(self, df):
        if len(df) < max(self.atr_len, 50): return False
        atr = self._atr(df, self.atr_len).iloc[-1]
        avg = df['close'].iloc[-50:].mean()
        if pd.isna(atr) or pd.isna(avg) or avg==0: return False
        return (atr/avg) > self.vol_threshold

    def session_filter(self, df, asset):
        if 'timestamp' in df.columns:
            ts = pd.to_datetime(df['timestamp'].iloc[-1], errors='coerce')
        else:
            ts = pd.to_datetime(df.index[-1], errors='coerce')
        if pd.isna(ts): return True
        hour = ts.hour
        asset = (asset or "").upper()
        if "BTC" in asset or "ETH" in asset: return not (2 <= hour <= 5)
        return True

