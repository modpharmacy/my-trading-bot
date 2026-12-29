from scout import get_candles, SYMBOLS


def ema(values, period):
    """เส้นค่าเฉลี่ยที่ให้น้ำหนักราคาล่าสุดมากกว่า"""
    result = [sum(values[:period]) / period]
    k = 2 / (period + 1)
    for v in values[period:]:
        result.append(v * k + result[-1] * (1 - k))
    return result


def rsi(values, period=14):
    """วัดแรงซื้อแรงขาย 0-100"""
    changes = [b - a for a, b in zip(values, values[1:])]
    gains = [max(c, 0) for c in changes]
    losses = [max(-c, 0) for c in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for g, l in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + g) / period
        avg_loss = (avg_loss * (period - 1) + l) / period
    if avg_loss == 0:
        return 50.0 if avg_gain == 0 else 100.0
    return 100 - 100 / (1 + avg_gain / avg_loss)


def analyze(symbol):
    candles = get_candles(symbol)
    closes = [c["close"] for c in candles]
    if len(closes) < 60:
        raise ValueError("ข้อมูลแท่งเทียนไม่พอ")

    e20, e50, r = ema(closes, 20), ema(closes, 50), rsi(closes)
    cross_up = e20[-2] <= e50[-2] and e20[-1] > e50[-1]
    cross_down = e20[-2] >= e50[-2] and e20[-1] < e50[-1]

    if cross_up and r < 70:
        action, reason = "BUY", "EMA20 ตัดขึ้น EMA50 และ RSI ต่ำกว่า 70"
    elif cross_down:
        action, reason = "SELL", "EMA20 ตัดลง EMA50"
    elif cross_up:
        action, reason = "HOLD", "ตัดขึ้น แต่ RSI สูงเกินไป"
    else:
        action, reason = "HOLD", "ยังไม่มีการตัดกันในแท่งล่าสุด"

    return {
        "symbol": symbol, "candle_time": candles[-1]["open_time"],
        "price": closes[-1], "ema20": e20[-1], "ema50": e50[-1],
        "rsi": r, "action": action, "reason": reason,
    }


def main():
    print("🧠 Signal กำลังวิเคราะห์...")
    for symbol in SYMBOLS:
        try:
            s = analyze(symbol)
            print(f"\n{symbol}: {s['action']} ({s['reason']})")
            print(f"  ราคา {s['price']:,.2f} | RSI {s['rsi']:.1f}")
            print(f"  EMA20 {s['ema20']:,.2f} | EMA50 {s['ema50']:,.2f}")
        except Exception as e:
            print(f"❌ {symbol} ผิดพลาด: {e}")


if __name__ == "__main__":
    main()