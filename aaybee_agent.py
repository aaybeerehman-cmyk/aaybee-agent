import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
import urllib.parse

st.set_page_config(page_title="AB", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

    :root { color-scheme: dark !important; }
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, sans-serif !important;
        -webkit-font-smoothing: antialiased;
        color: #f8fafc !important;
    }

    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: radial-gradient(ellipse at 20% 0%, rgba(56, 189, 248, 0.14) 0%, transparent 45%),
                    radial-gradient(ellipse at 85% 25%, rgba(99, 102, 241, 0.12) 0%, transparent 45%),
                    #060913 !important;
        color: #f8fafc !important;
    }

    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
        visibility: hidden !important; display: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        pointer-events: none !important;
    }

    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 6rem !important;
        max-width: 760px !important;
    }

    /* Keep Top Bar Horizontal & Clickable on Mobile */
    div[data-testid="stHorizontalBlock"]:first-of-type {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: space-between !important;
        align-items: center !important;
        width: 100% !important;
        gap: 8px !important;
        margin-bottom: 12px !important;
        position: relative !important;
        z-index: 50 !important;
    }
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(1),
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(3) {
        width: 46px !important;
        flex: 0 0 46px !important;
        min-width: 46px !important;
    }
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(2) {
        flex: 1 1 auto !important;
        min-width: 140px !important;
    }
    div[data-testid="stHorizontalBlock"]:first-of-type .stButton > button {
        width: 44px !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 !important;
        border-radius: 50% !important;
        background: rgba(255, 255, 255, 0.09) !important;
        backdrop-filter: blur(22px) !important;
        border: 1px solid rgba(255, 255, 255, 0.18) !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        color: #f8fafc !important;
        font-size: 18px !important;
    }

    /* ChatGPT Slide-Over Glass Drawer */
    .cgpt-drawer {
        background: linear-gradient(180deg, rgba(13, 18, 32, 0.98) 0%, rgba(7, 10, 20, 0.99) 100%);
        backdrop-filter: blur(36px) saturate(190%);
        -webkit-backdrop-filter: blur(36px) saturate(190%);
        border: 1px solid rgba(255, 255, 255, 0.15);
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.85), inset 0 1px 0 rgba(255, 255, 255, 0.2);
        border-radius: 26px;
        padding: 18px 14px 16px 14px;
        margin-bottom: 18px;
        width: 100%;
        max-width: 380px;
    }
    .cgpt-brand { font-size: 22px; font-weight: 700; color: #ffffff !important; padding: 0 8px 12px 8px; }
    .cgpt-sec-label { font-size: 11px; font-weight: 600; letter-spacing: 0.8px; color: #7dd3fc !important; margin: 16px 0 6px 10px; text-transform: uppercase; }
    .cgpt-menu-list .stButton > button {
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: #f1f5f9 !important; border-radius: 12px !important; padding: 9px 10px !important;
        font-size: 14.5px !important; font-weight: 500 !important; text-align: left !important; justify-content: flex-start !important; width: 100% !important;
    }
    .cgpt-menu-list .stButton > button:hover { background: rgba(255, 255, 255, 0.08) !important; }

    .ar-badge {
        width: 38px; height: 38px; border-radius: 50%;
        background: linear-gradient(135deg, #059669, #10b981); color: #ffffff;
        font-size: 13px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center;
    }
    .blue-chat-btn .stButton > button {
        background: linear-gradient(135deg, #2563eb, #3b82f6) !important; border: none !important;
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.45) !important; color: #ffffff !important;
        border-radius: 999px !important; padding: 9px 22px !important; font-size: 14px !important; font-weight: 600 !important;
    }

    /* Clean ChatGPT Message Layout */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessage"] > div:first-child:has(svg) {
        display: none !important; width: 0px !important;
    }
    [data-testid="stChatMessage"] {
        background: transparent !important; border: none !important; box-shadow: none !important;
        padding: 6px 4px !important; margin-bottom: 14px !important;
    }
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li {
        font-size: 15.5px !important; line-height: 1.68 !important; color: #f1f5f9 !important;
    }
    .user-pill-row { display: flex; justify-content: flex-end; width: 100%; margin: 8px 0 14px 0; }
    .user-pill-bubble {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.18), rgba(99, 102, 241, 0.14));
        backdrop-filter: blur(22px); border: 1px solid rgba(125, 211, 252, 0.26);
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.22);
        color: #ffffff; padding: 10px 18px; border-radius: 22px; max-width: 82%; font-size: 15px; line-height: 1.55;
    }

    /* General Buttons & Dark Inputs */
    .stButton > button {
        background: rgba(255, 255, 255, 0.08) !important; border: 1px solid rgba(255, 255, 255, 0.14) !important;
        color: #f8fafc !important; border-radius: 16px !important;
    }
    .stButton > button p, .stButton > button span { color: inherit !important; }
    .stTextInput > div > div, .stTextArea > div > div, .stSelectbox > div > div {
        background: rgba(255, 255, 255, 0.07) !important; border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 18px !important; color: #f8fafc !important;
    }
    .stTextInput input, .stTextArea textarea {
        background: transparent !important; color: #f8fafc !important; -webkit-text-fill-color: #f8fafc !important;
    }

    .starter-spacer { min-height: 36vh; }
    .starter-rows .stButton > button {
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: #cbd5e1 !important; padding: 10px 6px !important; font-size: 14.5px !important;
        text-align: left !important; justify-content: flex-start !important;
    }

    /* Voice Dock Above Chat Input */
    .voice-dock-label {
        font-size: 11px; font-weight: 600; letter-spacing: 0.8px; color: #7dd3fc;
        text-transform: uppercase; margin: 8px 0 4px 4px;
    }

    /* Seamless Neon Glass Pill Chat Input */
    [data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }
    [data-testid="stChatInput"] {
        background: rgba(16, 22, 38, 0.92) !important;
        backdrop-filter: blur(28px) !important;
        border: 1px solid rgba(56, 189, 248, 0.38) !important;
        border-radius: 999px !important;
        box-shadow: 0 0 22px rgba(56, 189, 248, 0.20), 0 8px 28px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.2) !important;
        padding: 4px 10px !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: rgba(96, 165, 250, 0.95) !important;
        box-shadow: 0 0 26px rgba(56, 189, 248, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.28) !important;
    }
    [data-testid="stChatInput"] div, [data-testid="stChatInput"] textarea {
        background: transparent !important; border: none !important; box-shadow: none !important; outline: none !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #f8fafc !important; -webkit-text-fill-color: #f8fafc !important; font-size: 15px !important; padding-left: 8px !important;
    }
    [data-testid="stChatInputSubmitButton"] {
        background: linear-gradient(135deg, #2563eb, #38bdf8) !important;
        border: none !important; border-radius: 50% !important; color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
X_API_KEY = st.secrets.get("X_API_KEY", "").strip()
X_API_SECRET = st.secrets.get("X_API_SECRET", "").strip()
X_ACCESS_TOKEN = st.secrets.get("X_ACCESS_TOKEN", "").strip()
X_ACCESS_SECRET = st.secrets.get("X_ACCESS_SECRET", "").strip()

@st.cache_resource
def get_ai_client(key):
    return genai.Client(api_key=key, http_options={"api_version": "v1beta"})

ai_client = get_ai_client(GEMINI_API_KEY)

# ==========================================
# SESSION STATE
# ==========================================
if "chats" not in st.session_state:
    st.session_state.chats = {"Greeting": []}
if "active_chat" not in st.session_state:
    st.session_state.active_chat = "Greeting"
if "menu_open" not in st.session_state:
    st.session_state.menu_open = False
if "speak_last" not in st.session_state:
    st.session_state.speak_last = False
if "voice_choice" not in st.session_state:
    st.session_state.voice_choice = "Executive Male (Deep)"
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "Gemini 3.8 Flash (Best Agent)"
if "active_agent_mode" not in st.session_state:
    st.session_state.active_agent_mode = "Standard Executive Co-Pilot"
if "custom_persona" not in st.session_state:
    st.session_state.custom_persona = "Executive, sharp, articulate, concise, zero emojis."
if "library_notes" not in st.session_state:
    st.session_state.library_notes = []
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"

messages = st.session_state.chats[st.session_state.active_chat]

# ==========================================
# COMPLETE GEMINI MODEL SUITE & SPECIALIZED AGENTS
# ==========================================
MODEL_MAP = {
    "Gemini 3.8 Flash (Best Agent)": ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"],
    "Gemini 3.1 Pro (Most Powerful)": ["gemini-3.1-pro", "gemini-2.5-pro", "gemini-3.8-flash"],
    "Gemini 3 Pro": ["gemini-3-pro", "gemini-2.5-pro", "gemini-3.8-flash"],
    "Gemini 3.7 Flash": ["gemini-3.7-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"],
    "Gemini 3.6 Flash": ["gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"],
    "Gemini 3.5 Flash": ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"],
    "Gemini 3 Flash": ["gemini-3-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"],
    "Gemini 3.5 Flash-Lite (Fastest)": ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"],
    "Gemini 3.1 Flash-Lite": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-2.5-flash"],
    "Gemini Deep Think (Reasoning)": ["gemini-3.1-pro", "gemini-2.5-pro", "gemini-3.8-flash"],
    "Gemini Nano (Ultra-Concise)": ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
}

SPECIALIZED_AGENTS = {
    "Gemini Deep Research": "Tum Gemini Deep Research agent ho. Har topic par comprehensive, multi-angle, well-structured executive research report do aur zaroorat par web search tool use karo.",
    "Gemini Deep Think": "Tum Gemini Deep Think reasoning mode ho. Har maslay ko step-by-step deep logic, edge cases, aur strategic clarity ke saath solve karo.",
    "Gemini Nano": "Tum Gemini Nano ultra-fast on-device style assistant ho. Har sawal ka jawab sirf 1 se 2 crisp lines mein do.",
    "Nano Banana 3 / Pro (Image)": "Tum Nano Banana 3 / Pro visual director ho. User ke idea ko vivid visual mein badlo.",
    "Veo 3.1 / Veo 3 (Video)": "Tum Veo 3.1 / Veo 3 AI Cinema Director ho. User ke idea ke liye scene-by-scene cinematic video script, camera angles, lighting, aur Veo generation prompts likho.",
    "Lyria 3.5 / Lyria 4 (Music)": "Tum Lyria 3.5 / Lyria 4 Music Composer ho. User ke mood ya topic ke mutabiq complete song lyrics, rhythm/BPM, instruments, aur Suno/Lyria style audio prompts banao.",
    "Genie (Interactive World/App)": "Tum Genie Interactive Architect ho. User ke liye playable mini-games, interactive HTML/JS apps, ya creative virtual worlds ka complete working code aur design banao.",
    "Market & Trading Desk": "Tum institutional Forex, Gold, aur Crypto analyst ho. Live market price, 24H range, aur EMA structure check karke sharp setup do.",
    "X (Twitter) Auto-Publisher": "Tum X growth strategist ho. Crisp, high-engagement tweet likho aur publish tool se post karo."
}

# ==========================================
# LAZY-LOADED TOOLS
# ==========================================
def search_the_world(query: str) -> str:
    """Latest news aur real-time web info search karta hai."""
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=5)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else "No results found."
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    """Live market price, 24h range, aur EMA trend nikalta hai."""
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
        return "X keys Streamlit Secrets mein set nahi hain."
    try:
        import tweepy
        x_client = tweepy.Client(consumer_key=X_API_KEY, consumer_secret=X_API_SECRET, access_token=X_ACCESS_TOKEN, access_token_secret=X_ACCESS_SECRET)
        res = x_client.create_tweet(text=post_text[:275])
        return f"Posted on X. (Tweet ID: {res.data['id']})"
    except Exception as e:
        return f"X post failed: {str(e)}"

def is_image_request(text: str) -> bool:
    t = text.lower()
    if "Nano Banana" in st.session_state.active_agent_mode:
        return True
    img_words = ["image", "imahe", "pic", "picture", "photo", "tasveer", "sticker", "draw", "sketch", "wallpaper", "logo"]
    action_words = ["banao", "bana", "create", "generate", "make", "design", "dikhao", "show"]
    return any(w in t for w in img_words) and (any(a in t for a in action_words) or len(t.split()) <= 6)

def build_image_prompt_and_url(user_text: str) -> str:
    clean_prompt = user_text
    for model_name in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = ai_client.models.generate_content(
                model=model_name,
                contents=f"Convert this request into a vivid, high-detail English image prompt (max 18 words, no quotes): {user_text}"
            )
            if res.text:
                clean_prompt = res.text.strip().strip('"')
                break
        except Exception:
            continue
    return f"https://image.pollinations.ai/prompt/{urllib.parse.quote(clean_prompt)}?width=768&height=768&model=flux&nologo=true"

def needs_live_tools(text: str) -> bool:
    if st.session_state.active_agent_mode in ["Gemini Deep Research", "Market & Trading Desk", "X (Twitter) Auto-Publisher"]:
        return True
    keywords = ["gold", "xau", "eurusd", "gbpusd", "btc", "bitcoin", "forex", "market", "price", "setup", "news", "headline", "post", "tweet", "x par", "search", "latest", "today", "aaj ki", "research"]
    t = text.lower()
    return any(k in t for k in keywords)

def build_system_instruction():
    agent_spec = SPECIALIZED_AGENTS.get(st.session_state.active_agent_mode, "")
    return f"Tumhara naam Aaybee (AB) hai. Active Mode: {st.session_state.active_agent_mode}. {agent_spec} User Tone: {st.session_state.custom_persona}. Strict Rule: Kabhi emoji use mat karo. Crisp, executive, aur fast jawab do."

def stream_aaybee_brain(chat_history):
    if not GEMINI_API_KEY:
        yield "GEMINI_API_KEY missing in Secrets."
        return
    contents = [types.Content(role=("user" if m["role"] == "user" else "model"), parts=[types.Part.from_text(text=m["content"])]) for m in chat_history[-10:] if not m.get("image_url")]
    last_msg = chat_history[-1]["content"] if chat_history else ""
    active_tools = [search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x] if needs_live_tools(last_msg) else None

    last_error = ""
    for model_name in MODEL_MAP.get(st.session_state.selected_model, ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]):
        try:
            cfg = types.GenerateContentConfig(system_instruction=build_system_instruction(), temperature=0.55)
            if active_tools:
                cfg.tools = active_tools
            stream = ai_client.models.generate_content_stream(model=model_name, contents=contents, config=cfg)
            has_yielded = False
            for chunk in stream:
                if chunk.text:
                    has_yielded = True
                    yield chunk.text
            if has_yielded:
                return
        except Exception as e:
            last_error = f"[{model_name}] {str(e)}"
    yield f"API Error: {last_error}"

