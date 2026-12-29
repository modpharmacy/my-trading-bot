import os
import time
import hmac
import hashlib
import requests
from datetime import datetime, timezone, timedelta

# ตั้งเวลาเป็นเวลาประเทศไทย (UTC+7)
TH_TZ = timezone(timedelta(hours=7))

# ดึง Secrets จากระบบ
API_KEY = os.environ.get("BINANCE_API_KEY", "")
API_SECRET = os.environ.get("BINANCE_SECRET", "")
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

BASE_URL = "https://testnet.binance.vision"

def get_price(symbol):
    """ดึงราคาล่าสุดของเหรียญจาก Testnet"""
    url = f"{BASE_URL}/api/v3/ticker/price?symbol={symbol}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return float(r.json()["price"])

def get_testnet_balances():
    """ดึงยอดเงินคงเหลือในกระเป๋า Testnet"""
    timestamp = int(time.time() * 1000)
    query = f"timestamp={timestamp}"
    signature = hmac.new(
        API_SECRET.encode("utf-8"),
        query.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    url = f"{BASE_URL}/api/v3/account?{query}&signature={signature}"
    headers = {"X-MBX-APIKEY": API_KEY}
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()

    balances = r.json().get("balances", [])
    result = {}
    for asset in ["USDT", "BTC", "ETH"]:
        val = next((b["free"] for b in balances if b["asset"] == asset), "0")
        result[asset] = float(val)
    return result

def send_telegram(message):
    """ส่งข้อความแจ้งเตือนเข้า Telegram"""
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": message}
    r = requests.post(url, json=payload, timeout=10)
    r.raise_for_status()

def main():
    print("🤖 กำลังเริ่มทำงาน Bot v0.1...")
    try:
        now_th = datetime.now(TH_TZ).strftime("%d/%m/%Y %H:%M:%S")
        btc_price = get_price("BTCUSDT")
        eth_price = get_price("ETHUSDT")
        balances = get_testnet_balances()

        report = (
            f"🤖 รายงานจาก Bot v0.1 (Testnet)\n"
            f"🕒 เวลา: {now_th} น.\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📈 ราคาล่าสุด:\n"
            f"• BTC/USDT: ${btc_price:,.2f}\n"
            f"• ETH/USDT: ${eth_price:,.2f}\n"
            f"━━━━━━━━━━━━━━━\n"
            f"💰 กระเป๋า Testnet (พร้อมใช้):\n"
            f"• USDT: {balances['USDT']:,.2f}\n"
            f"• BTC:  {balances['BTC']:.6f}\n"
            f"• ETH:  {balances['ETH']:.6f}\n"
            f"━━━━━━━━━━━━━━━\n"
            f"✅ สถานะ: ระบบพร้อมลุยต่อ 5 Agents!"
        )

        print(report)
        send_telegram(report)
        print("\n✅ ส่งรายงานเข้า Telegram สำเร็จแล้ว! เช็คที่มือถือได้เลย")
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")

if __name__ == "__main__":
    main()