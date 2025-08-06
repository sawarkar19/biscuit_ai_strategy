from data.fetch_binance import fetch_binance_candles

symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
intervals = ["1m", "3m"]

for interval in intervals:
    print(f"\n⏳ Fetching {interval} data")
    for symbol in symbols:
        print(f"Fetching {interval} data for {symbol}")
        df = fetch_binance_candles(symbol, interval=interval, limit=10)
        if df.empty:
            print(f"❌ No data returned for {symbol}")
        else:
            print(f"✅ {symbol} ({interval}) Data:")
            print(df.head())

