import os
import logging
import ccxt
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, ContextTypes

# Load credentials
load_dotenv()
API_KEY = os.getenv("BINANCE_API_KEY")
SECRET_KEY = os.getenv("BINANCE_SECRET_KEY")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = "7631444280"

# Trading Settings
TRADE_AMOUNT_USDT = 12.0 
STOP_LOSS_PCT = 0.02 

# Initialize Exchange
exchange = ccxt.binance({
    'apiKey': API_KEY,
    'secret': SECRET_KEY,
    'enableRateLimit': True,
})

logging.basicConfig(level=logging.INFO)
last_buy_price = 0

async def post_init(application):
    """Notifies you the moment the bot goes live."""
    await application.bot.send_message(
        chat_id=CHAT_ID,
        text="🚀 **Bot is live and monitoring the market!**"
    )

async def auto_trade_logic(context: ContextTypes.DEFAULT_TYPE):
    global last_buy_price
    try:
        # Fetch Data
        ohlcv = exchange.fetch_ohlcv('BTC/USDT', timeframe='30m', limit=20)
        current_price = ohlcv[-1][4]
        avg_price = sum([candle[4] for candle in ohlcv]) / len(ohlcv)

        # 1. STOP-LOSS
        if last_buy_price > 0 and current_price <= (last_buy_price * (1 - STOP_LOSS_PCT)):
            amount = TRADE_AMOUNT_USDT / current_price
            exchange.create_market_sell_order('BTC/USDT', amount)
            await context.bot.send_message(chat_id=CHAT_ID, text="🔴 STOP-LOSS triggered.")
            last_buy_price = 0
            return

        # 2. BUY STRATEGY
        if current_price > avg_price and last_buy_price == 0:
            balance = exchange.fetch_balance()['total']['USDT']
            if balance >= TRADE_AMOUNT_USDT:
                amount = TRADE_AMOUNT_USDT / current_price
                exchange.create_market_buy_order('BTC/USDT', amount)
                last_buy_price = current_price
                await context.bot.send_message(chat_id=CHAT_ID, text="✅ BUY EXECUTED.")
            else:
                logging.info("Sufficient funds not found.")
    except Exception as e:
        logging.error(f"Logic Error: {e}")
        await context.bot.send_message(chat_id=CHAT_ID, text=f"❌ BOT ERROR: {str(e)}")

if __name__ == '__main__':
    # Initialize Application
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    # Initialize JobQueue and attach to the app
    job_queue = app.job_queue
    
    # Run loop every 30 minutes (1800 seconds)
    job_queue.run_repeating(auto_trade_logic, interval=1800, first=10)

    print("Bot is live. Monitoring started.")
    app.run_polling()