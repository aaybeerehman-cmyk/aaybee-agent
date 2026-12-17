import os
import io
import time
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from google import genai
from google.genai import types

# ==========================================
# KEYS (Render Environment Variables Se)
# ==========================================
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY)

# User-wise chat history & mode
user_histories = {}
user_modes = {}

# Clean Native Telegram Bottom Menu
MENU_KB = ReplyKeyboardMarkup(
    [
        ["Live Market Pulse", "Breaking News"],
        ["Deep Think Mode", "Clear Chat"]
    ],
    resize_keyboard=True
)

# ==========================================
# LIVE TOOLS
# ==========================================
def search_the_world(query: str) -> str:
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=5)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else "No results found."
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period="5d", interval="1h")
        if df.empty:
            return f"No data for {symbol}."
        price = round(df['Close'].iloc[-1], 4)
        high_24 = round(df['High'].tail(24).max(), 4)
        low_24 = round(df['Low'].tail(24).min(), 4)
        ema_20 = round(df['Close'].ewm(span=20).mean().iloc[-1], 4)
        ema_50 = round(df['Close'].ewm(span=50).mean().iloc[-1], 4)
        bias = "Bullish" if price > ema_20 > ema_50 else ("Bearish" if price < ema_20 < ema_50 else "Ranging")
        return f"{symbol} | Price: {price} | 24H High: {high_24} | 24H Low: {low_24} | EMA20: {ema_20} | EMA50: {ema_50} | Bias: {bias}"
    except Exception as e:
        return f"Market error: {str(e)}"

def get_breaking_financial_news() -> str:
    try:
        import feedparser
        headlines = []
        for url in ["https://www.forexlive.com/feed/news", "https://feeds.content.dowjones.io/public/rss/mw_topstories"]:
            for entry in feedparser.parse(url).entries[:4]:
                headlines.append(f"- {entry.title}")
        return "\n".join(headlines) if headlines else "No fresh news."
    except Exception as e:
        return f"News error: {str(e)}"

# ==========================================
# GEMINI BRAIN (Fast & Stable Models)
# ==========================================
def ask_aaybee(user_id: int, prompt: str) -> str:
    hist = user_histories.setdefault(user_id, [])
    hist.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
    mode = user_modes.get(user_id, "Executive Co-Pilot")
    sys_prompt = (
        f"Tumhara naam Aaybee (AB) hai. Mode: {mode}. "
        "User jis zuban mein baat kare (Urdu, Hindi, English, Arabic, ya Roman Urdu) bilkul usi zuban mein jawab do. "
        "Default location context Riyadh, Saudi Arabia hai. "
        "Strict rule: Kabhi emoji use mat karo. Crisp aur direct jawab do."
    )
    models = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
    if mode == "Deep Think":
        models = ["gemini-2.5-pro", "gemini-2.5-flash"]

    last_err = ""
    for m in models:
        try:
            res = ai_client.models.generate_content(
                model=m,
                contents=hist[-10:],
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=0.6
                )
            )
            reply = res.text or "Koi jawab generate nahi ho saka."
            hist.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
            return reply
        except Exception as e:
            last_err = str(e)
    return f"API Error: {last_err}"

# ==========================================
# TELEGRAM HANDLERS
# ==========================================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Aaybee (AB) online. Text likhein, voice note bhejein, ya photo bhejein.",
        reply_markup=MENU_KB
    )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()

    if text == "Clear Chat":
        user_histories[uid] = []
        await update.message.reply_text("Chat history clear ho gayi.", reply_markup=MENU_KB)
        return
    if text == "Deep Think Mode":
        user_modes[uid] = "Deep Think" if user_modes.get(uid) != "Deep Think" else "Executive Co-Pilot"
        await update.message.reply_text(f"Active mode: {user_modes[uid]}", reply_markup=MENU_KB)
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    if text == "Live Market Pulse":
        g = await asyncio.to_thread(get_market_setup, "GC=F")
        e = await asyncio.to_thread(get_market_setup, "EURUSD=X")
        b = await asyncio.to_thread(get_market_setup, "BTC-USD")
        await update.message.reply_text(f"{g}\n\n{e}\n\n{b}", reply_markup=MENU_KB)
        return

    if text == "Breaking News":
        news = await asyncio.to_thread(get_breaking_financial_news)
        await update.message.reply_text(news[:4000], reply_markup=MENU_KB)
        return

    reply = await asyncio.to_thread(ask_aaybee, uid, text)
    await update.message.reply_text(reply[:4000], reply_markup=MENU_KB)

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    voice_file = await update.message.voice.get_file()
    audio_bytes = await voice_file.download_as_bytearray()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        res = ai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Transcribe this voice note in the exact language spoken. Return only the spoken text.",
                types.Part.from_bytes(data=bytes(audio_bytes), mime_type="audio/ogg")
            ]
        )
        spoken = res.text.strip()
        if not spoken:
            await update.message.reply_text("Aawaz samajh nahi aayi. Dobara bolein.")
            return
        reply = await asyncio.to_thread(ask_aaybee, uid, spoken)
        await update.message.reply_text(f"Aap: {spoken}\n\nAB: {reply}"[:4000], reply_markup=MENU_KB)
    except Exception as e:
        await update.message.reply_text(f"Voice error: {str(e)}")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo_file = await update.message.photo[-1].get_file()
    img_bytes = await photo_file.download_as_bytearray()
    caption = update.message.caption or "Is photo ko detail mein analyze karo (bina emoji ke)."
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        res = ai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[caption, types.Part.from_bytes(data=bytes(img_bytes), mime_type="image/jpeg")]
        )
        await update.message.reply_text((res.text or "Done.")[:4000], reply_markup=MENU_KB)
    except Exception as e:
        await update.message.reply_text(f"Photo error: {str(e)}")

# ==========================================
# FREE RENDER HEALTH SERVER (GET + HEAD)
# ==========================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"AB Bot is alive!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        return

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN missing!")
    threading.Thread(target=run_health_server, daemon=True).start()
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
