from datetime import datetime
import os
from threading import Lock, Thread
import time
from flask import Flask
import requests

# ==========================================
# 0. إعداد سيرفر Flask
# ==========================================
app = Flask(__name__)


@app.route('/')
def home():
    return '🤖 Solana Meme Hunter Bot is active 24/7!', 200


# ==========================================
# 1. إعدادات التلجرام
# ==========================================
TELEGRAM_TOKEN = os.environ.get(
    'TELEGRAM_TOKEN', '8729005485:AAFYXSxaPTBiRL1rOy9JyAbrmy-4JKIJduM'
)
CHAT_ID = '5088377890'

processed_mints = set()
lock = Lock()


def send_telegram_msg(message):
    url = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage'
    payload = {
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown',
        'disable_web_page_preview': True,
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f'❌ خطأ إرسال التلجرام: {e}')


# ==========================================
# 2. فحص أمان العقد عبر RugCheck API
# ==========================================
def check_token_safety(mint_address):
    url = f'https://api.rugcheck.xyz/v1/tokens/{mint_address}/report/summary'
    try:
        res = requests.get(url, timeout=8)
        if res.status_code == 200:
            data = res.json()
            score = data.get('score', 1000)
            risks = data.get('risks', [])

            is_safe = score < 500
            risk_summary = (
                ', '.join([r.get('name', '') for r in risks[:3]])
                if risks
                else 'لا توجد مخاطر حرجة'
            )

            return is_safe, score, risk_summary
        return False, 9999, 'تعذر جلب تقرير الأمان'
    except Exception:
        return False, 9999, 'خطأ في الاتصال بالسيرفر'


# ==========================================
# 3. دالة الفحص المستمر (تعديل للعمل في الخلفية)
# ==========================================
def scan_solana_meme_coins():
    url = 'https://api.dexscreener.com/latest/dex/search?q=solana'
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return

        pairs = response.json().get('pairs', [])

        for pair in pairs:
            if pair.get('chainId') != 'solana':
                continue

            base_token = pair.get('baseToken', {})
            mint_address = base_token.get('address')
            symbol = base_token.get('symbol', 'UNKNOWN')

            with lock:
                if mint_address in processed_mints:
                    continue

            liquidity = pair.get('liquidity', {}).get('usd', 0)
            volume_5m = pair.get('volume', {}).get('m5', 0)
            fdv = pair.get('fdv', 0)
            price = pair.get('priceUsd', '0')

            if 5000 <= liquidity <= 150000 and volume_5m >= 2500:

                is_safe, score, risk_msg = check_token_safety(mint_address)

                if is_safe:
                    pair_url = pair.get('url')

                    msg = (
                        f'🚀 **فرصة ميم كوين قوية على Solana!**\n\n'
                        f'🪙 **العملة:** `{symbol}`\n'
                        f'💵 **السعر:** `${price}`\n'
                        f'💧 **السيولة (Liquidity):** `${liquidity:,.0f}`\n'
                        f'📊 **فوليوم 5m:** `${volume_5m:,.0f}`\n'
                        f'🧢 **القيمة السوقية (FDV):** `${fdv:,.0f}`\n\n'
                        f'🛡 **تقييم الأمان (RugCheck):** `{score}/1000` (آمنة)\n'
                        f'⚠️ **الملاحظات:** `{risk_msg}`\n\n'
                        f'📝 **العقد (Mint):**\n`{mint_address}`\n\n'
                        f'🔗 [DexScreener]({pair_url}) | '
                        f'⚡ [شراء عبر Jupiter](https://jup.ag/swap/SOL-{mint_address})\n'
                        f"⏱ **الوقت:** {datetime.now().strftime('%H:%M:%S')}"
                    )

                    send_telegram_msg(msg)

                    with lock:
                        processed_mints.add(mint_address)

                    print(f'✅ تم إرسال التنبيه: {symbol}')
                    time.sleep(2)

    except Exception as e:
        print(f'⚠️ خطأ أثناء المسح: {e}')


def start_bot_loop():
    send_telegram_msg(
        '🤖 **تم تشغيل بوت Solana Meme Hunter (Web Service)!**\nجاري رصد'
        ' العملات وفحص أمانها...'
    )
    print('🚀 البوت يعمل الآن ويراقب شبكة سولانا...')
    while True:
        scan_solana_meme_coins()
        time.sleep(20)


# ==========================================
# 4. نقطة التشغيل الرئيسية
# ==========================================
if __name__ == '__main__':
    # تشغيل الفحص في ثريد فرعي بالخلفية
    bot_thread = Thread(target=start_bot_loop, daemon=True)
    bot_thread.start()

    # تشغيل سيرفر Flask في الـ Main Thread لتلقي طلبات Render
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
