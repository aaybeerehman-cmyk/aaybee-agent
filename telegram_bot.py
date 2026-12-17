import os
import io
import re
import json
import urllib.parse
import urllib.request
import asyncio
import threading
from datetime import datetime, timezone, timedelta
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
# KEYS & CONFIG
# ==========================================
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY)

RIYADH_TZ = timezone(timedelta(hours=3))
SUBSCRIBERS = set()
SENT_ALERTS = set()
LAST_BRIEFING_DATE = None

user_histories = {}
user_modes = {}
user_voice_reply = {}

MENU_KB = ReplyKeyboardMarkup(
    [
        ["Gold Chart & Analysis", "Live Market Pulse"],
        ["Forex Factory News", "War & Geo Impact"],
        ["Deep Think Mode", "Voice Reply: ON/OFF"],
        ["Clear Chat"]
    ],
    resize_keyboard=True
)

# ==========================================
# SMART MODEL ROUTER (Gemini 3 Family)
# ==========================================
def route_models(task_type: str):
    if task_type in ["deep", "research", "coding", "geo"]:
        return ["gemini-3.1-pro", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
    if task_type in ["fast", "news", "briefing"]:
        return ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite"]
    return ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]

def generate_with_router(contents, task_type="fast", config=None):
    last_err = ""
    for m in route_models(task_type):
        try:
            if config:
                res = ai_client.models.generate_content(model=m, contents=contents, config=config)
            else:
                res = ai_client.models.generate_content(model=m, contents=contents)
            if res and res.text:
                return res.text, m, None
        except Exception as e:
            last_err = str(e)
            continue
    return None, None, last_err

# ==========================================
# FOREX FACTORY CALENDAR & GEO NEWS
# ==========================================
def fetch_forex_factory_today():
    """Fetches Forex Factory JSON feed (this week) and filters USD High/Medium impact for today (Riyadh)."""
    url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []

    today_riyadh = datetime.now(RIYADH_TZ).date()
    events = []
    for item in data:
        if item.get("country") != "USD":
            continue
        if item.get("impact") not in ["High", "Medium"]:
            continue
        date_str = item.get("date", "")
        try:
            dt_utc = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            dt_riyadh = dt_utc.astimezone(RIYADH_TZ)
            if dt_riyadh.date() == today_riyadh:
                events.append({
                    "title": item.get("title", "USD Event"),
                    "impact": item.get("impact", "High"),
                    "time_str": dt_riyadh.strftime("%I:%M %p"),
                    "dt_riyadh": dt_riyadh,
                    "forecast": item.get("forecast", "-"),
                    "previous": item.get("previous", "-")
                })
        except Exception:
            continue
    events.sort(key=lambda x: x["dt_riyadh"])
    return events

def web_search(query: str, max_results: int = 4) -> str:
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=max_results)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else ""
    except Exception:
        return ""

def generate_ai_image(prompt: str):
    try:
        refined = prompt
        eng_prompt, _, _ = generate_with_router(
            f"Convert into a crisp, high-quality English image prompt (ONLY the prompt): {prompt}",
            task_type="fast"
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

# ==========================================
# MARKET DATA & CHARTS
# ==========================================
def detect_symbol(text: str):
    t = text.lower()
    if any(k in t for k in ["gold", "xau", "sona"]):
        return "GC=F", "GOLD (XAU/USD)"
    if any(k in t for k in ["eurusd", "eur/usd", "euro"]):
        return "EURUSD=X", "EUR/USD"
    if any(k in t for k in ["gbpusd", "gbp/usd", "pound"]):
        return "GBPUSD=X", "GBP/USD"
    if any(k in t for k in ["btc", "bitcoin"]):
        return "BTC-USD", "BITCOIN (BTC/USD)"
    if any(k in t for k in ["eth", "ethereum"]):
        return "ETH-USD", "ETHEREUM (ETH/USD)"
    if any(k in t for k in ["nasdaq", "us100", "nas100"]):
        return "NQ=F", "NASDAQ 100"
    return None, None

def get_quick_stats(symbol: str, label: str) -> str:
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period="5d", interval="1h")
        if df.empty:
            return f"<b>{label}</b> — Data unavailable"
        price = round(df["Close"].iloc[-1], 2)
        high_24 = round(df["High"].tail(24).max(), 2)
        low_24 = round(df["Low"].tail(24).min(), 2)
        ema_20 = round(df["Close"].ewm(span=20).mean().iloc[-1], 2)
        ema_50 = round(df["Close"].ewm(span=50).mean().iloc[-1], 2)
        bias = "BULLISH" if price > ema_20 > ema_50 else ("BEARISH" if price < ema_20 < ema_50 else "RANGING")
        return f"🔸 <b><code>{label}</code></b>\n<code>Price: {price} | 24H: {low_24}–{high_24} | {bias}</code>"
    except Exception:
        return f"<b>{label}</b> — Fetch error"

