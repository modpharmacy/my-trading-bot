import os
import time
import hmac
import hashlib
import requests

API_KEY = os.environ.get("BINANCE_API_KEY", "")
API_SECRET = os.environ.get("BINANCE_SECRET", "")
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

print("=== เริ่มทดสอบการเชื่อมต่อ ===\n")

# 1. ทดสอบ Binance.com (Global)
print("1) กำลังทดสอบ Binance.com...")
try:
    r_com = requests.get("https://api.binance.com/api/v3/time", timeout=10)
    if r_com.status_code == 200:
        print("   [ผ่าน] เชื่อมต่อ Binance.com ได้ปกติ! ไม่โดนบล็อก")
    else:
        print(f"   [ติดปัญหา] ได้รหัส {r_com.status_code}: {r_com.text}")
except Exception as e:
    print(f"   [ผิดพลาด] {e}")

# 2. ทดสอบ Binance Testnet (เช็ค Key & Secret)
print("\n2) กำลังทดสอบ Binance Testnet (เช็ค Key & Secret)...")
try:
    timestamp = int(time.time() * 1000)
    query_string = f"timestamp={timestamp}"
    signature = hmac.new(
        API_SECRET.encode("utf-8"),
        query_string.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    url = f"https://testnet.binance.vision/api/v3/account?{query_string}&signature={signature}"
    headers = {"X-MBX-APIKEY": API_KEY}
    r_test = requests.get(url, headers=headers, timeout=10)

    if r_test.status_code == 200:
        balances = r_test.json().get("balances", [])
        usdt = next((b["free"] for b in balances if b["asset"] == "USDT"), "0")
        print(f"   [ผ่าน] ล็อกอิน Testnet สำเร็จ! ยอดเงินทดลอง USDT คงเหลือ: {usdt}")
    else:
        print(f"   [ติดปัญหา] ได้รหัส {r_test.status_code}: {r_test.text}")
except Exception as e:
    print(f"   [ผิดพลาด] {e}")

# 3. ทดสอบส่งข้อความเข้า Telegram
print("\n3) กำลังทดสอบส่งข้อความไป Telegram...")
try:
    tg_url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    payload = {
        "chat_id": TG_CHAT_ID,
        "text": "สวัสดีเพื่อน! Bot เชื่อมต่อจาก GitHub Codespaces สำเร็จแล้ว 🚀"
    }
    r_tg = requests.post(tg_url, json=payload, timeout=10)

    if r_tg.status_code == 200:
        print("   [ผ่าน] ส่งข้อความเข้า Telegram แล้ว ลองเช็คที่มือถือได้เลย!")
    else:
        print(f"   [ติดปัญหา] ได้รหัส {r_tg.status_code}: {r_tg.text}")
except Exception as e:
    print(f"   [ผิดพลาด] {e}")

print("\n=== จบการทดสอบ ===")