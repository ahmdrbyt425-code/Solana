import os
import time
from threading import Thread
from flask import Flask
import soltrade.wallet as wallet
import soltrade.trading as trading
from soltrade.config import config
from soltrade.log import log_general

# قراءة وضع التشغيل من إعدادات Render (الافتراضي: وضع الاختبار true)
TEST_MODE = os.environ.get("TEST_MODE", "true").lower() == "true"

# ==========================================
# 1. خادم الويب لمنع السكون على منصة Render
# ==========================================
app = Flask(__name__)

@app.route('/')
def home():
    mode_text = "TEST MODE (Simulation)" if TEST_MODE else "LIVE TRADING MODE (Real Funds)"
    return f"Soltrade Bot is Running in {mode_text}!"

# ==========================================
# 2. تهيئة وضع الاختبار (إذا كان مفعلاً)
# ==========================================
if TEST_MODE:
    def mock_find_balance(mint_address):
        return 100.0

    async def mock_perform_swap(sent_amount, sent_token_mint):
        log_general.info(f"[TEST MODE] محاكاة صفقة ناجحة: تحويل {sent_amount} من العملة {sent_token_mint}")
        return True

    wallet.find_balance = mock_find_balance
    trading.find_balance = mock_find_balance
    if hasattr(trading, 'perform_swap'):
        trading.perform_swap = mock_perform_swap

# ==========================================
# 3. منطق تشغيل البوت الأساسي
# ==========================================
def check_json_state() -> bool:
    if config().keypair and config().secondary_mint:
        return True
    return False

def run_bot():
    config()
    mode_label = "TEST MODE (بدون رصيد)" if TEST_MODE else "LIVE MODE (تداول حقيقي)"
    print(f"=== Soltrade Bot Started | {mode_label} ===")
    
    can_run = check_json_state()

    try:
        balance = wallet.find_balance(config().primary_mint)
        log_general.info(f"Soltrade detected {balance} {config().primary_mint_symbol} available.")
    except Exception as e:
        log_general.warning(f"Wallet check notice: {e}")

    if can_run:
        log_general.info("API requirements verified. Starting trading loop...")
        while True:
            try:
                trading.start_trading()
            except Exception as e:
                log_general.error(f"Trading loop error (retrying in 15s): {e}")
                time.sleep(15)
    else:
        log_general.error("Missing WALLET_PRIVATE_KEY or SECONDARY_MINT in Environment Variables!")

if __name__ == "__main__":
    # تشغيل البوت في مسار خلفي مع حماية من التوقف
    bot_thread = Thread(target=run_bot, daemon=True)
    bot_thread.start()

    # تشغيل خادم الويب كعملية رئيسية لربطه مع UptimeRobot
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)