def generate_chart_and_stats(symbol: str = "GC=F", label: str = "GOLD (XAU/USD)"):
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
        bias = "BULLISH" if price > ema_20 > ema_50 else ("BEARISH" if price < ema_20 < ema_50 else "RANGING")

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

        stats = f"{label} | Price: {price} | 24H: {low_24}-{high_24} | EMA20: {ema_20} | EMA50: {ema_50} | Bias: {bias}"
        return buf, stats
    except Exception as e:
        return None, f"Chart error: {str(e)}"

# ==========================================
# PREMIUM TYPOGRAPHY (Orange-Accented Highlights)
# ==========================================
def format_premium_html(text: str, header: str = "") -> str:
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # 1. Convert ### Headings into clean orange-accented highlighted headers
    safe = re.sub(
        r"(?m)^#{1,4}\s+(.+)$",
        r"\n🔸 <b><code>\1</code></b>\n<code>──────────────────</code>",
        safe
    )

    # 2. Convert **important points** into highlighted code-pill style
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b><code>\1</code></b>", safe)

    # 3. Convert remaining *italic* text
    safe = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", safe)

    # 4. Convert markdown bullets (* or -) into clean minimal pointers
    safe = re.sub(r"(?m)^[\*\-]\s+", "▸ ", safe)

    # 5. Clean up any stray markdown symbols
    safe = safe.replace("### ", "").replace("## ", "")

    if header:
        return (
            f"🔸 <b><code>{header.upper()}</code></b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━</code>\n"
            f"{safe}"
        )[:4000]
    return safe[:4000]

def make_voice_note(text: str):
    try:
        clean = re.sub(r"[*_`#<>━─▸🔸]", "", text)[:350]
        buf = io.BytesIO()
        tts = gTTS(text=clean, lang="en" if all(ord(c) < 128 for c in clean[:40]) else "ur")
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf
    except Exception:
        return None

def ask_aaybee(user_id: int, prompt: str, extra_context: str = "", task_type: str = "fast") -> str:
    hist = user_histories.setdefault(user_id, [])
    full_prompt = f"{prompt}\n\n[LIVE DATA]:\n{extra_context}" if extra_context else prompt
    hist.append(types.Content(role="user", parts=[types.Part.from_text(text=full_prompt)]))
    mode = user_modes.get(user_id, "Executive Co-Pilot")
    sys_prompt = (
        f"Tumhara naam Aaybee (AB) hai — aik premium executive personal agent. Mode: {mode}. "
        "User jis zuban mein baat kare (Roman Urdu, Urdu, English, Hindi, Arabic) bilkul usi zuban mein crisp, refined aur professional jawab do. "
        "Important numbers, levels, aur bias ko **double asterisks** mein likho, aur section titles ko ### Heading ke format mein. "
        "Short bullet points use karo. Default location context Riyadh, Saudi Arabia (GMT+3) hai."
    )
    cfg = types.GenerateContentConfig(system_instruction=sys_prompt, temperature=0.45)
    reply, used_model, err = generate_with_router(hist[-8:], task_type=task_type, config=cfg)
    if reply:
        hist.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
        return reply
    if "429" in err or "RESOURCE_EXHAUSTED" in err:
        return f"🔸 <b><code>DAILY LIMIT REACHED</code></b>\nAI free quota khatam ho gaya hai.\n\n{extra_context[:500]}"
    return f"System Error: {err[:250]}"

