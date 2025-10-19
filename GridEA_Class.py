import threading
import time
import random
from datetime import datetime, timezone
from influxdb_client import InfluxDBClient, Point, WriteOptions

# ==========================
# InfluxDB Setup
# ==========================
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "D2wMzFHmryrAD-YzFbo6_zVftMagV4PD7GhSAnmKSrW-00THH46fOaBmvsOcF52o77rX8PiqheRlKzqwD20Dlw=="
INFLUX_ORG = "YOUR_ORG"
INFLUX_BUCKET = "KITTIKUN"

client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = client.write_api(write_options=WriteOptions(batch_size=1))  # เขียนทีละจุดเพื่อ real-time

# ==========================
# Candlestick Pattern Class
# ==========================
class CandlestickPatterns:
    @staticmethod
    def is_bullish_engulfing(open_prev, close_prev, open_curr, close_curr):
        if close_prev < open_prev and close_curr > open_curr:
            if open_curr < close_prev and close_curr > open_prev:
                return True
        return False

    @staticmethod
    def is_bearish_engulfing(open_prev, close_prev, open_curr, close_curr):
        if close_prev > open_prev and close_curr < open_curr:
            if open_curr > close_prev and close_curr < open_prev:
                return True
        return False

    @staticmethod
    def is_doji(open_curr, close_curr, high_curr, low_curr, threshold=0.1):
        body = abs(close_curr - open_curr)
        candle_range = high_curr - low_curr
        if candle_range == 0:
            return False
        return body <= threshold * candle_range

    @staticmethod
    def is_long_legged_doji(open_curr, close_curr, high_curr, low_curr, threshold=0.1):
        if not CandlestickPatterns.is_doji(open_curr, close_curr, high_curr, low_curr, threshold):
            return False
        mid = (open_curr + close_curr) / 2.0
        upper = high_curr - mid
        lower = mid - low_curr
        if upper > (high_curr - low_curr) * 0.4 and lower > (high_curr - low_curr) * 0.4:
            return True
        return False

    @staticmethod
    def is_marubozu(open_curr, close_curr, high_curr, low_curr, tolerance=0.0001):
        if (abs(high_curr - max(open_curr, close_curr)) <= tolerance and
                abs(low_curr - min(open_curr, close_curr)) <= tolerance):
            return True
        return False

# ==========================
# Trading Bot Class
# ==========================
class TradingBot(threading.Thread):
    def __init__(self, name, symbol):
        super().__init__()
        self.name = name
        self.symbol = symbol
        self.running = True

    def write_to_influx(self, pattern_name):
        point = Point("candlestick_patterns") \
            .tag("symbol", self.symbol) \
            .tag("bot_name", self.name) \
            .field("pattern_detected", pattern_name) \
            .time(datetime.now(timezone.utc))
        write_api.write(bucket=INFLUX_BUCKET, record=point)

    def run(self):
        print(f"[{self.name}] Started on {self.symbol}")
        while self.running:
            # จำลองแท่งเทียน
            o_prev, c_prev = round(random.uniform(1.1000, 1.2000), 4), round(random.uniform(1.1000, 1.2000), 4)
            o_curr, c_curr = round(random.uniform(1.1000, 1.2000), 4), round(random.uniform(1.1000, 1.2000), 4)
            h_curr, l_curr = max(o_curr, c_curr) + 0.0020, min(o_curr, c_curr) - 0.0020

            # ตรวจแพทเทิร์นและบันทึก
            if CandlestickPatterns.is_bullish_engulfing(o_prev, c_prev, o_curr, c_curr):
                print(f"[{self.name}] Bullish Engulfing detected on {self.symbol}")
                self.write_to_influx("Bullish Engulfing")
            if CandlestickPatterns.is_bearish_engulfing(o_prev, c_prev, o_curr, c_curr):
                print(f"[{self.name}] Bearish Engulfing detected on {self.symbol}")
                self.write_to_influx("Bearish Engulfing")
            if CandlestickPatterns.is_doji(o_curr, c_curr, h_curr, l_curr):
                print(f"[{self.name}] Doji detected on {self.symbol}")
                self.write_to_influx("Doji")
            if CandlestickPatterns.is_long_legged_doji(o_curr, c_curr, h_curr, l_curr):
                print(f"[{self.name}] Long Legged Doji detected on {self.symbol}")
                self.write_to_influx("Long Legged Doji")
            if CandlestickPatterns.is_marubozu(o_curr, c_curr, h_curr, l_curr):
                print(f"[{self.name}] Marubozu detected on {self.symbol}")
                self.write_to_influx("Marubozu")

            time.sleep(2)

    def stop(self):
        self.running = False

# ==========================
# Auto Create Bots
# ==========================
if __name__ == "__main__":
    symbols = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD"]
    bots = []

    for i, sym in enumerate(symbols, start=1):
        bot = TradingBot(f"Bot-{i}", sym)
        bots.append(bot)
        bot.start()

    print("\n✅ All bots started automatically!\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n⏹ Stopping all bots...")
        for bot in bots:
            bot.stop()
