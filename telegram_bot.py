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
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()

X_API_KEY = os.environ.get("X_API_KEY", "").strip()
X_API_SECRET = os.environ.get("X_API_SECRET", "").strip()
X_ACCESS_TOKEN = os.environ.get("X_ACCESS_TOKEN", "").strip()
X_ACCESS_SECRET = os.environ.get("X_ACCESS_SECRET", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY, http_options={"api_version": "v1beta"})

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
# LIVE TOOLS (WEATHER, GOLD, NEARBY, X)
# ==========================================
def search_the_world(query: str) -> str:
    """Weather, nearby places, aur latest world news live web se search karta hai."""
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=5)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else "No results found."
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    """Live Gold (GC=F), Forex, aur Crypto price aur 1H trend nikalta hai."""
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
    """Latest financial headlines lata hai."""
    try:
        import feedparser
        headlines = []
        for url in ["https://www.forexlive.com/feed/news", "https://feeds.content.dowjones.io/public/rss/mw_topstories"]:
            for entry in feedparser.parse(url).entries[:4]:
                headlines.append(f"- {entry.title}")
        return "\n".join(headlines) if headlines else "No fresh news."
    except Exception as e:
        return f"News error: {str(e)}"

def publish_on_x(post_text: str) -> str:
    """X (Twitter) par post publish karta hai."""
    if not all([X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET]):
        return "X API keys configured nahi hain."
    try:
        import tweepy
        x_client = tweepy.Client(
            consumer_key=X_API_KEY,
            consumer_secret=X_API_SECRET,
            access_token=X_ACCESS_TOKEN,
            access_token_secret=X_ACCESS_SECRET
        )
        res = x_client.create_tweet(text=post_text[:275])
        return f"Posted on X. Tweet ID: {res.data['id']}"
    except Exception as e:
        return f"X post failed: {str(e)}"

def is_video_request(text: str) -> bool:
    t = text.lower()
    vid_words = ["video", "reel", "clip", "veo", "sora", "mp4"]
    act_words = ["bnao", "bna", "banao", "bana", "edit", "create", "generate", "make", "dikhao"]
    return any(w in t for w in vid_words) and any(a in t for a in act_words)

def is_image_request(text: str) -> bool:
    t = text.lower()
    img_words = ["image", "imahe", "pic", "picture", "photo", "tasveer", "sticker", "draw", "logo"]
    act_words = ["bnao", "bna", "banao", "bana", "edit", "create", "generate", "make", "dikhao"]
    return any(w in t for w in img_words) and any(a in t for a in act_words)

def craft_realistic_prompt(user_text: str, is_video=False) -> str:
    style = "authentic handheld smartphone video footage shot on iPhone 16 Pro Max, natural ambient lighting, real motion, zero CGI" if is_video else "raw 35mm / iPhone 16 Pro photograph, natural textures and lighting, zero CGI"
    for m in ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"]:
        try:
            r = ai_client.models.generate_content(
                model=m,
                contents=f"Convert into a crisp 30-word English prompt for {style}. Output ONLY the prompt:\n{user_text}"
            )
            if r.text:
                return r.text.strip().strip('"')
        except Exception:
            continue
    return f"{style}: {user_text}"

# ==========================================
# GEMINI BRAIN & MEDIA ENGINES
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
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]
    if mode == "Deep Think":
        models = ["gemini-3.1-pro", "gemini-3.8-flash", "gemini-2.5-pro"]

    last_err = ""
    for m in models:
        try:
            res = ai_client.models.generate_content(
                model=m,
                contents=hist[-12:],
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    tools=[search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x],
                    temperature=0.5
                )
            )
            reply = res.text or "Koi jawab generate nahi ho saka."
            hist.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
            return reply
        except Exception as e:
            last_err = str(e)
    return f"API Error: {last_err}"

def generate_image(user_text: str):
    prompt = craft_realistic_prompt(user_text, is_video=False)
    for m in ["gemini-3-pro-image-preview", "gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"]:
        try:
            res = ai_client.models.generate_content(
                model=m,
                contents=prompt,
                config=types.GenerateContentConfig(response_modalities=["IMAGE"])
            )
            for part in res.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    return part.inline_data.data, None
        except Exception:
            continue
    try:
        res = ai_client.models.generate_images(
            model="imagen-3.0-generate-002",
            prompt=prompt,
            config=types.GenerateImagesConfig(number_of_images=1, output_mime_type="image/jpeg")
        )
        if res.generated_images:
            return res.generated_images[0].image.image_bytes, None
    except Exception as e:
        return None, str(e)
    return None, "Image generation quota unavailable. Check Google AI Studio billing."

def generate_video(user_text: str):
    prompt = craft_realistic_prompt(user_text, is_video=True)
    last_err = ""
    for veo_model in ["veo-3.1-generate-preview", "veo-3.0-generate-preview", "veo-2.0-generate-001"]:
        try:
            op = ai_client.models.generate_videos(
                model=veo_model,
                prompt=prompt,
                config=types.GenerateVideosConfig(aspect_ratio="9:16", number_of_videos=1)
            )
            for _ in range(28):
                if op.done:
                    break
                time.sleep(3)
                op = ai_client.operations.get(op)
            if op.done and op.response and op.response.generated_videos:
                vid_obj = op.response.generated_videos[0].video
                return ai_client.files.download(file=vid_obj), None
        except Exception as e:
            last_err = str(e)
    return None, f"Veo billing/quota required: {last_err}"

# ==========================================
# TELEGRAM HANDLERS
# ==========================================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Aaybee (AB) online. Text likhein, voice note bhejein, ya photo/file attach karein.",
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
    if text == "Live Market Pulse":
        text = "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price, 24H range, aur 1H bias batao."
    elif text == "Breaking News":
        text = "Abhi ki latest global aur financial breaking news headlines batao."

    if is_video_request(text):
        wait_msg = await update.message.reply_text("Veo 3.1 video generate kar raha hai...")
        v_bytes, err = await asyncio.to_thread(generate_video, text)
        if v_bytes:
            await update.message.reply_video(video=io.BytesIO(v_bytes), filename="ab_veo.mp4")
            await wait_msg.delete()
        else:
            await wait_msg.edit_text(err)
        return

    if is_image_request(text):
        wait_msg = await update.message.reply_text("Nano Banana / Imagen 3 photo bana raha hai...")
        i_bytes, err = await asyncio.to_thread(generate_image, text)
        if i_bytes:
            await update.message.reply_photo(photo=io.BytesIO(i_bytes))
            await wait_msg.delete()
        else:
            await wait_msg.edit_text(err)
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    reply = await asyncio.to_thread(ask_aaybee, uid, text)
    await update.message.reply_text(reply[:4000], reply_markup=MENU_KB)

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    voice_file = await update.message.voice.get_file()
    audio_bytes = await voice_file.download_as_bytearray()
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        res = ai_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[
                "Transcribe this voice note in the exact language spoken (Urdu, Hindi, English, Arabic, or Roman Urdu). Return only the spoken text.",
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
            model="gemini-3.8-flash",
            contents=[caption, types.Part.from_bytes(data=bytes(img_bytes), mime_type="image/jpeg")]
        )
        await update.message.reply_text((res.text or "Done.")[:4000], reply_markup=MENU_KB)
    except Exception as e:
        await update.message.reply_text(f"Photo error: {str(e)}")

# ==========================================
# FREE RENDER WEB SERVICE HEALTH SERVER
# ==========================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"AB Bot is alive!")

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
    app.run_polling()

if __name__ == "__main__":
    main()