async def send_premium_reply(update: Update, uid: int, raw_text: str, header: str = ""):
    html_text = format_premium_html(raw_text, header=header)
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

# ==========================================
# PROACTIVE SCHEDULER (MORNING BRIEFING + 30-MIN ALERTS)
# ==========================================
async def proactive_agent_loop(app):
    global LAST_BRIEFING_DATE
    while True:
        try:
            now = datetime.now(RIYADH_TZ)
            today_str = now.strftime("%Y-%m-%d")

            if SUBSCRIBERS:
                # 1. Daily Morning Briefing at 08:30 AM Riyadh Time
                if now.hour == 8 and 30 <= now.minute <= 35 and LAST_BRIEFING_DATE != today_str:
                    LAST_BRIEFING_DATE = today_str
                    events = await asyncio.to_thread(fetch_forex_factory_today)
                    gold_stat = await asyncio.to_thread(get_quick_stats, "GC=F", "GOLD")

                    ev_lines = "\n".join(
                        [f"▸ <b><code>{e['time_str']}</code></b> | {e['impact']} — {e['title']} (Fcst: {e['forecast']})" for e in events]
                    ) if events else "▸ Aaj koi major High/Medium USD news scheduled nahi hai."

                    brief_msg = (
                        f"🔸 <b><code>MORNING BRIEFING — {today_str}</code></b>\n"
                        f"<code>━━━━━━━━━━━━━━━━━━</code>\n"
                        f"{gold_stat}\n\n"
                        f"🔸 <b><code>FOREX FACTORY (USD — RIYADH TIME)</code></b>\n{ev_lines}\n\n"
                        f"<blockquote>Check <b>War &amp; Geo Impact</b> button for deep Gold bias analysis.</blockquote>"
                    )
                    for chat_id in list(SUBSCRIBERS):
                        try:
                            await app.bot.send_message(chat_id=chat_id, text=brief_msg, parse_mode=ParseMode.HTML)
                        except Exception:
                            pass

                # 2. Alert 30 Minutes Before High-Impact USD News
                events = await asyncio.to_thread(fetch_forex_factory_today)
                for e in events:
                    if e["impact"] != "High":
                        continue
                    diff_min = (e["dt_riyadh"] - now).total_seconds() / 60.0
                    alert_key = f"{today_str}_{e['title']}_{e['time_str']}"
                    if 25 <= diff_min <= 35 and alert_key not in SENT_ALERTS:
                        SENT_ALERTS.add(alert_key)
                        alert_msg = (
                            f"🔸 <b><code>NEWS ALERT — 30 MIN LEFT</code></b>\n"
                            f"<code>━━━━━━━━━━━━━━━━━━</code>\n"
                            f"<b>Event:</b> {e['title']}\n"
                            f"<b>Time:</b> <code>{e['time_str']} (Riyadh)</code>\n"
                            f"<b>Forecast:</b> <code>{e['forecast']}</code> | <b>Prev:</b> <code>{e['previous']}</code>\n\n"
                            f"<blockquote>Gold (XAU/USD) mein high volatility expected hai. Risk manage karein.</blockquote>"
                        )
                        for chat_id in list(SUBSCRIBERS):
                            try:
                                await app.bot.send_message(chat_id=chat_id, text=alert_msg, parse_mode=ParseMode.HTML)
                            except Exception:
                                pass
        except Exception:
            pass
        await asyncio.sleep(60)

