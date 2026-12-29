import csv
import os
from datetime import datetime, timezone, timedelta

TH_TZ = timezone(timedelta(hours=7))
LOG_FILE = "trades.csv"
HEADER = ["time_th", "symbol", "side", "price", "qty", "entry", "pnl_pct", "ema20", "ema50", "rsi", "reason"]

def ensure_file():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(HEADER)

def log_trade(symbol, side, price, qty, reason, entry=None, ema20=None, ema50=None, rsi=None, pnl_pct=None):
    ensure_file()
    now_th = datetime.now(TH_TZ).strftime("%d/%m/%Y %H:%M:%S")
    row = [now_th, symbol, side, price, qty,
           entry if entry is not None else "",
           pnl_pct if pnl_pct is not None else "",
           ema20 if ema20 is not None else "",
           ema50 if ema50 is not None else "",
           rsi if rsi is not None else "", reason]
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(row)
    print(f"📝 บันทึก {side} {symbol} ราคา {price} แล้ว")

def show_last(n=5):
    ensure_file()
    with open(LOG_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("📭 สมุดบันทึกยังว่างอยู่ ยังไม่มีเทรดจริง (ปกตินะเพื่อน)")
        return
    print(f"📒 มีทั้งหมด {len(rows)} รายการ ล่าสุด:")
    for r in rows[-n:]:
        print(f"  {r['time_th']} | {r['symbol']} {r['side']} @ {r['price']} | เหตุผล: {r['reason']}")

def main():
    print("📝 Logger กำลังเช็คสมุดบันทึก...")
    show_last()

if __name__ == "__main__":
    main()