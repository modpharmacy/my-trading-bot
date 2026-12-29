import os
import requests

TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

def send_telegram(message):
    """ส่งข้อความเข้า Telegram"""
    if not TG_TOKEN or not TG_CHAT_ID:
        raise RuntimeError("ยังไม่เจอ Telegram Token หรือ Chat ID ในเครื่อง")
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": TG_CHAT_ID, "text": message}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"ส่ง Telegram ไม่ผ่าน: {r.text}")
    return True

def main():
    print("🔔 Notifier กำลังทดสอบส่งข้อความ...")
    send_telegram("🔔 ทดสอบ Notifier สำเร็จแล้ว! จากนี้ถ้ามีการซื้อ-ขายจริง บอทจะแจ้งอัตโนมัติ")
    print("✅ ส่งแล้ว ลองหยิบมือถือมาดูได้เลย")

if __name__ == "__main__":
    main()