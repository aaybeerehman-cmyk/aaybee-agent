import os
import io
import re
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from gtts import gTTS
from telegram import Update, ReplyKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from google import genai
from google.genai import types

# ==========================================
# KEYS (Render Environment Variables Se)
# ==========================================
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY)

user_histories = {}
user_modes = {}

MENU_KB = ReplyKeyboardMarkup(
    [
        ["Gold Chart & Analysis", "Live Market Pulse"],
        ["Breaking News", "Voice Reply: ON/OFF"],
        ["Deep Think Mode", "Clear Chat"]
    ],
    resize_keyboard=True
)

user_voice_reply = {}

# ==========================================
# LIVE TOOLS & CHART GENERATOR
# ==========================================
def detect_symbol(text: str):
    t = text.lower()
    if any(k in t for k in ["gold", "xau", "sona"]):
        return "GC=F", "Gold (XAU/USD)"
    if any(k in t for k in ["eurusd", "eur/usd", "euro"]):
        return "EURUSD=X", "EUR/USD"
    if any(k in t for k in ["gbpusd", "gbp/usd", "pound"]):
        return "GBPUSD=X", "GBP/USD"
    if any(k in t for k in ["btc", "bitcoin"]):
        return "BTC-USD", "Bitcoin (BTC/USD)"
    if any(k in t for k in ["eth", "ethereum"]):
        return "ETH-USD", "Ethereum (ETH/USD)"
    if any(k in t for k in ["nasdaq", "us100", "nas100"]):
        return "NQ=F", "Nasdaq 100"
    return None, None

def generate_chart_and_stats(symbol: str = "GC=F", label: str = "Gold"):
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period="5d", interval="1h")
        if df.empty:
            return None, f"Data unavailable for {label}."

        df["EMA20"] = df["Close"].ewm(span=20).mean()
        df["EMA50"] = df["Close"].ewm(span=50).mean()
        tail = df.tail(48)

        price = round(df["Close"].iloc[-1], 4)
        high_24 = round(df["High"].tail(24).max(), 4)
        low_24 = round(df["Low"].tail(24).min(), 4)
        ema_20 = round(df["EMA20"].iloc[-1], 4)
        ema_50 = round(df["EMA50"].iloc[-1], 4)
        bias = "Bullish" if price > ema_20 > ema_50 else ("Bearish" if price < ema_20 < ema_50 else "Ranging")

        # Dark aesthetic chart with orange EMA20 highlight
        plt.style.use("dark_background")
        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")

        ax.plot(tail.index, tail["Close"], color="#38bdf8", linewidth=1.8, label="Price")
        ax.plot(tail.index, tail["EMA20"], color="#ff8c00", linewidth=1.4, label="EMA 20")
        ax.plot(tail.index, tail["EMA50"], color="#a855f7", linewidth=1.4, label="EMA 50")
        ax.fill_between(tail.index, tail["Close"], tail["Close"].min(), color="#38bdf8", alpha=0.06)

        ax.set_title(f"{label} — 1H Chart ({bias})", color="#ff8c00", fontsize=12, fontweight="bold")
        ax.legend(loc="upper left", frameon=False, fontsize=9)
        ax.grid(color="#334155", linestyle="--", linewidth=0.5, alpha=0.5)
        plt.xticks(rotation=25, fontsize=7)
        plt.yticks(fontsize=8)
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png", facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)

        stats = (
            f"{label} | Price: {price} | 24H High: {high_24} | 24H Low: {low_24} | "
            f"EMA20: {ema_20} | EMA50: {ema_50} | 1H Bias: {bias}"
        )
        return buf, stats
    except Exception as e:
        return None, f"Chart error: {str(e)}"

def get_breaking_financial_news() -> str:
    try:
        import feedparser
        headlines = []
        for url in ["https://www.forexlive.com/feed/news", "https://feeds.content.dowjones.io/public/rss/mw_topstories"]:
            for entry in feedparser.parse(url).entries[:4]:
                headlines.append(f"- {entry.title}")
        return "\n".join(headlines) if headlines else "No fresh news found."
    except Exception as e:
        return f"News error: {str(e)}"

# ==========================================
# FORMATTING (Important Text Highlighting)
# ==========================================
def format_highlighted_html(text: str) -> str:
    # Escape HTML special chars first
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Convert **bold** into bold + highlighted style
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b><code>\1</code></b>", safe)
    # Convert *italic*
    safe = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", safe)
    return safe[:4000]

def make_voice_note(text: str):
    try:
        clean = re.sub(r"[*_`#<>]", "", text)
        clean = clean[:450]  # Fast voice note generation
        buf = io.BytesIO()
        tts = gTTS(text=clean, lang="en" if all(ord(c) < 128 for c in clean[:40]) else "ur")
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf
    except Exception:
        return None

# ==========================================
# GEMINI BRAIN (Stable Active Models)
# ==========================================
def ask_aaybee(user_id: int, prompt: str) -> str:
    hist = user_histories.setdefault(user_id, [])
    hist.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
    mode = user_modes.get(user_id, "Executive Co-Pilot")
    sys_prompt = (
        f"Tumhara naam Aaybee (AB) hai. Mode: {mode}. "
        "User jis zuban mein baat kare (Urdu, Hindi, English, Arabic, ya Roman Urdu) bilkul usi zuban mein jawab do. "
        "Important points, price levels, bias, ya key words ko **double asterisks** mein likho taake wo highlight hon. "
        "Default location context Riyadh, Saudi Arabia hai. Crisp aur direct jawab do."
    )
    models = ["gemini-2.5-flash", "gemini-2.0-flash"]
    last_err = ""
    for m in models:
        try:
            res = ai_client.models.generate_content(
                model=m,
                contents=hist[-10:],
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=0.55
                )
            )
            reply = res.text or "Koi jawab generate nahi ho saka."
            hist.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
            return reply
        except Exception as e:
            last_err = str(e)
    return f"API Error: {last_err}"

