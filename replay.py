import csv
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from logger import LOG_FILE, ensure_file
from notifier import send_telegram

TH_TZ = timezone(timedelta(hours=7))

def load_trades():
    ensure_file()
    with open(LOG_FILE, encoding="utf-8") as f:
        return list(csv.DictReader(f))

def make_report():
    trades = load_trades()
    now_str = datetime.now(TH_TZ).strftime("%d/%m/%Y %H:%M:%S")
    sells = []
    for r in trades:
        if r.get("side") == "SELL":
            try:
                pnl = float(r.get("pnl_pct") or 0)
            except:
                pnl = 0
            sells.append(r | {"pnl": pnl})

    if not sells:
        return (
            f"🌙 รายงาน Replay (Testnet)\n"
            f"🕒 เวลา: {now_str} น.\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📭 ยังไม่มีเทรดให้ทบทวน\n"
            f"ตอนนี้สมุดบันทึกยังว่างอยู่ ถือว่าปกติมาก\n"
            f"เพราะบอทเพิ่งเริ่มเดินวันนี้\n"
            f"━━━━━━━━━━━━━━━\n"
            f"👉 แผนต่อไป: เปิดบอทรอบ 15 นาทีตอนเฝ้าจอไปก่อน\n"
            f"พอมีเทรดครบ 5-10 ไม้ ค่อยกลับมาสั่ง replay ใหม่\n"
            f"✅ ทั้งหมดคือเงินทดลอง ไม่ใช่เงินจริง"
        )

    total = len(sells)
    wins = sum(1 for r in sells if r["pnl"] > 0)
    losses = total - wins
    total_pnl = sum(r["pnl"] for r in sells)
    winrate = wins / total * 100 if total else 0
    avg_win = sum(r["pnl"] for r in sells if r["pnl"] > 0) / wins if wins else 0
    avg_loss = sum(r["pnl"] for r in sells if r["pnl"] <= 0) / losses if losses else 0
    reasons = Counter(r.get("reason", "-") for r in sells)
    top_reason, top_count = reasons.most_common(1)[0]
    stop_count = sum(1 for r in sells if "ตัดขาดทุน" in r.get("reason", ""))

    if total < 5:
        suggest = "ข้อมูลยังน้อยไป (น้อยกว่า 5 ไม้) อย่าเพิ่งแก้สูตร เก็บข้อมูลต่อก่อน นี่คือกฎสำคัญกันแก้สูตรมั่ว"
    elif stop_count / total >= 0.6:
        suggest = "เงินรั่วส่วนใหญ่มาจากจุดตัดขาดทุน 2% แปลว่าจุดเข้าไม่แม่น หรือตลาดแกว่งแรง ลองเก็บต่ออีกนิดแล้วค่อยคิดว่าจะลดขนาดไม้ลงหรือกรองด้วย RSI เพิ่ม"
    elif winrate < 40:
        suggest = "ชนะน้อยกว่า 40% แปลว่าสัญญาณตัดกันอย่างเดียวไม่พอ รอบต่อไปให้เพิ่มเงื่อนไข เช่น ซื้อเฉพาะตอน RSI ต่ำกว่า 60"
    elif avg_loss < -2.5:
        suggest = "ไม้ที่ขาดทุนลึกกว่าจุดที่ตั้งไว้ แปลว่าขายไม่ทันตอนตลาดไหล รอบต่อไปต้องรันให้ถี่ขึ้นตอนเฝ้าจอ"
    else:
        suggest = "ทรงยังพอใช้ได้ ให้คงสูตรเดิมไปก่อน แล้วเก็บให้ครบ 10 ไม้ค่อยสรุปใหม่"

    reason_text = "\n".join([f"• {k}: {v} ไม้" for k, v in reasons.most_common(3)])
    return (
        f"🌙 รายงาน Replay (Testnet)\n"
        f"🕒 เวลา: {now_str} น.\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📝 ขายทั้งหมด: {total} ไม้ ชนะ {wins} แพ้ {losses}\n"
        f"🎯 ชนะ: {winrate:.1f}% | รวม: {total_pnl:+.2f}%\n"
        f"🟢 กำไรเฉลี่ยไม้ที่ชนะ: {avg_win:+.2f}%\n"
        f"🔴 ขาดทุนเฉลี่ยไม้ที่แพ้: {avg_loss:+.2f}%\n"
        f"━━━━━━━━━━━━━━━\n"
        f"🔍 เหตุผลที่ขายบ่อย:\n{reason_text}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"💡 สรุปให้แก้แค่ 1 อย่าง:\n{suggest}\n"
        f"━━━━━━━━━━━━━━━\n"
        f"✅ ทั้งหมดคือเงินทดลอง ไม่ใช่เงินจริง"
    )

def main():
    print("🌙 Replay กำลังตรวจสมุดบันทึก...")
    report = make_report()
    print(report)
    if "send" in sys.argv:
        send_telegram(report)
        print("\n✅ ส่งรายงานเข้า Telegram แล้ว")
    else:
        print("\n👉 ถ้าอยากส่งเขามือถือ ให้รันว่า python replay.py send")

if __name__ == "__main__":
    main()