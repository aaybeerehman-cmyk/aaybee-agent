import os
import io
import re
import urllib.parse
import urllib.request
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

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY)

user_histories = {}
user_modes = {}
user_voice_reply = {}

ACTIVE_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]

MENU_KB = ReplyKeyboardMarkup(
    [
        ["Gold Chart & Analysis", "Live Market Pulse"],
        ["Breaking News", "Voice Reply: ON/OFF"],
        ["Deep Think Mode", "Clear Chat"]
    ],
    resize_keyboard=True
)

def web_search(query: str) -> str:
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=4)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else ""
    except Exception:
        return ""

def generate_ai_image(prompt: str):
    """Generates a free AI image without using Gemini quota."""
    try:
        # Clean prompt slightly and optimize via Gemini if available, else use directly
        refined = prompt
        eng_prompt, _ = generate_with_fallback(
            f"Convert this image request into a concise, high-quality English image generation prompt (ONLY the prompt, no extra words): {prompt}"
        )
        if eng_prompt and len(eng_prompt.strip()) > 3:
            refined = eng_prompt.strip().strip('"').strip("'")

        encoded = urllib.parse.quote(refined)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=35) as resp:
            return io.BytesIO(resp.read()), refined
    except Exception as e:
        return None, str(e)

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

def get_quick_stats(symbol: str, label: str) -> str:
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period="5d", interval="1h")
        if df.empty:
            return f"{label}: Data unavailable"
        price = round(df["Close"].iloc[-1], 2)
        high_24 = round(df["High"].tail(24).max(), 2)
        low_24 = round(df["Low"].tail(24).min(), 2)
        ema_20 = round(df["Close"].ewm(span=20).mean().iloc[-1], 2)
        ema_50 = round(df["Close"].ewm(span=50).mean().iloc[-1], 2)
        bias = "Bullish" if price > ema_20 > ema_50 else ("Bearish" if price < ema_20 < ema_50 else "Ranging")
        return f"**{label}**: {price} | 24H: {low_24} - {high_24} | Bias: **{bias}**"
    except Exception as e:
        return f"{label}: Error ({e})"

def generate_chart_and_stats(symbol: str = "GC=F", label: str = "Gold"):
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period="5d", interval="1h")
        if df.empty:
            return None, f"Data unavailable for {label}."

        df["EMA20"] = df["Close"].ewm(span=20).mean()
        df["EMA50"] = df["Close"].ewm(span=50).mean()
        tail = df.tail(48)

        price = round(df["Close"].iloc[-1], 2)
        high_24 = round(df["High"].tail(24).max(), 2)
        low_24 = round(df["Low"].tail(24).min(), 2)
        ema_20 = round(df["EMA20"].iloc[-1], 2)
        ema_50 = round(df["EMA50"].iloc[-1], 2)
        bias = "Bullish" if price > ema_20 > ema_50 else ("Bearish" if price < ema_20 < ema_50 else "Ranging")

        plt.style.use("dark_background")
        fig, ax = plt.subplots(figsize=(7.5, 4), dpi=110)
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")

        ax.plot(tail.index, tail["Close"], color="#38bdf8", linewidth=1.8, label="Price")
        ax.plot(tail.index, tail["EMA20"], color="#ff8c00", linewidth=1.4, label="EMA 20")
        ax.plot(tail.index, tail["EMA50"], color="#a855f7", linewidth=1.4, label="EMA 50")
        ax.set_title(f"{label} — 1H ({bias})", color="#ff8c00", fontsize=11, fontweight="bold")
        ax.legend(loc="upper left", frameon=False, fontsize=8)
        ax.grid(color="#334155", linestyle="--", linewidth=0.5, alpha=0.5)
        plt.xticks(rotation=20, fontsize=7)
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png", facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)

        stats = f"**{label}** | Price: **{price}** | 24H: {low_24} - {high_24} | EMA20: {ema_20} | EMA50: {ema_50} | Bias: **{bias}**"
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

def format_highlighted_html(text: str) -> str:
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b><code>\1</code></b>", safe)
    safe = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", safe)
    return safe[:4000]