async def send_smart_reply(update: Update, uid: int, raw_text: str):
    html_text = format_highlighted_html(raw_text)
    try:
        await update.message.reply_text(html_text, parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
    except Exception:
        await update.message.reply_text(raw_text[:4000], reply_markup=MENU_KB)

    if user_voice_reply.get(uid, True):
        voice_buf = await asyncio.to_thread(make_voice_note, raw_text)
        if voice_buf:
            try:
                await update.message.reply_voice(voice=voice_buf)
            except Exception:
                pass

# ==========================================
# TELEGRAM HANDLERS
# ==========================================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user_voice_reply.setdefault(uid, True)
    msg = (
        "<b><code>Aaybee (AB) Online</code></b>\n\n"
        "Aap <b>text</b> likhein, <b>voice note</b> record karke command dein, ya <b>chart/photo</b> bhejein. "
        "Trading ke har sawal par main live chart image ke saath explanation dunga."
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=MENU_KB)

async def process_user_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    uid = update.effective_user.id
    t_low = text.lower()

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    if text == "Clear Chat":
        user_histories[uid] = []
        await update.message.reply_text("Chat history clear ho gayi.", reply_markup=MENU_KB)
        return

    if text == "Deep Think Mode":
        user_modes[uid] = "Deep Think" if user_modes.get(uid) != "Deep Think" else "Executive Co-Pilot"
        await update.message.reply_text(f"Active mode: {user_modes[uid]}", reply_markup=MENU_KB)
        return

    if text == "Voice Reply: ON/OFF":
        curr = user_voice_reply.get(uid, True)
        user_voice_reply[uid] = not curr
        status = "ON" if user_voice_reply[uid] else "OFF"
        await update.message.reply_text(f"Voice Reply ab {status} hai.", reply_markup=MENU_KB)
        return

    if text == "Breaking News":
        news = await asyncio.to_thread(get_breaking_financial_news)
        explanation = await asyncio.to_thread(
            ask_aaybee, uid, f"In latest news ko brief karo aur batao inka Gold aur USD par kya asar hoga:\n{news}"
        )
        await send_smart_reply(update, uid, explanation)
        return

    if text == "Live Market Pulse":
        _, g = await asyncio.to_thread(generate_chart_and_stats, "GC=F", "Gold")
        _, e = await asyncio.to_thread(generate_chart_and_stats, "EURUSD=X", "EUR/USD")
        _, b = await asyncio.to_thread(generate_chart_and_stats, "BTC-USD", "Bitcoin")
        await send_smart_reply(update, uid, f"**Live Market Pulse**\n\n{g}\n\n{e}\n\n{b}")
        return

    # Auto chart detection for trading queries
    sym, label = detect_symbol(text)
    if text == "Gold Chart & Analysis" or (sym and any(w in t_low for w in ["chart", "trade", "analysis", "buy", "sell", "setup", "price", "news", "gold", "btc", "eur"])):
        sym = sym or "GC=F"
        label = label or "Gold (XAU/USD)"
        chart_buf, stats = await asyncio.to_thread(generate_chart_and_stats, sym, label)
        analysis = await asyncio.to_thread(
            ask_aaybee, uid, f"User sawal: {text}\nLive data: {stats}\nKey levels, trend bias, aur trading plan crisp bullet points mein batao."
        )
        if chart_buf:
            await update.message.reply_photo(
                photo=chart_buf,
                caption=f"<b><code>{label} — Live 1H Chart</code></b>",
                parse_mode=ParseMode.HTML
            )
        await send_smart_reply(update, uid, analysis)
        return

    reply = await asyncio.to_thread(ask_aaybee, uid, text)
    await send_smart_reply(update, uid, reply)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await process_user_prompt(update, context, update.message.text.strip())

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    voice_file = await update.message.voice.get_file()
    audio_bytes = await voice_file.download_as_bytearray()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        res = ai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Transcribe this voice note in the exact language spoken (Urdu, Hindi, English, Arabic, or Roman Urdu). Return ONLY the spoken text.",
                types.Part.from_bytes(data=bytes(audio_bytes), mime_type="audio/ogg")
            ]
        )
        spoken = res.text.strip()
        if not spoken:
            await update.message.reply_text("Aawaz clear nahi thi, dobara voice note bhejein.")
            return
        await update.message.reply_text(f"<b><code>Aapne kaha:</code></b> {spoken}", parse_mode=ParseMode.HTML)
        await process_user_prompt(update, context, spoken)
    except Exception as e:
        await update.message.reply_text(f"Voice error: {str(e)}")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    photo_file = await update.message.photo[-1].get_file()
    img_bytes = await photo_file.download_as_bytearray()
    caption = update.message.caption or "Is photo/chart ko detail mein analyze karo aur important levels highlight karo."
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        res = ai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[caption, types.Part.from_bytes(data=bytes(img_bytes), mime_type="image/jpeg")]
        )
        await send_smart_reply(update, uid, res.text or "Done.")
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