# ==========================================
# TELEGRAM HANDLERS
# ==========================================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    chat_id = update.effective_chat.id
    SUBSCRIBERS.add(chat_id)
    user_voice_reply.setdefault(uid, False)

    welcome = (
        "🔸 <b><code>AAYBEE (AB) — EXECUTIVE AGENT ONLINE</code></b>\n"
        "<code>━━━━━━━━━━━━━━━━━━</code>\n"
        "▸ <b>Auto Morning Briefing:</b> Roz <code>08:30 AM</code> (Riyadh)\n"
        "▸ <b>Forex Factory Alerts:</b> High-Impact news se <code>30 min</code> pehle\n"
        "▸ <b>Smart Router:</b> Gemini 3 Family (auto-switch)\n"
        "▸ <b>Images + Live Charts + Voice</b> active\n\n"
        "<blockquote>Aap ab daily alerts ke liye subscribe ho chuke hain.</blockquote>"
    )
    await update.message.reply_text(welcome, parse_mode=ParseMode.HTML, reply_markup=MENU_KB)

async def process_user_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    uid = update.effective_user.id
    SUBSCRIBERS.add(update.effective_chat.id)
    t_low = text.lower()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    if text == "Clear Chat":
        user_histories[uid] = []
        await update.message.reply_text("<code>Chat history cleared.</code>", parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
        return

    if text == "Deep Think Mode":
        user_modes[uid] = "Deep Think" if user_modes.get(uid) != "Deep Think" else "Executive Co-Pilot"
        await update.message.reply_text(f"🔸 <b>Active Mode:</b> <code>{user_modes[uid]}</code>", parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
        return

    if text == "Voice Reply: ON/OFF":
        user_voice_reply[uid] = not user_voice_reply.get(uid, False)
        status = "ON" if user_voice_reply[uid] else "OFF"
        await update.message.reply_text(f"🔸 <b>Voice Reply:</b> <code>{status}</code>", parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
        return

    if text == "Live Market Pulse":
        g, e, b = await asyncio.gather(
            asyncio.to_thread(get_quick_stats, "GC=F", "GOLD (XAU/USD)"),
            asyncio.to_thread(get_quick_stats, "EURUSD=X", "EUR/USD"),
            asyncio.to_thread(get_quick_stats, "BTC-USD", "BITCOIN (BTC/USD)"),
        )
        msg = f"🔸 <b><code>LIVE MARKET PULSE</code></b>\n<code>━━━━━━━━━━━━━━━━━━</code>\n{g}\n\n{e}\n\n{b}"
        await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=MENU_KB)
        return

    if text == "Forex Factory News":
        events = await asyncio.to_thread(fetch_forex_factory_today)
        if not events:
            await update.message.reply_text(
                "🔸 <b><code>FOREX FACTORY (TODAY)</code></b>\n<code>━━━━━━━━━━━━━━━━━━</code>\nAaj koi High/Medium USD news scheduled nahi hai.",
                parse_mode=ParseMode.HTML,
                reply_markup=MENU_KB
            )
            return
        lines = "\n".join([f"▸ <b><code>{e['time_str']}</code></b> | <code>{e['impact']}</code> — {e['title']}\n   <i>Fcst: {e['forecast']} | Prev: {e['previous']}</i>" for e in events])
        await update.message.reply_text(
            f"🔸 <b><code>FOREX FACTORY — USD (RIYADH TIME)</code></b>\n<code>━━━━━━━━━━━━━━━━━━</code>\n{lines}",
            parse_mode=ParseMode.HTML,
            reply_markup=MENU_KB
        )
        return

    if text == "War & Geo Impact":
        geo = await asyncio.to_thread(web_search, "war geopolitics conflict breaking news gold impact today", 5)
        analysis = await asyncio.to_thread(
            ask_aaybee, uid, "In latest global developments/wars ka Gold (XAU/USD) par kya impact ho sakta hai? Short, sharp bullet points mein batao.", geo, "geo"
        )
        await send_premium_reply(update, uid, analysis, header="War & Geo Impact — Gold")
        return

    # Image generation trigger
    img_keywords = ["image banao", "image bnao", "tasveer banao", "tasveer bnao", "photo banao", "photo bnao", "pic banao", "generate image", "create image", "draw ", "make an image"]
    if any(k in t_low for k in img_keywords):
        await update.message.reply_text("<code>Rendering image...</code>", parse_mode=ParseMode.HTML)
        img_buf, used_prompt = await asyncio.to_thread(generate_ai_image, text)
        if img_buf:
            await update.message.reply_photo(
                photo=img_buf,
                caption=f"🔸 <b><code>GENERATED</code></b>\n<i>{used_prompt[:180]}</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=MENU_KB
            )
        else:
            await update.message.reply_text(f"Image error: {used_prompt[:200]}", reply_markup=MENU_KB)
        return

    # Trading chart trigger
    sym, label = detect_symbol(text)
    if text == "Gold Chart & Analysis" or (sym and any(w in t_low for w in ["chart", "trade", "analysis", "buy", "sell", "setup", "price", "gold", "btc", "eur"])):
        sym = sym or "GC=F"
        label = label or "GOLD (XAU/USD)"
        chart_buf, stats = await asyncio.to_thread(generate_chart_and_stats, sym, label)
        if chart_buf:
            await update.message.reply_photo(
                photo=chart_buf,
                caption=f"🔸 <b><code>{label} — 1H TECHNICAL CHART</code></b>",
                parse_mode=ParseMode.HTML
            )
        analysis = await asyncio.to_thread(ask_aaybee, uid, f"{text}\nKey levels aur crisp trading plan batao.", stats, "deep" if user_modes.get(uid) == "Deep Think" else "fast")
        await send_premium_reply(update, uid, analysis, header=label)
        return

    # Auto task routing
    task = "deep" if (user_modes.get(uid) == "Deep Think" or any(k in t_low for k in ["code", "research", "analyze", "deep", "strategy"])) else "fast"
    extra = ""
    if any(k in t_low for k in ["news", "today", "aaj", "latest", "war", "jung", "price", "rate", "search", "batao"]):
        extra = await asyncio.to_thread(web_search, text)

    reply = await asyncio.to_thread(ask_aaybee, uid, text, extra, task)
    await send_premium_reply(update, uid, reply)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await process_user_prompt(update, context, update.message.text.strip())

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    voice_file = await update.message.voice.get_file()
    audio_bytes = await voice_file.download_as_bytearray()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    spoken, _, _ = await asyncio.to_thread(
        generate_with_router,
        [
            "Transcribe ONLY the spoken words accurately in the original language.",
            types.Part.from_bytes(data=bytes(audio_bytes), mime_type="audio/ogg")
        ],
        "fast"
    )
    if spoken and spoken.strip():
        clean_spoken = spoken.strip()
        await update.message.reply_text(f"🔸 <b><code>TRANSCRIPT</code></b>\n<i>{clean_spoken}</i>", parse_mode=ParseMode.HTML)
        await process_user_prompt(update, context, clean_spoken)
    else:
        await update.message.reply_text("<code>Voice transcription limit reached.</code>", parse_mode=ParseMode.HTML)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    photo_file = await update.message.photo[-1].get_file()
    img_bytes = await photo_file.download_as_bytearray()
    caption = update.message.caption or "Is image/chart ka crisp executive analysis karo."
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    reply, _, _ = await asyncio.to_thread(
        generate_with_router,
        [caption, types.Part.from_bytes(data=bytes(img_bytes), mime_type="image/jpeg")],
        "deep"
    )
    if reply:
        await send_premium_reply(update, uid, reply, header="Visual Analysis")
    else:
        await update.message.reply_text("<code>Visual analysis limit reached.</code>", parse_mode=ParseMode.HTML)

# ==========================================
# HEALTH SERVER (RENDER FREE TIER)
# ==========================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"AB Executive Agent Online!")
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()
    def log_message(self, format, *args):
        return

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

async def post_init(application):
    asyncio.create_task(proactive_agent_loop(application))

def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN missing!")
    threading.Thread(target=run_health_server, daemon=True).start()
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