def make_voice_note(text: str):
    try:
        clean = re.sub(r"[*_`#<>]", "", text)[:350]
        buf = io.BytesIO()
        tts = gTTS(text=clean, lang="en" if all(ord(c) < 128 for c in clean[:40]) else "ur")
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf
    except Exception:
        return None

def generate_with_fallback(contents, config=None):
    last_err = ""
    for m in ACTIVE_MODELS:
        try:
            if config:
                res = ai_client.models.generate_content(model=m, contents=contents, config=config)
            else:
                res = ai_client.models.generate_content(model=m, contents=contents)
            if res and res.text:
                return res.text, None
        except Exception as e:
            last_err = str(e)
            continue
    return None, last_err

def ask_aaybee(user_id: int, prompt: str, extra_context: str = "") -> str:
    hist = user_histories.setdefault(user_id, [])
    full_prompt = f"{prompt}\n\n[Live Context]:\n{extra_context}" if extra_context else prompt
    hist.append(types.Content(role="user", parts=[types.Part.from_text(text=full_prompt)]))
    mode = user_modes.get(user_id, "Fast Co-Pilot")
    sys_prompt = (
        f"Tumhara naam Aaybee (AB) hai. Mode: {mode}. "
        "User jis zuban mein baat kare (Roman Urdu, Urdu, English, Hindi, Arabic) usi zuban mein short, sharp aur direct jawab do. "
        "Key points aur numbers ko **double asterisks** mein likho. Default context Riyadh, Saudi Arabia."
    )
    cfg = types.GenerateContentConfig(system_instruction=sys_prompt, temperature=0.5)
    reply, err = generate_with_fallback(hist[-8:], config=cfg)
    if reply:
        hist.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
        return reply
    if "429" in err or "RESOURCE_EXHAUSTED" in err:
        fallback_msg = "**Free Tier Daily Limit Reached**\n\nAI models ki aaj ki free limit poori ho gayi hai. Thori der baad try karein ya nayi API key lagayein."
        if extra_context:
            fallback_msg += f"\n\n**Live Data:**\n{extra_context}"
        return fallback_msg
    return f"Error: {err[:300]}"

