# ai_engine/biscuit_detector.py
import pandas as pd
import numpy as np

class BiscuitDetector:
    def __init__(self, lookback=20, box_len=6, atr_len=14, box_mult=0.6):
        self.lookback = lookback
        self.box_len = box_len
        self.atr_len = atr_len
        self.box_mult = box_mult

    def _atr(self, df, n):
        hl = df['high'] - df['low']
        hc = (df['high'] - df['close'].shift()).abs()
        lc = (df['low'] - df['close'].shift()).abs()
        tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
        return tr.rolling(n).mean()

    def detect(self, df: pd.DataFrame):
        if df is None or df.empty:
            return "NONE"
        need = max(self.lookback, self.atr_len) + self.box_len + 1
        if len(df) < need:
            return "NONE"
        data = df.copy()
        for col in ["open","high","low","close"]:
            if col not in data.columns: return "NONE"
        data['atr'] = self._atr(data, self.atr_len)
        cons = data.iloc[-(self.box_len+1):-1]
        high_box = cons['high'].max(); low_box = cons['low'].min()
        box_h = high_box - low_box
        recent_atr = data['atr'].iloc[-self.lookback:].mean()
        if pd.isna(recent_atr) or recent_atr==0: return "NONE"
        if box_h > self.box_mult * recent_atr: return "NONE"
        last = data.iloc[-1]
        if last['close'] > high_box and last['open'] >= low_box: return "BUY"
        if last['close'] < low_box and last['open'] <= high_box: return "SELL"
        return "NONE"

