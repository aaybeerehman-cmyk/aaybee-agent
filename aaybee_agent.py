import streamlit as st
import streamlit.components.v1 as components
import feedparser
import yfinance as yf
import tweepy
from duckduckgo_search import DDGS
from google import genai
from google.genai import types
import urllib.parse

st.set_page_config(page_title="AB", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

    :root {
        color-scheme: dark !important;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        -webkit-font-smoothing: antialiased;
        color: #f8fafc !important;
    }

    /* Deep Obsidian Frosted Glass Background */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: radial-gradient(ellipse at 18% 0%, rgba(56, 189, 248, 0.16) 0%, transparent 45%),
                    radial-gradient(ellipse at 85% 20%, rgba(99, 102, 241, 0.14) 0%, transparent 45%),
                    radial-gradient(ellipse at 50% 100%, rgba(14, 165, 233, 0.12) 0%, transparent 50%),
                    #050810 !important;
        color: #f8fafc !important;
    }

    /* Hide Default Streamlit Toolbar/Footer but Keep Header Transparent */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
        visibility: hidden !important;
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 0px !important;
    }

    .block-container {
        padding-top: 1.1rem !important;
        max-width: 820px !important;
    }

    /* Force ALL Buttons (Main + Sidebar) to Dark Frosted Glass with Bright Text */
    .stButton > button,
    button[kind="secondary"],
    button[kind="primary"] {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.09) 0%, rgba(255, 255, 255, 0.03) 100%) !important;
        backdrop-filter: blur(22px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(22px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        color: #f8fafc !important;
        border-radius: 16px !important;
        padding: 10px 16px !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }

    .stButton > button p,
    .stButton > button span,
    .stButton > button div {
        color: #f8fafc !important;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.22), rgba(99, 102, 241, 0.14)) !important;
        border-color: rgba(125, 211, 252, 0.48) !important;
        color: #ffffff !important;
    }

    /* Force ALL Text Inputs & Textareas to Dark Frosted Glass */
    .stTextInput > div > div,
    .stTextArea > div > div {
        background: rgba(15, 23, 42, 0.78) !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(56, 189, 248, 0.32) !important;
        border-radius: 16px !important;
        color: #f8fafc !important;
    }

    .stTextInput input,
    .stTextArea textarea {
        background: transparent !important;
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        caret-color: #38bdf8 !important;
    }

    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #94a3b8 !important;
        -webkit-text-fill-color: #94a3b8 !important;
    }

    /* Frosted Glass Chat Messages */
    [data-testid="stChatMessage"] {
        background: linear-gradient(145deg, rgba(255, 255, 255, 0.075) 0%, rgba(255, 255, 255, 0.025) 100%) !important;
        backdrop-filter: blur(26px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 10px 32px rgba(0, 0, 0, 0.40), inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
        border-radius: 22px !important;
        padding: 15px 19px !important;
        margin-bottom: 14px !important;
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] span {
        font-size: 15px !important;
        line-height: 1.66 !important;
        color: #f1f5f9 !important;
    }

    /* ChatGPT-Style Slide-Over Glass Drawer Panel */
    .glass-drawer {
        background: linear-gradient(180deg, rgba(12, 18, 34, 0.92) 0%, rgba(7, 10, 20, 0.97) 100%);
        backdrop-filter: blur(32px) saturate(190%);
        -webkit-backdrop-filter: blur(32px) saturate(190%);
        border: 1px solid rgba(255, 255, 255, 0.14);
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.20);
        border-radius: 24px;
        padding: 18px 16px;
        margin-bottom: 18px;
    }

    .drawer-title {
        font-size: 20px;
        font-weight: 700;
        color: #ffffff !important;
        margin-bottom: 12px;
        padding-left: 4px;
    }

    .drawer-section {
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        color: #7dd3fc !important;
        margin: 16px 0 8px 4px;
    }

    /* Neon-Glow Pill Chat Input (No Red Border) */
    [data-testid="stBottom"], [data-testid="stBottom"] > div {
        background: transparent !important;
    }

    [data-testid="stChatInput"] {
        background: linear-gradient(135deg, rgba(18, 26, 46, 0.85) 0%, rgba(10, 15, 28, 0.92) 100%) !important;
        backdrop-filter: blur(28px) saturate(190%) !important;
        border: 1px solid rgba(56, 189, 248, 0.38) !important;
        border-radius: 30px !important;
        box-shadow: 0 0 22px rgba(56, 189, 248, 0.20), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        padding: 4px 8px !important;
    }

    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"] > div:focus-within,
    [data-testid="stChatInput"] textarea:focus {
        border-color: rgba(96, 165, 250, 0.90) !important;
        outline: none !important;
        box-shadow: 0 0 28px rgba(56, 189, 248, 0.42), 0 0 48px rgba(99, 102, 241, 0.22) !important;
    }

    [data-testid="stChatInput"] > div {
        border: none !important;
        box-shadow: none !important;
        background: transparent !important;
    }

    [data-testid="stChatInput"] textarea {
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        font-size: 15px !important;
        caret-color: #38bdf8 !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #94a3b8 !important;
        -webkit-text-fill-color: #94a3b8 !important;
    }

    [data-testid="stChatInputSubmitButton"] {
        background: linear-gradient(135deg, #2563eb, #38bdf8) !important;
        border: none !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.45) !important;
        border-radius: 50% !important;
        color: #ffffff !important;
    }

    .voice-box {
        background: linear-gradient(145deg, rgba(37, 99, 235, 0.18), rgba(56, 189, 248, 0.08));
        backdrop-filter: blur(24px);
        border: 1px solid rgba(96, 165, 250, 0.38);
        border-radius: 22px;
        padding: 14px 18px;
        margin-bottom: 14px;
        color: #f8fafc !important;
    }
