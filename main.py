import sys
import time
import csv
import os
import requests
from datetime import datetime, timezone, timedelta

from scout import SYMBOLS
from trader import load_state, run_symbol
from logger import LOG_FILE, ensure_file
from notifier import send_telegram

TH_TZ = timezone(timedelta(hours=7))
MARKET_URL = "https://api.binance.com"

def get_price(symbol):
    r = requests.get(f"{MARKET_URL}/api/v3/ticker/price", params={"symbol": symbol}, timeout=10)
    r.raise_for_status()
    return float(r.json()["price"])

def run_once():
    print("🚀 เริ่มทำงาน 1 รอบ...")
    state = load_state()
    for symbol in SYMBOLS:
        try:
            run_symbol(symbol, state)
        except Exception as e:
            print(f"❌ {symbol} ผิดพลาด: {e}")
    print("✅ จบ 1 รอบแล้ว")

def send_brief():
    ensure_file()
    now = datetime.now(TH_TZ)
    today = now.strftime("%d/%m/%Y")
    now_str = now.strftime("%d/%m/%Y %H:%M:%S")

    try:
        btc = get_price("BTCUSDT")
        eth = get_price("ETHUSDT")
    except Exception as e:
        print(f"❌ ดึงราคาไม่ผ่าน: {e}")
        btc = eth = 0

    state = load_state()
    positions = state.get("positions", {})

    trades_today = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("time_th", "").startswith(today):
                    trades_today.append(row)

    buys = sum(1 for r in trades_today if r.get("side") == "BUY")
    sells = [r for r in trades_today if r.get("side") == "SELL"]
    total_pnl = 0
    for r in sells:
        try:
            total_pnl += float(r.get("pnl_pct") or 0)
        except:
            pass

    if positions:
        pos_text = "\n".join([f"• {s}: จำนวน {v.get('qty')} ทุน {float(v.get('entry')):,.2f}" for s, v in positions.items()])
    else:
        pos_text = "• ว่างอยู่ ยังไม่ได้ถือเหรียญ"

    msg = (
        f"📋 สรุปบอท (Testnet)\n"
        f"🕒 เวลา: {now_str} น.\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📈 ราคาตอนนี้:\n"
        f"• BTC: ${btc:,.2f}\n"
        f"• ETH: ${eth:,.2f}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"💼 ท่าที่ถืออยู่:\n"
        f"{pos_text}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📝 เทรดวันนี้: ซื้อ {buys} ไม้ ขาย {len(sells)} ไม้\n"
        f"💰 กำไร/ขาดทุนรวมวันนี้: {total_pnl:+.2f}%\n"
        f"━━━━━━━━━━━━━━━\n"
        f"✅ ทั้งหมดนี้คือเงินทดลอง ไม่ใช่เงินจริง"
    )
    print(msg)
    send_telegram(msg)
    print("\n✅ ส่งสรุปเข้า Telegram แล้ว")

def main():
    args = sys.argv
    if "brief" in args:
        print("📋 กำลังทำสรุป...")
        send_brief()
        return
    if "loop" in args:
        print("🔁 เปิดโหมดวนทุก 15 นาที (กด Ctrl+C เพื่อหยุด)...")
        last_brief_hour = -1
        while True:
            run_once()
            now = datetime.now(TH_TZ)
            if now.hour in (7, 19) and now.hour != last_brief_hour and now.minute < 20:
                try:
                    send_brief()
                    last_brief_hour = now.hour
                except Exception as e:
                    print(f"เตือนส่งสรุปไม่ผ่าน: {e}")
            print("⏳ รอ 15 นาที รอบต่อไป...")
            time.sleep(900)
    else:
        run_once()

if __name__ == "__main__":
    main()