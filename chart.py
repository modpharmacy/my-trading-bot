import csv
import os
from datetime import datetime, timezone, timedelta
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scout import get_candles
from signal_agent import ema, rsi, analyze

TH_TZ = timezone(timedelta(hours=7))

def rsi_full(closes, period=14):
    out = [None] * len(closes)
    for i in range(period, len(closes)):
        out[i] = rsi(closes[:i+1], period)
    return out

def load_trade_times(symbol):
    trades = []
    if not os.path.exists("trades.csv"):
        return trades
    with open("trades.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("symbol") != symbol:
                continue
            try:
                dt = datetime.strptime(row["time_th"], "%d/%m/%Y %H:%M:%S").replace(tzinfo=TH_TZ)
                price = float(row["price"])
                trades.append({"time_ms": int(dt.timestamp()*1000), "side": row["side"], "price": price})
            except:
                pass
    return trades

def draw_one(symbol):
    print(f"กำลังวาด {symbol}...")
    candles = get_candles(symbol)
    closes = [c["close"] for c in candles]
    times = [c["open_time"] for c in candles]

    # คำนวณบนข้อมูลยาวๆ แล้วตัดมาโชว์แค่ 100 แท่งสุดท้าย จะได้แม่น
    e20 = [None]*19 + ema(closes, 20)
    e50 = [None]*49 + ema(closes, 50)
    rsi_s = rsi_full(closes, 14)

    closes, e20, e50, rsi_s, times = closes[-100:], e20[-100:], e50[-100:], rsi_s[-100:], times[-100:]
    x = list(range(len(closes)))

    try:
        sig = analyze(symbol)
        title_action = sig["action"]
        last_price = sig["price"]
    except Exception as e:
        title_action = f"ERR {e}"
        last_price = closes[-1]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), gridspec_kw={"height_ratios": [3, 1]})
    fig.suptitle(f"{symbol} 15m - {title_action} - Price {last_price:,.2f}", fontsize=12)

    ax1.plot(x, closes, label="Close", linewidth=1.5)
    ax1.plot(x, e20, label="EMA20", linewidth=1)
    ax1.plot(x, e50, label="EMA50", linewidth=1)
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_ylabel("Price USDT")

    # หาจุดซื้อขายที่ใกล้แท่งที่สุดแล้วปักหมุด
    for t in load_trade_times(symbol):
        best_i = min(range(len(times)), key=lambda i: abs(times[i]-t["time_ms"]))
        # โชว์เฉพาะไม้ที่อยู่ใน 100 แท่งล่าสุด
        if abs(times[best_i]-t["time_ms"]) < 15*60*1000*3:
            if t["side"] == "BUY":
                ax1.scatter(best_i, t["price"], marker="^", s=120, label="BUY")
            else:
                ax1.scatter(best_i, t["price"], marker="v", s=120, label="SELL")

    ax2.plot(x, rsi_s, linewidth=1)
    ax2.axhline(70, linestyle="--", linewidth=1)
    ax2.axhline(30, linestyle="--", linewidth=1)
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("RSI")
    ax2.grid(True, alpha=0.3)
    ax2.set_xlabel("Last 100 closed candles (15m)")

    plt.tight_layout()
    out = f"chart_{symbol}.png"
    plt.savefig(out, dpi=120)
    plt.close()
    print(f"  เสร็จแล้ว ได้ไฟล์ {out}")

def main():
    print("📊 กำลังทำกราฟบอท...")
    for s in ["BTCUSDT", "ETHUSDT"]:
        try:
            draw_one(s)
        except Exception as e:
            print(f"❌ {s} วาดไม่ผ่าน: {e}")
    print("✅ เสร็จแล้ว เปิดดูไฟล์รูปได้เลย")

if __name__ == "__main__":
    main()