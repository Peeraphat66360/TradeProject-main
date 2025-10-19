import MetaTrader5 as mt5   
from influxdb_client import InfluxDBClient, Point, WriteOptions
from datetime import datetime, timezone
import time

# ==================== MT5 Setup ====================
path = r"D:/MetaTrader/terminal64.exe"
if not mt5.initialize(path):
    print("MT5 init failed")
    quit()

symbols = ["EURUSD", "GBPUSD", "USDJPY"]

# ==================== InfluxDB Setup ====================
url = "http://localhost:8086"
token = "D2wMzFHmryrAD-YzFbo6_zVftMagV4PD7GhSAnmKSrW-00THH46fOaBmvsOcF52o77rX8PiqheRlKzqwD20Dlw=="
org = "my-org"
bucket = "KITTIKUN"

client = InfluxDBClient(url=url, token=token, org=org)
write_api = client.write_api(write_options=WriteOptions(batch_size=500, flush_interval=1000))

for symbol in symbols:
    tick = mt5.symbol_info_tick(symbol)
    print(f"RAW TICK for {symbol}:", tick)

# ==================== Ingest Loop ====================
try:
    while True:
        for symbol in symbols:
            tick = mt5.symbol_info_tick(symbol)
            if tick:
                # แก้ปัญหา No value ด้วย default 0
                bid = tick.bid if tick.bid is not None else 0.0
                ask = tick.ask if tick.ask is not None else 0.0
                last = tick.last if tick.last is not None else 0.0
                volume = tick.volume if tick.volume is not None else 0.0

                # Timestamp เป็น ISO8601 string แบบ UTC
                timestamp = datetime.utcfromtimestamp(tick.time) if tick.time else datetime.utcnow()
                timestamp_iso = timestamp.isoformat() + "Z"  # Z = UTC

                point = (
                    Point("ticks")
                    .tag("symbol", symbol)
                    .field("bid", bid)
                    .field("ask", ask)
                    .field("last", last)
                    .field("volume", volume)
                    .time(datetime.utcnow())  # ส่ง datetime object ตรงๆ
                )

                try:
                    print(f"Writing point: symbol={symbol}, bid={bid}, ask={ask}, last={last}, vol={volume}")
                    write_api.write(bucket=bucket, record=point)
                    write_api.flush()  # force write
                    # Debug print
                    print(f"[{timestamp.isoformat()}] {symbol} | bid={bid} ask={ask} last={last} vol={volume}")
                except Exception as e:
                    print(f"InfluxDB write error for {symbol}: {e}")
            else:
                print(f"Error: Could not get tick data for {symbol}")

        time.sleep(0.5)  # เก็บทุก 0.5 วินาที
except KeyboardInterrupt:
    print("Stopped by user")
finally:
    mt5.shutdown()
    client.close()