async def send_smart_reply(update: Update, uid: int, raw_text: str):
    html_text = format_highlighted_html(raw_text)
    try:
        await update.message.reply_text(html_text, parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
    except Exception:
        await update.message.reply_text(raw_text[:4000], reply_markup=MENU_KB)

    if user_voice_reply.get(uid, False):
        voice_buf = await asyncio.to_thread(make_voice_note, raw_text)
        if voice_buf:
            try:
                await update.message.reply_voice(voice=voice_buf)
            except Exception:
                pass

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user_voice_reply[uid] = False
    await update.message.reply_text(
        "<b><code>Aaybee (AB) Online — Images + Charts + Voice</code></b>\n"
        "Image banane ke liye likhein: <i>\"ek billi ki image banao\"</i>\n"
        "Voice Reply ab default <b>OFF</b> hai (fast response ke liye).",
        parse_mode=ParseMode.HTML,
        reply_markup=MENU_KB
    )

async def process_user_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    uid = update.effective_user.id
    t_low = text.lower()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    if text == "Clear Chat":
        user_histories[uid] = []
        await update.message.reply_text("Chat history clear ho gayi.", reply_markup=MENU_KB)
        return

    if text == "Deep Think Mode":
        user_modes[uid] = "Deep Think" if user_modes.get(uid) != "Deep Think" else "Fast Co-Pilot"
        await update.message.reply_text(f"Active mode: {user_modes[uid]}", reply_markup=MENU_KB)
        return

    if text == "Voice Reply: ON/OFF":
        user_voice_reply[uid] = not user_voice_reply.get(uid, False)
        status = "ON" if user_voice_reply[uid] else "OFF"
        await update.message.reply_text(f"Voice Reply ab {status} hai.", reply_markup=MENU_KB)
        return

    if text == "Live Market Pulse":
        g, e, b = await asyncio.gather(
            asyncio.to_thread(get_quick_stats, "GC=F", "Gold"),
            asyncio.to_thread(get_quick_stats, "EURUSD=X", "EUR/USD"),
            asyncio.to_thread(get_quick_stats, "BTC-USD", "Bitcoin"),
        )
        await send_smart_reply(update, uid, f"**Live Market Pulse**\n\n{g}\n{e}\n{b}")
        return

    if text == "Breaking News":
        news = await asyncio.to_thread(get_breaking_financial_news)
        explanation = await asyncio.to_thread(
            ask_aaybee, uid, "In news ka short summary aur Gold/USD par asar batao:", news
        )
        await send_smart_reply(update, uid, explanation)
        return

    # 1. Image Generation Trigger
    img_keywords = ["image banao", "image bnao", "tasveer banao", "tasveer bnao", "photo banao", "photo bnao", "pic banao", "generate image", "create image", "draw ", "make an image", "picture banao"]
    if any(k in t_low for k in img_keywords):
        await update.message.reply_text("<b><code>Image ban rahi hai, 5-10 seconds...</code></b>", parse_mode=ParseMode.HTML)
        img_buf, used_prompt = await asyncio.to_thread(generate_ai_image, text)
        if img_buf:
            await update.message.reply_photo(
                photo=img_buf,
                caption=f"<b><code>Generated:</code></b> {used_prompt[:200]}",
                parse_mode=ParseMode.HTML,
                reply_markup=MENU_KB
            )
        else:
            await update.message.reply_text(f"Image generate nahi ho saki: {used_prompt[:200]}", reply_markup=MENU_KB)
        return

    # 2. Trading Chart Trigger
    sym, label = detect_symbol(text)
    if text == "Gold Chart & Analysis" or (sym and any(w in t_low for w in ["chart", "trade", "analysis", "buy", "sell", "setup", "price", "news", "gold", "btc", "eur"])):
        sym = sym or "GC=F"
        label = label or "Gold (XAU/USD)"
        chart_buf, stats = await asyncio.to_thread(generate_chart_and_stats, sym, label)
        if chart_buf:
            await update.message.reply_photo(
                photo=chart_buf,
                caption=f"<b><code>{label} — 1H Chart</code></b>",
                parse_mode=ParseMode.HTML
            )
        analysis = await asyncio.to_thread(ask_aaybee, uid, f"{text}\nKey levels aur short trading plan batao.", stats)
        await send_smart_reply(update, uid, analysis)
        return

    # 3. Auto Web Search + Normal Chat
    extra = ""
    if any(k in t_low for k in ["news", "today", "aaj", "latest", "price", "weather", "rate", "search", "find", "batao", "kya hai"]):
        extra = await asyncio.to_thread(web_search, text)

    reply = await asyncio.to_thread(ask_aaybee, uid, text, extra)
    await send_smart_reply(update, uid, reply)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await process_user_prompt(update, context, update.message.text.strip())

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    voice_file = await update.message.voice.get_file()
    audio_bytes = await voice_file.download_as_bytearray()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    spoken, err = await asyncio.to_thread(
        generate_with_fallback,
        [
            "Transcribe ONLY the spoken words accurately in the original language.",
            types.Part.from_bytes(data=bytes(audio_bytes), mime_type="audio/ogg")
        ]
    )
    if spoken and spoken.strip():
        clean_spoken = spoken.strip()
        await update.message.reply_text(f"<b><code>Aapne kaha:</code></b> {clean_spoken}", parse_mode=ParseMode.HTML)
        await process_user_prompt(update, context, clean_spoken)
    else:
        await update.message.reply_text("Voice limit ya error — thori der baad try karein.")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    photo_file = await update.message.photo[-1].get_file()
    img_bytes = await photo_file.download_as_bytearray()
    caption = update.message.caption or "Is image/chart ka crisp analysis karo."
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    reply, err = await asyncio.to_thread(
        generate_with_fallback,
        [caption, types.Part.from_bytes(data=bytes(img_bytes), mime_type="image/jpeg")]
    )
    if reply:
        await send_smart_reply(update, uid, reply)
    else:
        await update.message.reply_text("Photo limit ya error — thori der baad try karein.")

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