# ==========================================
# CUSTOMIZABLE VOICE ENGINE
# ==========================================
VOICE_PROFILES = {
    "Executive Male (Deep)": {"pitch": "0.88", "rate": "0.98", "gender": "male", "lang": "en-US"},
    "Natural Male (Crisp)": {"pitch": "1.02", "rate": "1.04", "gender": "male", "lang": "en-GB"},
    "Soft Female (Clear)": {"pitch": "1.12", "rate": "1.00", "gender": "female", "lang": "en-US"},
    "Expressive Female (Warm)": {"pitch": "1.18", "rate": "1.03", "gender": "female", "lang": "en-GB"},
    "Urdu / Arabic Voice": {"pitch": "1.00", "rate": "0.96", "gender": "any", "lang": "ur-PK"}
}

def transcribe_voice(audio_bytes):
    for model_name in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = ai_client.models.generate_content(model=model_name, contents=["Transcribe this audio accurately in the exact language spoken. Return only spoken text.", types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")])
            if res.text:
                return res.text.strip()
        except Exception:
            continue
    return ""

def speak_text_in_browser(text):
    clean = text.replace('"', "'").replace("\n", " ").replace("*", "").replace("#", "")[:600]
    prof = VOICE_PROFILES.get(st.session_state.voice_choice, VOICE_PROFILES["Executive Male (Deep)"])
    components.html(f"""
    <script>
        window.speechSynthesis.cancel();
        function speakNow() {{
            const voices = window.speechSynthesis.getVoices();
            const u = new SpeechSynthesisUtterance("{clean}");
            u.pitch = {prof['pitch']};
            u.rate = {prof['rate']};
            const targetLang = "{prof['lang']}";
            const gender = "{prof['gender']}";
            let picked = voices.find(v => v.lang.startsWith(targetLang.slice(0,2)) && (gender === "any" || (gender === "female" ? /female|samantha|zira|victoria|google uk english female/i.test(v.name) : /male|daniel|david|alex|google uk english male/i.test(v.name))));
            if (!picked) picked = voices.find(v => v.lang.startsWith(targetLang.slice(0,2)));
            if (picked) u.voice = picked;
            window.speechSynthesis.speak(u);
        }}
        if (window.speechSynthesis.getVoices().length === 0) {{
            window.speechSynthesis.onvoiceschanged = speakNow;
        }} else {{
            speakNow();
        }}
    </script>
    """, height=0)

def toggle_menu():
    st.session_state.menu_open = not st.session_state.menu_open

def switch_to_chat(title, agent_mode=None, seed_role=None, seed_text=None):
    st.session_state.active_view = "chat"
    st.session_state.menu_open = False
    if agent_mode:
        st.session_state.active_agent_mode = agent_mode
    if title not in st.session_state.chats:
        st.session_state.chats[title] = []
    st.session_state.active_chat = title
    if seed_role and seed_text:
        st.session_state.chats[title].append({"role": seed_role, "content": seed_text})
    st.rerun()

def render_user_bubble(text):
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    st.markdown(f'<div class="user-pill-row"><div class="user-pill-bubble">{safe}</div></div>', unsafe_allow_html=True)

# ==========================================
# TOP HEADER: '=' MENU + ACTIVE MODEL PILL + NEW CHAT
# ==========================================
col_left, col_mid, col_right = st.columns([1, 4, 1])
with col_left:
    st.button("×" if st.session_state.menu_open else "=", key="btn_menu", on_click=toggle_menu)
with col_mid:
    st.session_state.selected_model = st.selectbox("Model", list(MODEL_MAP.keys()), index=list(MODEL_MAP.keys()).index(st.session_state.selected_model), label_visibility="collapsed")
with col_right:
    if st.button("+", key="btn_quick_new"):
        new_name = f"Session {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.active_chat = new_name
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
        st.rerun()

# ==========================================
# CHATGPT SLIDE-OVER DRAWER
# ==========================================
if st.session_state.menu_open:
    st.markdown('<div class="cgpt-drawer">', unsafe_allow_html=True)
    st.markdown('<div class="cgpt-brand">AB</div>', unsafe_allow_html=True)
    search_q = st.text_input("Search", placeholder="Search chats or agents...", label_visibility="collapsed")

    st.markdown('<div class="cgpt-menu-list">', unsafe_allow_html=True)
    for label, view_name in [
        ("Nano Banana 3 / Images", "images"),
        ("Library", "library"),
        ("Customize Models & Voice", "customize"),
        ("Projects", "projects"),
        ("Explore All Agents (Veo, Lyria, Genie...)", "explore")
    ]:
        if st.button(label, key=f"nav_{view_name}", use_container_width=True):
            st.session_state.active_view = view_name
            st.session_state.menu_open = False
            st.rerun()

    st.markdown('<div class="cgpt-sec-label">Special Gemini Agents</div>', unsafe_allow_html=True)
    for agent_name in ["Gemini Deep Research", "Gemini Deep Think", "Gemini Nano", "Veo 3.1 / Veo 3 (Video)", "Lyria 3.5 / Lyria 4 (Music)", "Genie (Interactive World/App)"]:
        if not search_q or search_q.lower() in agent_name.lower():
            if st.button(agent_name, key=f"ag_{agent_name}", use_container_width=True):
                switch_to_chat(agent_name, agent_mode=agent_name, seed_role="assistant", seed_text=f"{agent_name} active. Apna prompt ya command dein.")

    st.markdown('<div class="cgpt-sec-label">Pinned</div>', unsafe_allow_html=True)
    if st.button("Live Market Pulse", key="pin_market", use_container_width=True):
        switch_to_chat("Market Pulse", "Market & Trading Desk", "user", "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price, 24H range, aur 1H structure check karke sharp summary do.")
    if st.button("Post to X", key="pin_x", use_container_width=True):
        switch_to_chat("X Publisher", "X (Twitter) Auto-Publisher", "user", "Abhi ki live market aur breaking news dekh kar ek sharp insight tweet likho (bina kisi emoji ke) aur usay X par publish kar do.")

    st.markdown('<div class="cgpt-sec-label">Chats</div>', unsafe_allow_html=True)
    for chat_name in list(st.session_state.chats.keys()):
        if not search_q or search_q.lower() in chat_name.lower():
            if st.button(chat_name, key=f"chat_{chat_name}", use_container_width=True):
                st.session_state.active_view = "chat"
                st.session_state.active_chat = chat_name
                st.session_state.menu_open = False
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    f1, f2 = st.columns([2.2, 1])
    with f1:
        st.markdown('<div class="blue-chat-btn">', unsafe_allow_html=True)
        if st.button("+ Chat", key="drawer_new_chat", use_container_width=True):
            new_name = f"Session {len(st.session_state.chats) + 1}"
            st.session_state.chats[new_name] = []
            st.session_state.active_chat = new_name
            st.session_state.active_agent_mode = "Standard Executive Co-Pilot"
            st.session_state.active_view = "chat"
            st.session_state.menu_open = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with f2:
        st.markdown('<div style="text-align:right;padding-top:14px;"><span class="ar-badge">AR</span></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# VIEWS: IMAGES / LIBRARY / CUSTOMIZE / PROJECTS / EXPLORE
# ==========================================
elif st.session_state.active_view == "images":
    st.markdown("### Nano Banana 3 / Nano Banana Pro")
    img_prompt = st.text_input("Describe the image or sticker to create...")
    if st.button("Generate Visual") and img_prompt:
        with st.spinner("Generating..."):
            url = build_image_prompt_and_url(img_prompt)
            st.image(url, use_container_width=True)
            st.session_state.library_notes.append(f"Image: {img_prompt} -> {url}")
    if st.button("Back to Chat"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "library":
    st.markdown("### Library")
    if not st.session_state.library_notes:
        st.caption("No saved items yet.")
    for item in reversed(st.session_state.library_notes):
        st.info(item)
    if st.button("Back to Chat"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "customize":
    st.markdown("### Customize AB")
    st.session_state.selected_model = st.selectbox("Active Gemini Model", list(MODEL_MAP.keys()), index=list(MODEL_MAP.keys()).index(st.session_state.selected_model))
    st.session_state.voice_choice = st.selectbox("Voice Agent Accent & Tone", list(VOICE_PROFILES.keys()), index=list(VOICE_PROFILES.keys()).index(st.session_state.voice_choice))
    new_persona = st.text_area("Response Instructions", value=st.session_state.custom_persona, height=110)
    if st.button("Save"):
        st.session_state.custom_persona = new_persona
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "projects":
    st.markdown("### Projects")
    if st.button("Trading & Forex Desk", use_container_width=True):
        switch_to_chat("Trading & Forex Desk", "Market & Trading Desk", "assistant", "Trading Desk active. Pair ya timeframe batayein.")
    if st.button("Operations & Excel Lab", use_container_width=True):
        switch_to_chat("Operations & Excel Lab", "Standard Executive Co-Pilot", "assistant", "Excel / Sheets ya KPI requirement batayein.")
    if st.button("Brand & Content Studio", use_container_width=True):
        switch_to_chat("Brand & Content Studio", "Veo 3.1 / Veo 3 (Video)", "assistant", "Brand copy, video script, ya campaign brief share karein.")

elif st.session_state.active_view == "explore":
    st.markdown("### All Gemini Models & Agents")
    for idx, (title, desc) in enumerate(SPECIALIZED_AGENTS.items()):
        if st.button(title, key=f"exp_{idx}", use_container_width=True):
            switch_to_chat(title, agent_mode=title, seed_role="assistant", seed_text=f"{title} active. Apni command dein.")

# ==========================================
# MAIN CHAT + ALWAYS-READY VOICE BAR + DIRECT IMAGE
# ==========================================
else:
    if st.session_state.active_agent_mode != "Standard Executive Co-Pilot":
        st.caption(f"Active Mode: {st.session_state.active_agent_mode}")

    for message in messages:
        if message["role"] == "user":
            render_user_bubble(message["content"])
        else:
            with st.chat_message("assistant"):
                if message.get("image_url"):
                    st.image(message["image_url"], use_container_width=True)
                else:
                    st.markdown(message["content"])

    if messages and messages[-1]["role"] == "user":
        last_user_text = messages[-1]["content"]
        with st.chat_message("assistant"):
            if is_image_request(last_user_text):
                with st.spinner("Nano Banana generating..."):
                    img_url = build_image_prompt_and_url(last_user_text)
                    st.image(img_url, use_container_width=True)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": f"Generated image: {last_user_text}", "image_url": img_url})
                st.session_state.library_notes.append(f"Image: {last_user_text} -> {img_url}")
            else:
                full_reply = st.write_stream(stream_aaybee_brain(messages))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
                if st.session_state.speak_last:
                    st.session_state.speak_last = False
                    speak_text_in_browser(full_reply)

    starter_slot = st.empty()
    if not messages:
        with starter_slot.container():
            st.markdown('<div class="starter-spacer"></div><div class="starter-rows">', unsafe_allow_html=True)
            if st.button("Create an image with Nano Banana 3", key="st_img", use_container_width=True):
                st.session_state.active_view = "images"
                st.rerun()
            if st.button("Write, translate, or polish text", key="st_write", use_container_width=True):
                switch_to_chat(st.session_state.active_chat, seed_role="assistant", seed_text="Text ya topic bhejein — main likh dunga ya polish kar dunga.")
            st.markdown('</div>', unsafe_allow_html=True)

    # Always-Accessible Voice Agent Bar Right Above Chat Input
    st.markdown('<div class="voice-dock-label">Voice Agent</div>', unsafe_allow_html=True)
    vc1, vc2 = st.columns([1.4, 2])
    with vc1:
        st.session_state.voice_choice = st.selectbox("Voice", list(VOICE_PROFILES.keys()), index=list(VOICE_PROFILES.keys()).index(st.session_state.voice_choice), label_visibility="collapsed")
    with vc2:
        audio_val = st.audio_input("Tap mic to talk", label_visibility="collapsed")
        if audio_val is not None:
            audio_bytes = audio_val.getvalue()
            if st.session_state.get("last_audio_hash") != hash(audio_bytes):
                st.session_state["last_audio_hash"] = hash(audio_bytes)
                spoken_text = transcribe_voice(audio_bytes)
                if spoken_text:
                    st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": spoken_text})
                    st.session_state.speak_last = True
                    st.rerun()

    if user_input := st.chat_input("Ask AB"):
        starter_slot.empty()
        if st.session_state.active_chat == "Greeting" and not messages:
            short_title = user_input[:26].strip() or "Session 1"
            st.session_state.chats[short_title] = st.session_state.chats.pop("Greeting")
            st.session_state.active_chat = short_title
        st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": user_input})
        render_user_bubble(user_input)
        with st.chat_message("assistant"):
            if is_image_request(user_input):
                with st.spinner("Nano Banana generating..."):
                    img_url = build_image_prompt_and_url(user_input)
                    st.image(img_url, use_container_width=True)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": f"Generated image: {user_input}", "image_url": img_url})
                st.session_state.library_notes.append(f"Image: {user_input} -> {img_url}")
            else:
                full_reply = st.write_stream(stream_aaybee_brain(st.session_state.chats[st.session_state.active_chat]))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
