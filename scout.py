import time
import requests
from datetime import datetime, timezone, timedelta

TH_TZ = timezone(timedelta(hours=7))
MARKET_URL = "https://api.binance.com"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]


def get_candles(symbol, interval="15m", limit=200):
    """ดึงแท่งเทียน และคืนเฉพาะแท่งที่ปิดแล้ว"""
    r = requests.get(
        f"{MARKET_URL}/api/v3/klines",
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=10,
    )
    r.raise_for_status()

    now_ms = int(time.time() * 1000)
    candles = []
    for k in r.json():
        if k[6] < now_ms:  # k[6] คือเวลาปิดแท่ง
            candles.append({
                "open_time": k[0],
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "volume": float(k[5]),
            })
    return candles


def main():
    print("🔍 Scout กำลังดึงกราฟ 15 นาที...")
    for symbol in SYMBOLS:
        try:
            candles = get_candles(symbol)
            print(f"\n{symbol}: ได้ {len(candles)} แท่งที่ปิดแล้ว")
            for c in candles[-3:]:
                t = datetime.fromtimestamp(c["open_time"] / 1000, TH_TZ)
                print(f"  แท่ง {t:%d/%m %H:%M} น. | ราคาปิด {c['close']:,.2f}")
        except Exception as e:
            print(f"❌ {symbol} ผิดพลาด: {e}")


if __name__ == "__main__":
    main()