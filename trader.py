import os
import sys
import time
import json
import hmac
import hashlib
from decimal import Decimal, ROUND_DOWN
from urllib.parse import urlencode
import requests
from scout import SYMBOLS
from signal_agent import analyze
from logger import log_trade
from notifier import send_telegram

BASE_URL = "https://testnet.binance.vision"  # เงินทดลองเท่านั้น
API_KEY = os.environ.get("BINANCE_API_KEY", "")
API_SECRET = os.environ.get("BINANCE_SECRET", "")
TRADE_USDT = 10
STOP_LOSS = 0.02
STATE_FILE = "positions.json"

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"positions": {}, "last_buy": {}}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def check(r):
    if r.status_code != 200:
        raise RuntimeError(f"Binance ตอบ {r.status_code}: {r.text}")
    return r.json()

def public_get(path, symbol):
    return check(requests.get(BASE_URL + path, params={"symbol": symbol}, timeout=10))

def order(symbol, side, **extra):
    params = {"symbol": symbol, "side": side, "type": "MARKET",
              "newOrderRespType": "FULL", **extra,
              "timestamp": int(time.time() * 1000)}
    query = urlencode(params)
    sig = hmac.new(API_SECRET.encode(), query.encode(), hashlib.sha256).hexdigest()
    result = check(requests.post(f"{BASE_URL}/api/v3/order?{query}&signature={sig}",
        headers={"X-MBX-APIKEY": API_KEY}, timeout=10))
    if Decimal(result["executedQty"]) == 0:
        raise RuntimeError("คำสั่งไม่ถูกจับคู่ ยังไม่มีการซื้อขาย")
    return result

def buy(symbol):
    o = order(symbol, "BUY", quoteOrderQty=TRADE_USDT)
    qty = Decimal(o["executedQty"])
    entry = Decimal(o["cummulativeQuoteQty"]) / qty
    coin = symbol.replace("USDT", "")
    fee = sum((Decimal(f["commission"]) for f in o["fills"] if f["commissionAsset"] == coin), Decimal("0"))
    return {"qty": str(qty - fee), "entry": float(entry)}

def sell(symbol, qty):
    info = public_get("/api/v3/exchangeInfo", symbol)
    lot = next(f for f in info["symbols"][0]["filters"] if f["filterType"] == "LOT_SIZE")
    step = Decimal(lot["stepSize"])
    amount = (Decimal(qty) / step).to_integral_value(ROUND_DOWN) * step
    o = order(symbol, "SELL", quantity=format(amount.normalize(), "f"))
    sold = Decimal(o["executedQty"])
    price = float(Decimal(o["cummulativeQuoteQty"]) / sold)
    return price, amount - sold

def close_position(symbol, state, reason, s=None):
    pos = state["positions"][symbol]
    price, left = sell(symbol, pos["qty"])
    if left > 0:
        pos["qty"] = str(left)
    else:
        del state["positions"][symbol]
    save_state(state)
    pct = (price / pos["entry"] - 1) * 100
    ema20 = s["ema20"] if s else None
    ema50 = s["ema50"] if s else None
    rsi = s["rsi"] if s else None
    log_trade(symbol, "SELL", price, pos["qty"], reason, entry=pos["entry"], ema20=ema20, ema50=ema50, rsi=rsi, pnl_pct=round(pct, 2))
    try:
        send_telegram(f"🔴 ขาย {symbol}\nราคา: {price:,.2f}\nกำไร/ขาดทุน: {pct:+.2f}%\nเหตุผล: {reason}")
    except Exception as e:
        print(f"เตือนส่ง Telegram ไม่ผ่าน: {e}")
    print(f"🔴 {symbol}: ขายที่ {price:,.2f} ({pct:+.2f}%) เพราะ{reason}")

def run_symbol(symbol, state):
    pos = state["positions"].get(symbol)
    if pos:
        price = float(public_get("/api/v3/ticker/price", symbol)["price"])
        if price <= pos["entry"] * (1 - STOP_LOSS):
            s_now = analyze(symbol)
            close_position(symbol, state, "ถึงจุดตัดขาดทุน 2%", s_now)
            return
    s = analyze(symbol)
    if pos:
        if s["ema20"] < s["ema50"]:
            close_position(symbol, state, "EMA20 ต่ำกว่า EMA50", s)
        else:
            print(f"🟡 {symbol}: ถือต่อ")
    elif s["action"] == "BUY" and state["last_buy"].get(symbol) != s["candle_time"]:
        pos = buy(symbol)
        state["positions"][symbol] = pos
        state["last_buy"][symbol] = s["candle_time"]
        save_state(state)
        log_trade(symbol, "BUY", pos["entry"], pos["qty"], s["reason"], entry=pos["entry"], ema20=s["ema20"], ema50=s["ema50"], rsi=s["rsi"])
        try:
            send_telegram(f"🟢 ซื้อ {symbol}\nราคา: {pos['entry']:,.2f}\nจำนวน: {pos['qty']}\nเหตุผล: {s['reason']}")
        except Exception as e:
            print(f"เตือนส่ง Telegram ไม่ผ่าน: {e}")
        print(f"🟢 {symbol}: ซื้อที่ {pos['entry']:,.2f}")
    else:
        print(f"⚪ {symbol}: สัญญาณ {s['action']} ไม่มีอะไรต้องทำ")

def test_order():
    print("🧪 ทดสอบซื้อแล้วขาย BTC ด้วยเงินทดลอง...")
    pos = buy("BTCUSDT")
    print(f"  ซื้อ {pos['qty']} BTC ที่ {pos['entry']:,.2f}")
    price, left = sell("BTCUSDT", pos["qty"])
    print(f"  ขายที่ {price:,.2f} | เหลือค้าง {left}")
    print("✅ ส่งคำสั่งซื้อและขายได้แล้ว")

def main():
    if "test" in sys.argv:
        test_order()
        return
    print("💼 Trader กำลังทำงาน (Testnet)...")
    state = load_state()
    for symbol in SYMBOLS:
        try:
            run_symbol(symbol, state)
        except Exception as e:
            print(f"❌ {symbol} ผิดพลาด: {e}")

if __name__ == "__main__":
    main()