</style>
""", unsafe_allow_html=True)

GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
X_API_KEY = st.secrets.get("X_API_KEY", "").strip()
X_API_SECRET = st.secrets.get("X_API_SECRET", "").strip()
X_ACCESS_TOKEN = st.secrets.get("X_ACCESS_TOKEN", "").strip()
X_ACCESS_SECRET = st.secrets.get("X_ACCESS_SECRET", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY, http_options={"api_version": "v1beta"})

if "chats" not in st.session_state:
    st.session_state.chats = {"New Session": []}
if "active_chat" not in st.session_state:
    st.session_state.active_chat = "New Session"
if "menu_open" not in st.session_state:
    st.session_state.menu_open = False
if "voice_mode" not in st.session_state:
    st.session_state.voice_mode = False
if "speak_last" not in st.session_state:
    st.session_state.speak_last = False
if "custom_persona" not in st.session_state:
    st.session_state.custom_persona = "Executive, sharp, articulate, concise, zero emojis."
if "library_notes" not in st.session_state:
    st.session_state.library_notes = []
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"

messages = st.session_state.chats[st.session_state.active_chat]

def search_the_world(query: str) -> str:
    """Latest news aur real-time web info search karta hai."""
    try:
        results = DDGS().text(query, max_results=5)
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results]) if results else "No results found."
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    """Live market price, 24h range, aur EMA trend nikalta hai."""
    try:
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
    headlines = []
    for url in ["https://www.forexlive.com/feed/news", "https://feeds.content.dowjones.io/public/rss/mw_topstories"]:
        for entry in feedparser.parse(url).entries[:5]:
            headlines.append(f"- {entry.title}")
    return "\n".join(headlines) if headlines else "No fresh news."

def publish_on_x(post_text: str) -> str:
    """X (Twitter) par post publish karta hai."""
    if not all([X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET]):
        return "X keys Streamlit Secrets mein set nahi hain."
    try:
        x_client = tweepy.Client(consumer_key=X_API_KEY, consumer_secret=X_API_SECRET, access_token=X_ACCESS_TOKEN, access_token_secret=X_ACCESS_SECRET)
        res = x_client.create_tweet(text=post_text[:275])
        return f"Posted on X. (Tweet ID: {res.data['id']})"
    except Exception as e:
        return f"X post failed: {str(e)}"

@st.cache_data(ttl=3600)
def get_working_models():
    candidates = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash-lite"]
    try:
        available = [m.name.replace("models/", "") for m in ai_client.models.list() if "gemini" in m.name and "flash" in m.name and "tts" not in m.name and "image" not in m.name]
        if available:
            available.sort(reverse=True)
            return available + candidates
    except Exception:
        pass
    return candidates

def build_system_instruction():
    return f"Tumhara naam Aaybee (AB) hai. Tone: {st.session_state.custom_persona}. Rules: Kabhi emoji use mat karo. Crisp, executive, aur fast jawab do. Normal conversation, translation, email drafting, formulas, aur text polishing mein external tool call mat karo. Sirf live markets, breaking news, web search, ya X post ke liye tools use karo."

def stream_aaybee_brain(chat_history):
    if not GEMINI_API_KEY:
        yield "GEMINI_API_KEY missing in Secrets."
        return
    contents = [types.Content(role=("user" if m["role"] == "user" else "model"), parts=[types.Part.from_text(text=m["content"])]) for m in chat_history[-12:]]
    last_error = ""
    for model_name in get_working_models():
        try:
            stream = ai_client.models.generate_content_stream(
                model=model_name, contents=contents,
                config=types.GenerateContentConfig(system_instruction=build_system_instruction(), tools=[search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x], temperature=0.55)
            )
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

def transcribe_voice(audio_bytes):
    for model_name in get_working_models():
        try:
            res = ai_client.models.generate_content(model=model_name, contents=["Transcribe this audio accurately in the exact language spoken. Return only spoken text.", types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")])
            if res.text:
                return res.text.strip()
        except Exception:
            continue
    return ""

def speak_text_in_browser(text):
    clean = text.replace('"', "'").replace("\n", " ").replace("*", "").replace("#", "")[:600]
    components.html(f'<script>window.speechSynthesis.cancel(); const m = new SpeechSynthesisUtterance("{clean}"); m.rate = 1.02; window.speechSynthesis.speak(m);</script>', height=0)

def switch_to_chat(title, seed_role=None, seed_text=None):
    st.session_state.active_view = "chat"
    st.session_state.menu_open = False
    if title not in st.session_state.chats:
        st.session_state.chats[title] = []
    st.session_state.active_chat = title
    if seed_role and seed_text:
        st.session_state.chats[title].append({"role": seed_role, "content": seed_text})
    st.rerun()

# ==========================================
# TOP BAR (LEFT MENU '=' + RIGHT VOICE & NEW)
# ==========================================
t1, t2, t3, t4 = st.columns([1.4, 4.4, 1.5, 1.5])
with t1:
    menu_label = "Close" if st.session_state.menu_open else "="
    if st.button(menu_label, key="toggle_drawer", use_container_width=True):
        st.session_state.menu_open = not st.session_state.menu_open
        st.rerun()
with t3:
    if st.button("Voice", key="top_voice", use_container_width=True):
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
        st.session_state.voice_mode = not st.session_state.voice_mode
        st.rerun()
with t4:
    if st.button("New", key="top_new", use_container_width=True):
        new_name = f"Session {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.active_chat = new_name
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
        st.rerun()

# ==========================================
# CHATGPT-STYLE GLASS MENU DRAWER (OPENS ON '=' TAP)
# ==========================================
if st.session_state.menu_open:
    st.markdown('<div class="glass-drawer">', unsafe_allow_html=True)
    st.markdown('<div class="drawer-title">AB</div>', unsafe_allow_html=True)
    search_q = st.text_input("Search", placeholder="Search chats or agents...", label_visibility="collapsed")

    m1, m2 = st.columns(2)
    with m1:
        if st.button("Images", key="nav_images", use_container_width=True):
            st.session_state.active_view = "images"
            st.session_state.menu_open = False
            st.rerun()
        if st.button("Customize", key="nav_custom", use_container_width=True):
            st.session_state.active_view = "customize"
            st.session_state.menu_open = False
            st.rerun()
        if st.button("Voice Agent", key="nav_voice", use_container_width=True):
            st.session_state.active_view = "chat"
            st.session_state.voice_mode = True
            st.session_state.menu_open = False
            st.rerun()
    with m2:
        if st.button("Library", key="nav_library", use_container_width=True):
            st.session_state.active_view = "library"
            st.session_state.menu_open = False
            st.rerun()
        if st.button("Projects", key="nav_projects", use_container_width=True):
            st.session_state.active_view = "projects"
            st.session_state.menu_open = False
            st.rerun()
        if st.button("Explore Agents", key="nav_explore", use_container_width=True):
            st.session_state.active_view = "explore"
            st.session_state.menu_open = False
            st.rerun()

    st.markdown('<div class="drawer-section">Pinned</div>', unsafe_allow_html=True)
    p1, p2 = st.columns(2)
    with p1:
        if st.button("Live Market Pulse", key="pin_market", use_container_width=True):
            switch_to_chat("Market Pulse", "user", "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price, 24H range, aur 1H structure check karke sharp summary do.")
    with p2:
        if st.button("Post to X", key="pin_x", use_container_width=True):
            switch_to_chat("X Publisher", "user", "Abhi ki live market aur breaking news dekh kar ek sharp insight tweet likho (bina kisi emoji ke) aur usay X par publish kar do.")

    st.markdown('<div class="drawer-section">Chats</div>', unsafe_allow_html=True)
    for chat_name in list(st.session_state.chats.keys()):
        if not search_q or search_q.lower() in chat_name.lower():
            if st.button(chat_name, key=f"chat_{chat_name}", use_container_width=True):
                st.session_state.active_view = "chat"
                st.session_state.active_chat = chat_name
                st.session_state.menu_open = False
                st.rerun()

    if st.button("+ New Chat", key="drawer_new_chat", use_container_width=True):
        new_name = f"Session {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.active_chat = new_name
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# VIEWS: IMAGES / LIBRARY / CUSTOMIZE / PROJECTS / EXPLORE / CHAT
# ==========================================
if st.session_state.active_view == "images":
    st.markdown("### Image Studio")
    img_prompt = st.text_input("Describe the visual or sticker to generate...")
    if st.button("Generate Visual") and img_prompt:
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(img_prompt)}?width=1024&height=1024&nologo=true"
        st.image(url, use_container_width=True)
        st.session_state.library_notes.append(f"Image: {img_prompt} -> {url}")
    if st.button("Back to Chat"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "library":
    st.markdown("### Saved Library")
    if not st.session_state.library_notes:
        st.caption("Koi saved item nahi hai.")
    for item in reversed(st.session_state.library_notes):
        st.info(item)
    if st.button("Back to Chat"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "customize":
    st.markdown("### Customize AB")
    new_persona = st.text_area("AB Response Style & Instructions", value=st.session_state.custom_persona, height=130)
    if st.button("Save Preferences"):
        st.session_state.custom_persona = new_persona
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "projects":
    st.markdown("### Projects")
    p1, p2, p3 = st.columns(3)
    with p1:
        if st.button("Trading & Forex Desk", use_container_width=True):
            switch_to_chat("Trading & Forex Desk", "assistant", "Trading Desk active. Pair ya timeframe batayein.")
    with p2:
        if st.button("Operations & Excel Lab", use_container_width=True):
            switch_to_chat("Operations & Excel Lab", "assistant", "Excel / Sheets ya KPI requirement batayein.")
    with p3:
        if st.button("Brand & Content Studio", use_container_width=True):
            switch_to_chat("Brand & Content Studio", "assistant", "Brand copy, script, ya campaign brief share karein.")

elif st.session_state.active_view == "explore":
    st.markdown("### Explore AB Agents")
    agents = [
        ("Market & Gold Analyst", "Gold (GC=F) aur major pairs ka live intraday structure check karo."),
        ("Breaking News Radar", "Abhi ki global aur financial breaking news ke top highlights batao."),
        ("X Auto-Publisher", "Live market insight par ek sharp tweet likho aur X par publish kar do."),
        ("Executive Text Polisher", "Mera text clean, natural, aur high-impact English mein polish karo."),
        ("Multi-Language Translator", "Mera text English, Urdu, Roman Urdu, ya Arabic mein translate karo."),
        ("Excel & Formula Architect", "Mere data ke liye exact Excel / Google Sheets formula banao."),
        ("Short-Form Video Scripter", "Ek engaging 60-second voiceover script likho."),
        ("Deep Web Researcher", "Latest web sources se kisi topic par verified research summary do.")
    ]
    cols = st.columns(2)
    for idx, (title, prompt) in enumerate(agents):
        with cols[idx % 2]:
            if st.button(title, key=f"exp_{idx}", use_container_width=True):
                switch_to_chat(title, "user", prompt)

else:
    if st.session_state.voice_mode:
        st.markdown('<div class="voice-box"><strong>AB Live Voice Agent</strong> — Mic par tap karke bolein; AB voice aur text dono mein jawab dega.</div>', unsafe_allow_html=True)
        audio_val = st.audio_input("Speak to AB", label_visibility="collapsed")
        if audio_val is not None:
            audio_bytes = audio_val.getvalue()
            if st.session_state.get("last_audio_hash") != hash(audio_bytes):
                st.session_state["last_audio_hash"] = hash(audio_bytes)
                spoken_text = transcribe_voice(audio_bytes)
                if spoken_text:
                    st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": spoken_text})
                    st.session_state.speak_last = True
                    st.rerun()

    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if messages and messages[-1]["role"] == "user":
        with st.chat_message("assistant"):
            full_reply = st.write_stream(stream_aaybee_brain(messages))
        st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
        st.session_state.library_notes.append(full_reply[:220])
        if st.session_state.speak_last:
            st.session_state.speak_last = False
            speak_text_in_browser(full_reply)

    if not messages:
        if st.button("Create an image or sticker", use_container_width=True):
            st.session_state.active_view = "images"
            st.rerun()
        if st.button("Write or edit", use_container_width=True):
            switch_to_chat(st.session_state.active_chat, "assistant", "Text ya topic bhejein — main likh dunga ya polish kar dunga.")

    if user_input := st.chat_input("Ask AB..."):
        if st.session_state.active_chat == "New Session" and not messages:
            short_title = user_input[:26].strip() or "Session 1"
            st.session_state.chats[short_title] = st.session_state.chats.pop("New Session")
            st.session_state.active_chat = short_title
        st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.chat_message("assistant"):
            full_reply = st.write_stream(stream_aaybee_brain(st.session_state.chats[st.session_state.active_chat]))
        st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
        st.session_state.library_notes.append(full_reply[:220])
