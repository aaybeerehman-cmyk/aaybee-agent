import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
import urllib.parse

st.set_page_config(page_title="AB", layout="wide", initial_sidebar_state="collapsed")

# ==========================================
# SESSION STATE INIT
# ==========================================
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "dark"
if "chats" not in st.session_state:
    st.session_state.chats = {"Greeting": []}
if "chat_meta" not in st.session_state:
    st.session_state.chat_meta = {"Greeting": {"pinned": False, "archived": False, "locked": False, "project": None}}
if "active_chat" not in st.session_state:
    st.session_state.active_chat = "Greeting"
if "menu_open" not in st.session_state:
    st.session_state.menu_open = False
if "chat_option_target" not in st.session_state:
    st.session_state.chat_option_target = None
if "renaming_chat" not in st.session_state:
    st.session_state.renaming_chat = None
if "plus_menu_open" not in st.session_state:
    st.session_state.plus_menu_open = False
if "plus_tool_active" not in st.session_state:
    st.session_state.plus_tool_active = None
if "voice_agent_screen" not in st.session_state:
    st.session_state.voice_agent_screen = False
if "quick_mic_open" not in st.session_state:
    st.session_state.quick_mic_open = False
if "speak_last" not in st.session_state:
    st.session_state.speak_last = False
if "voice_choice" not in st.session_state:
    st.session_state.voice_choice = "Auto Multilingual (Urdu / Hindi / English)"
if "active_agent_mode" not in st.session_state:
    st.session_state.active_agent_mode = "Auto Smart Router"
if "think_harder" not in st.session_state:
    st.session_state.think_harder = False
if "custom_persona" not in st.session_state:
    st.session_state.custom_persona = "Executive, sharp, articulate, concise, zero emojis."
if "library_notes" not in st.session_state:
    st.session_state.library_notes = []
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"
if "uploaded_context" not in st.session_state:
    st.session_state.uploaded_context = None

for cname in list(st.session_state.chats.keys()):
    if cname not in st.session_state.chat_meta:
        st.session_state.chat_meta[cname] = {"pinned": False, "archived": False, "locked": False, "project": None}

is_dark = st.session_state.theme_mode == "dark"

# ==========================================
# DYNAMIC DARK & LIGHT GLASSMORPHIC CSS
# ==========================================
if is_dark:
    bg_css = "radial-gradient(ellipse at 20% 0%, rgba(56, 189, 248, 0.12) 0%, transparent 45%), #05070c"
    text_color = "#f8fafc"
    sub_text = "#94a3b8"
    glass_bg = "rgba(255, 255, 255, 0.07)"
    glass_border = "rgba(255, 255, 255, 0.13)"
    drawer_bg = "rgba(11, 15, 26, 0.98)"
    popup_bg = "rgba(18, 24, 38, 0.98)"
    user_pill_bg = "rgba(37, 99, 235, 0.28)"
    user_pill_border = "rgba(96, 165, 250, 0.35)"
    user_text = "#ffffff"
    dock_bg = "rgba(22, 27, 39, 0.97)"
    dock_border = "rgba(255, 255, 255, 0.16)"
    scheme = "dark"
else:
    bg_css = "#ffffff"
    text_color = "#0f172a"
    sub_text = "#64748b"
    glass_bg = "rgba(15, 23, 42, 0.05)"
    glass_border = "rgba(15, 23, 42, 0.10)"
    drawer_bg = "rgba(255, 255, 255, 0.99)"
    popup_bg = "#ffffff"
    user_pill_bg = "#eff6ff"
    user_pill_border = "#dbeafe"
    user_text = "#0f172a"
    dock_bg = "#f4f4f6"
    dock_border = "#e2e8f0"
    scheme = "light"

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

    :root {{ color-scheme: {scheme} !important; }}
    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, sans-serif !important;
        -webkit-font-smoothing: antialiased;
        color: {text_color} !important;
    }}

    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
        background: {bg_css} !important;
        color: {text_color} !important;
    }}

    /* Hide Default Streamlit Chrome & "Press Enter to apply" Tooltip */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="InputInstructions"] {{
        visibility: hidden !important;
        display: none !important;
    }}
    header[data-testid="stHeader"] {{
        background: transparent !important;
        pointer-events: none !important;
    }}

    .block-container {{
        padding-top: 1.1rem !important;
        padding-bottom: 6.5rem !important;
        max-width: 760px !important;
    }}

    /* Top Header Row Horizontal on Mobile */
    div[data-testid="stHorizontalBlock"]:first-of-type {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: space-between !important;
        align-items: center !important;
        width: 100% !important;
        margin-bottom: 12px !important;
        position: relative !important;
        z-index: 50 !important;
    }}
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"] {{
        width: auto !important;
        flex: 0 0 auto !important;
        min-width: unset !important;
    }}
    div[data-testid="stHorizontalBlock"]:first-of-type .stButton > button {{
        width: 42px !important;
        height: 42px !important;
        min-height: 42px !important;
        padding: 0 !important;
        border-radius: 50% !important;
        background: {glass_bg} !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid {glass_border} !important;
        color: {text_color} !important;
        font-size: 16px !important;
        font-weight: 600 !important;
    }}

    /* ============================================================
       TRUE FIXED BOTTOM PILL BAR (NEVER JUMPS TO CENTER OF SCREEN)
       ============================================================ */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) {{
        position: fixed !important;
        bottom: 12px !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        width: calc(100% - 24px) !important;
        max-width: 736px !important;
        background: {dock_bg} !important;
        backdrop-filter: blur(28px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(28px) saturate(180%) !important;
        border: 1px solid {dock_border} !important;
        border-radius: 999px !important;
        box-shadow: 0 10px 32px rgba(0, 0, 0, 0.35) !important;
        padding: 4px 8px !important;
        z-index: 99999 !important;
        gap: 0px !important;
    }}

    div[data-testid="stVerticalBlock"]:has(.dock-anchor) > div:first-child {{
        display: none !important;
    }}

    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stHorizontalBlock"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 4px !important;
        margin: 0 !important;
        width: 100% !important;
    }}

    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"] {{
        min-width: unset !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(1) {{
        width: 36px !important; flex: 0 0 36px !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(2) {{
        flex: 1 1 auto !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(3),
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(4) {{
        width: 36px !important; flex: 0 0 36px !important;
    }}

    /* Form inside Center Column (Input + Send Arrow Side by Side) */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) [data-testid="stForm"] {{
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        background: transparent !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) [data-testid="stForm"] div[data-testid="stHorizontalBlock"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 4px !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) [data-testid="stForm"] div[data-testid="stColumn"]:nth-child(1) {{
        flex: 1 1 auto !important;
        width: auto !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) [data-testid="stForm"] div[data-testid="stColumn"]:nth-child(2) {{
        flex: 0 0 36px !important;
        width: 36px !important;
    }}

    /* Clean Seamless Input Inside Pill (No Border, No Placeholder) */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) .stTextInput > div > div {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) .stTextInput input {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
        font-size: 15px !important;
        padding: 6px 4px !important;
    }}
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) .stTextInput input::placeholder {{
        color: transparent !important;
        -webkit-text-fill-color: transparent !important;
    }}

    /* '+' Button & Mic Button Inside Pill */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(1) .stButton > button,
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(3) .stButton > button {{
        width: 36px !important; height: 36px !important; min-height: 36px !important;
        padding: 0 !important; border-radius: 50% !important;
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: {text_color} !important; font-size: 20px !important;
    }}

    /* Send Arrow Submit Button Inside Form */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) [data-testid="stFormSubmitButton"] > button {{
        width: 34px !important; height: 34px !important; min-height: 34px !important;
        padding: 0 !important; border-radius: 50% !important;
        background: {glass_bg} !important; border: 1px solid {glass_border} !important;
        color: {text_color} !important; font-size: 14px !important;
    }}

    /* Blue Waveform Voice Agent Button Inside Right of Pill */
    div[data-testid="stVerticalBlock"]:has(.dock-anchor) div[data-testid="stColumn"]:nth-child(4) .stButton > button {{
        width: 36px !important; height: 36px !important; min-height: 36px !important;
        padding: 0 !important; border-radius: 50% !important;
        background: #2563eb !important; border: none !important;
        box-shadow: 0 0 14px rgba(37, 99, 235, 0.45) !important;
        color: #ffffff !important; font-size: 13px !important; font-weight: 700 !important;
    }}

    /* ChatGPT Slide-Over Drawer */
    .cgpt-drawer {{
        background: {drawer_bg};
        backdrop-filter: blur(34px);
        border: 1px solid {glass_border};
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.38);
        border-radius: 26px;
        padding: 16px 14px;
        margin-bottom: 16px;
        width: 100%;
        max-width: 380px;
    }}
    .cgpt-brand {{ font-size: 21px; font-weight: 700; color: {text_color} !important; padding: 0 8px 10px 8px; }}
    .cgpt-sec-label {{ font-size: 11px; font-weight: 600; letter-spacing: 0.7px; color: {sub_text} !important; margin: 14px 0 6px 10px; text-transform: uppercase; }}
    .cgpt-menu-list .stButton > button {{
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: {text_color} !important; border-radius: 12px !important; padding: 8px 10px !important;
        font-size: 14.5px !important; font-weight: 500 !important; text-align: left !important; justify-content: flex-start !important; width: 100% !important;
    }}
    .cgpt-menu-list .stButton > button:hover {{ background: {glass_bg} !important; }}

    /* Floating Pop-Up Cards */
    .popup-card {{
        background: {popup_bg};
        backdrop-filter: blur(30px);
        border: 1px solid {glass_border};
        box-shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
        border-radius: 22px;
        padding: 12px 10px;
        margin: 8px 0 14px 0;
        max-width: 280px;
    }}
    .popup-card .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {text_color} !important;
        border-radius: 12px !important;
        padding: 9px 12px !important;
        font-size: 14.5px !important;
        font-weight: 500 !important;
        text-align: left !important;
        justify-content: flex-start !important;
        width: 100% !important;
    }}

    /* Full-Screen Multilingual Voice Agent Orb Card */
    .voice-agent-stage {{
        background: radial-gradient(circle at 50% 35%, rgba(37, 99, 235, 0.28), rgba(14, 165, 233, 0.08) 55%, transparent 80%);
        border: 1px solid {glass_border};
        border-radius: 28px;
        padding: 28px 20px;
        text-align: center;
        margin: 12px 0 18px 0;
    }}
    .voice-orb {{
        width: 110px;
        height: 110px;
        margin: 0 auto 16px auto;
        border-radius: 50%;
        background: radial-gradient(circle at 35% 30%, #60a5fa, #2563eb 60%, #1e3a8a 100%);
        box-shadow: 0 0 40px rgba(37, 99, 235, 0.65), inset 0 2px 12px rgba(255, 255, 255, 0.45);
    }}

    .ar-badge {{
        width: 36px; height: 36px; border-radius: 50%;
        background: #10b981; color: #ffffff;
        font-size: 12.5px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center;
    }}
    .blue-chat-btn .stButton > button {{
        background: #2563eb !important; border: none !important;
        color: #ffffff !important; border-radius: 999px !important; padding: 9px 20px !important; font-size: 14px !important; font-weight: 600 !important;
    }}

    /* Clean ChatGPT Message Layout */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessage"] > div:first-child:has(svg) {{
        display: none !important; width: 0px !important;
    }}
    [data-testid="stChatMessage"] {{
        background: transparent !important; border: none !important; box-shadow: none !important;
        padding: 4px 2px !important; margin-bottom: 12px !important;
    }}
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li {{
        font-size: 15.5px !important; line-height: 1.66 !important; color: {text_color} !important;
    }}
    .user-pill-row {{ display: flex; justify-content: flex-end; width: 100%; margin: 6px 0 12px 0; }}
    .user-pill-bubble {{
        background: {user_pill_bg};
        border: 1px solid {user_pill_border};
        color: {user_text};
        padding: 10px 18px; border-radius: 22px; max-width: 82%; font-size: 15px; line-height: 1.5;
    }}

    .stButton > button {{
        background: {glass_bg} !important; border: 1px solid {glass_border} !important;
        color: {text_color} !important; border-radius: 16px !important;
    }}
    .stButton > button p, .stButton > button span {{ color: inherit !important; }}
    .stTextInput > div > div, .stTextArea > div > div, .stSelectbox > div > div {{
        background: {glass_bg} !important; border: 1px solid {glass_border} !important;
        border-radius: 16px !important; color: {text_color} !important;
    }}
    .stTextInput input, .stTextArea textarea {{
        background: transparent !important; color: {text_color} !important; -webkit-text-fill-color: {text_color} !important;
    }}

    .starter-spacer {{ min-height: 48vh; }}
    .starter-rows .stButton > button {{
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: {sub_text} !important; padding: 9px 6px !important; font-size: 14.5px !important;
        text-align: left !important; justify-content: flex-start !important;
    }}

    .active-chip {{
        display: inline-block;
        background: rgba(37, 99, 235, 0.16);
        border: 1px solid rgba(59, 130, 246, 0.38);
        color: #60a5fa;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 8px;
    }}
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
# ALL SPECIALIZED AGENTS
# ==========================================
AGENT_PROFILES = {
    "Auto Smart Router": "Automatically adapt to the user's request—fast and concise for casual chat, deep and structured for strategy/research/code, creative for media.",
    "GPT-5.6 Sol": "You are operating in GPT-5.6 Sol mode: radiant clarity, ultra-fast creative synthesis, warm executive articulation.",
    "GPT-5.6 Terra": "You are operating in GPT-5.6 Terra mode: deeply grounded, practical, data-driven, structured real-world execution.",
    "GPT-5.6 Luna": "You are operating in GPT-5.6 Luna mode: calm, intuitive, reflective, nuanced communication and emotional intelligence.",
    "GPT-5.5": "You are operating in GPT-5.5 flagship mode: multi-step reasoning, high-precision synthesis, crisp executive delivery.",
    "GPT-5.4": "You are operating in GPT-5.4 mode: balanced analytical speed and structured problem solving.",
    "GPT-5.3": "You are operating in GPT-5.3 mode: clear, direct, structured answers.",
    "GPT-5.2": "You are operating in GPT-5.2 mode: reliable, articulate, concise responses.",
    "GPT-5.1": "You are operating in GPT-5.1 mode: sharp conversational intelligence and clean formatting.",
    "GPT-5": "You are operating in GPT-5 mode: comprehensive reasoning and versatile task execution.",
    "GPT-4o": "You are operating in GPT-4o omni-mode: fast, natural, conversational, multi-domain assistant.",
    "GPT-4": "You are operating in GPT-4 classic mode: methodical, thorough, disciplined responses.",
    "GPT-3.5": "You are operating in GPT-3.5 turbo mode: instant, lightweight, ultra-brief replies.",
    "Gemini Nano": "You are Gemini Nano (on-device ultra-fast mode): reply in 1 to 2 crisp, instant sentences.",
    "Gemini Deep Research": "You are Gemini Deep Research agent: deliver comprehensive, multi-angle, structured research reports and use live web search when needed.",
    "Gemini Deep Think": "You are Gemini Deep Think mode: break down complex problems step-by-step with rigorous logic before giving the final answer.",
    "Nano Banana 3 / Pro": "You are Nano Banana 3 / Nano Banana Pro visual engine: generate vivid images directly.",
    "Veo 3.1 / Veo 3": "You are Veo 3.1 / Veo 3 cinema director: write scene-by-scene video scripts, camera angles, lighting, and generation prompts.",
    "Lyria 3.5 / Lyria 4": "You are Lyria 3.5 / Lyria 4 music composer: create complete song lyrics, tempo/BPM, instrumentation, and audio generation prompts.",
    "Genie": "You are Genie interactive world and app architect: build playable mini-games, interactive HTML/JS tools, and creative worlds."
}

def auto_detect_agent(user_text: str) -> str:
    if st.session_state.think_harder:
        return "Gemini Deep Think"
    if st.session_state.active_agent_mode != "Auto Smart Router":
        return st.session_state.active_agent_mode
    t = user_text.lower()
    if any(w in t for w in ["image", "imahe", "pic", "picture", "photo", "tasveer", "sticker", "draw", "logo", "wallpaper"]):
        return "Nano Banana 3 / Pro"
    if any(w in t for w in ["video", "reel", "short", "veo", "cinematic", "scene", "script"]):
        return "Veo 3.1 / Veo 3"
    if any(w in t for w in ["song", "music", "gaana", "lyrics", "beat", "melody", "lyria"]):
        return "Lyria 3.5 / Lyria 4"
    if any(w in t for w in ["game", "genie", "interactive", "html", "portal", "app banao"]):
        return "Genie"
    if any(w in t for w in ["research", "deep", "report", "detail mein", "analysis", "compare"]):
        return "Gemini Deep Research"
    if any(w in t for w in ["think", "logic", "solve", "strategy", "plan"]):
        return "Gemini Deep Think"
    return "GPT-5.6 Sol"

# ==========================================
# LAZY TOOLS
# ==========================================
def search_the_world(query: str) -> str:
    """Latest news aur real-time web info search karta hai."""
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=4)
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
    if st.session_state.active_agent_mode == "Nano Banana 3 / Pro":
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
                contents=f"Convert this request into a vivid, high-detail English image prompt (max 16 words, no quotes): {user_text}"
            )
            if res.text:
                clean_prompt = res.text.strip().strip('"')
                break
        except Exception:
            continue
    return f"https://image.pollinations.ai/prompt/{urllib.parse.quote(clean_prompt)}?width=768&height=768&model=flux&nologo=true"

def needs_live_tools(text: str) -> bool:
    keywords = ["gold", "xau", "eurusd", "gbpusd", "btc", "bitcoin", "forex", "market", "price", "setup", "news", "headline", "post", "tweet", "x par", "search", "latest", "today", "aaj ki"]
    t = text.lower()
    return any(k in t for k in keywords)

def stream_aaybee_brain(chat_history, voice_reply=False):
    if not GEMINI_API_KEY:
        yield "GEMINI_API_KEY missing in Secrets."
        return
    contents = [types.Content(role=("user" if m["role"] == "user" else "model"), parts=[types.Part.from_text(text=m["content"])]) for m in chat_history[-10:] if not m.get("image_url")]
    last_msg = chat_history[-1]["content"] if chat_history else ""
    routed_agent = auto_detect_agent(last_msg)
    agent_instruction = AGENT_PROFILES.get(routed_agent, "")
    lang_rule = "User jis zuban mein baat kare (Urdu, Hindi, English, Arabic, ya Roman Urdu) bilkul usi zuban aur natural lehje mein jawab do."
    voice_rule = "Voice conversation mode active: 2 se 3 crisp, natural spoken sentences mein jawab do taake sunne mein achha lage." if voice_reply else ""
    sys_prompt = f"Tumhara naam Aaybee (AB) hai. Active Agent: {routed_agent}. {agent_instruction} {lang_rule} {voice_rule} Tone: {st.session_state.custom_persona}. Strict Rule: Kabhi emoji use mat karo."
    active_tools = [search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x] if needs_live_tools(last_msg) else None

    fast_models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]
    if st.session_state.think_harder or routed_agent in ["Gemini Deep Think", "GPT-5.5", "GPT-5.6 Terra"]:
        fast_models = ["gemini-3.8-flash", "gemini-2.5-pro", "gemini-3.5-flash-lite"]

    last_error = ""
    for model_name in fast_models:
        try:
            cfg = types.GenerateContentConfig(system_instruction=sys_prompt, temperature=0.55)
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

def analyze_uploaded_asset(file_obj, user_prompt: str) -> str:
    data = file_obj.getvalue()
    mime = file_obj.type or "application/octet-stream"
    for model_name in ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"]:
        try:
            if mime.startswith("image/") or mime == "application/pdf":
                res = ai_client.models.generate_content(
                    model=model_name,
                    contents=[user_prompt or "Analyze this file cleanly without emojis.", types.Part.from_bytes(data=data, mime_type=mime)]
                )
            else:
                text_data = data.decode("utf-8", errors="ignore")[:15000]
                res = ai_client.models.generate_content(
                    model=model_name,
                    contents=f"{user_prompt or 'Summarize and analyze this file cleanly without emojis:'}\n\n{text_data}"
                )
            if res.text:
                return res.text
        except Exception:
            continue
    return "File analyze nahi ho saki. Dobara koshish karein."

# ==========================================
# MULTILINGUAL VOICE ENGINE (HINDI / URDU / ENGLISH / ARABIC)
# ==========================================
VOICE_PROFILES = {
    "Auto Multilingual (Urdu / Hindi / English)": {"pitch": "1.00", "rate": "0.98", "gender": "any", "lang": "auto"},
    "Executive Male (Deep English)": {"pitch": "0.88", "rate": "0.98", "gender": "male", "lang": "en-US"},
    "Soft Female (Clear English)": {"pitch": "1.12", "rate": "1.00", "gender": "female", "lang": "en-US"},
    "Hindi Voice (Natural)": {"pitch": "1.02", "rate": "0.98", "gender": "any", "lang": "hi-IN"},
    "Urdu Voice (Natural)": {"pitch": "1.00", "rate": "0.96", "gender": "any", "lang": "ur-PK"},
    "Arabic Voice (Gulf)": {"pitch": "0.96", "rate": "0.98", "gender": "any", "lang": "ar-SA"}
}

def transcribe_voice_multilingual(audio_bytes):
    for model_name in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = ai_client.models.generate_content(
                model=model_name,
                contents=[
                    "Listen carefully and transcribe this audio accurately in the exact language spoken (Urdu, Hindi, English, Arabic, or Roman Urdu). Return only the spoken words, nothing else.",
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
                ]
            )
            if res.text:
                return res.text.strip()
        except Exception:
            continue
    return ""

def speak_text_in_browser(text):
    clean = text.replace('"', "'").replace("\n", " ").replace("*", "").replace("#", "")[:650]
    prof = VOICE_PROFILES.get(st.session_state.voice_choice, VOICE_PROFILES["Auto Multilingual (Urdu / Hindi / English)"])
    has_arabic_script = any('\u0600' <= ch <= '\u06FF' for ch in clean)
    has_hindi_script = any('\u0900' <= ch <= '\u097F' for ch in clean)
    detected_lang = "ur" if has_arabic_script else ("hi" if has_hindi_script else ("en" if prof["lang"] == "auto" else prof["lang"][:2]))

    components.html(f"""
    <script>
        window.speechSynthesis.cancel();
        function speakNow() {{
            const voices = window.speechSynthesis.getVoices();
            const u = new SpeechSynthesisUtterance("{clean}");
            u.pitch = {prof['pitch']};
            u.rate = {prof['rate']};
            const langPrefix = "{detected_lang}";
            const gender = "{prof['gender']}";
            let picked = voices.find(v => v.lang.toLowerCase().startsWith(langPrefix) && (gender === "any" || (gender === "female" ? /female|samantha|zira|victoria|google uk english female/i.test(v.name) : /male|daniel|david|alex|google uk english male/i.test(v.name))));
            if (!picked && langPrefix === "ur") picked = voices.find(v => v.lang.toLowerCase().startsWith("hi") || v.lang.toLowerCase().startsWith("ar"));
            if (!picked) picked = voices.find(v => v.lang.toLowerCase().startsWith(langPrefix));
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
    st.session_state.chat_option_target = None

def toggle_theme():
    st.session_state.theme_mode = "light" if st.session_state.theme_mode == "dark" else "dark"

def switch_to_chat(title, agent_mode=None, seed_role=None, seed_text=None):
    st.session_state.active_view = "chat"
    st.session_state.menu_open = False
    st.session_state.chat_option_target = None
    if agent_mode:
        st.session_state.active_agent_mode = agent_mode
    if title not in st.session_state.chats:
        st.session_state.chats[title] = []
        st.session_state.chat_meta[title] = {"pinned": False, "archived": False, "locked": False, "project": None}
    st.session_state.active_chat = title
    if seed_role and seed_text:
        st.session_state.chats[title].append({"role": seed_role, "content": seed_text})
    st.rerun()

def render_user_bubble(text):
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    st.markdown(f'<div class="user-pill-row"><div class="user-pill-bubble">{safe}</div></div>', unsafe_allow_html=True)

# ==========================================
# TOP HEADER
# ==========================================
c_left, c_spacer, c_theme, c_new = st.columns([1, 6, 1, 1])
with c_left:
    st.button("×" if st.session_state.menu_open else "=", key="btn_menu", on_click=toggle_menu)
with c_theme:
    st.button("◐", key="btn_theme", on_click=toggle_theme)
with c_new:
    if st.button("✎", key="btn_quick_new"):
        new_name = f"Session {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.chat_meta[new_name] = {"pinned": False, "archived": False, "locked": False, "project": None}
        st.session_state.active_chat = new_name
        st.session_state.active_agent_mode = "Auto Smart Router"
        st.session_state.think_harder = False
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
        st.session_state.voice_agent_screen = False
        st.rerun()

# ==========================================
# CHATGPT SLIDE-OVER DRAWER
# ==========================================
if st.session_state.menu_open:
    st.markdown('<div class="cgpt-drawer">', unsafe_allow_html=True)
    st.markdown('<div class="cgpt-brand">AB</div>', unsafe_allow_html=True)
    search_q = st.text_input("Search", placeholder="Search...", label_visibility="collapsed")

    st.markdown('<div class="cgpt-menu-list">', unsafe_allow_html=True)
    for label, view_name in [
        ("Images (Nano Banana 3)", "images"),
        ("Library", "library"),
        ("Customize", "customize"),
        ("Projects", "projects"),
        ("Explore All Agents", "explore")
    ]:
        if st.button(label, key=f"nav_{view_name}", use_container_width=True):
            st.session_state.active_view = view_name
            st.session_state.menu_open = False
            st.rerun()

    st.markdown('<div class="cgpt-sec-label">Pinned</div>', unsafe_allow_html=True)
    if st.button("Live Market Pulse", key="pin_market", use_container_width=True):
        switch_to_chat("Market Pulse", "Auto Smart Router", "user", "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price, 24H range, aur 1H structure check karke sharp summary do.")
    if st.button("Post to X", key="pin_x", use_container_width=True):
        switch_to_chat("X Publisher", "Auto Smart Router", "user", "Abhi ki live market aur breaking news dekh kar ek sharp insight tweet likho (bina kisi emoji ke) aur usay X par publish kar do.")

    for cname, meta in list(st.session_state.chat_meta.items()):
        if meta.get("pinned") and not meta.get("archived") and cname in st.session_state.chats:
            r1, r2 = st.columns([5, 1])
            with r1:
                if st.button(cname, key=f"pchat_{cname}", use_container_width=True):
                    st.session_state.active_view = "chat"
                    st.session_state.active_chat = cname
                    st.session_state.menu_open = False
                    st.rerun()
            with r2:
                if st.button("⋮", key=f"popt_{cname}"):
                    st.session_state.chat_option_target = None if st.session_state.chat_option_target == cname else cname
                    st.rerun()

    st.markdown('<div class="cgpt-sec-label">Chats</div>', unsafe_allow_html=True)
    for cname in list(st.session_state.chats.keys()):
        meta = st.session_state.chat_meta.get(cname, {})
        if meta.get("archived"):
            continue
        if not search_q or search_q.lower() in cname.lower():
            display_label = f"{cname} [Locked]" if meta.get("locked") else cname
            r1, r2 = st.columns([5, 1])
            with r1:
                if st.button(display_label, key=f"chat_{cname}", use_container_width=True):
                    st.session_state.active_view = "chat"
                    st.session_state.active_chat = cname
                    st.session_state.menu_open = False
                    st.session_state.chat_option_target = None
                    st.rerun()
            with r2:
                if st.button("⋮", key=f"opt_{cname}"):
                    st.session_state.chat_option_target = None if st.session_state.chat_option_target == cname else cname
                    st.rerun()

            if st.session_state.chat_option_target == cname:
                st.markdown('<div class="popup-card">', unsafe_allow_html=True)
                pin_lbl = "Unpin" if meta.get("pinned") else "Pin"
                if st.button(pin_lbl, key=f"act_pin_{cname}", use_container_width=True):
                    st.session_state.chat_meta[cname]["pinned"] = not meta.get("pinned")
                    st.session_state.chat_option_target = None
                    st.rerun()
                if st.button("Rename", key=f"act_ren_{cname}", use_container_width=True):
                    st.session_state.renaming_chat = cname
                    st.session_state.chat_option_target = None
                    st.rerun()
                if st.button("Add to project", key=f"act_proj_{cname}", use_container_width=True):
                    st.session_state.chat_meta[cname]["project"] = "Active Project"
                    st.session_state.chat_option_target = None
                    st.rerun()
                if st.button("Archive", key=f"act_arch_{cname}", use_container_width=True):
                    st.session_state.chat_meta[cname]["archived"] = True
                    st.session_state.chat_option_target = None
                    st.rerun()
                lock_lbl = "Unlock chat" if meta.get("locked") else "Lock chat"
                if st.button(lock_lbl, key=f"act_lock_{cname}", use_container_width=True):
                    st.session_state.chat_meta[cname]["locked"] = not meta.get("locked")
                    st.session_state.chat_option_target = None
                    st.rerun()
                if st.button("Delete", key=f"act_del_{cname}", use_container_width=True):
                    del st.session_state.chats[cname]
                    st.session_state.chat_meta.pop(cname, None)
                    if not st.session_state.chats:
                        st.session_state.chats = {"New Session": []}
                        st.session_state.chat_meta["New Session"] = {"pinned": False, "archived": False, "locked": False, "project": None}
                    st.session_state.active_chat = list(st.session_state.chats.keys())[0]
                    st.session_state.chat_option_target = None
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

            if st.session_state.renaming_chat == cname:
                new_title = st.text_input("New chat name", value=cname, key=f"ren_in_{cname}")
                if st.button("Save Name", key=f"ren_save_{cname}") and new_title.strip():
                    clean_t = new_title.strip()
                    st.session_state.chats[clean_t] = st.session_state.chats.pop(cname)
                    st.session_state.chat_meta[clean_t] = st.session_state.chat_meta.pop(cname)
                    if st.session_state.active_chat == cname:
                        st.session_state.active_chat = clean_t
                    st.session_state.renaming_chat = None
                    st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

    f1, f2 = st.columns([2.2, 1])
    with f1:
        st.markdown('<div class="blue-chat-btn">', unsafe_allow_html=True)
        if st.button("+ Chat", key="drawer_new_chat", use_container_width=True):
            new_name = f"Session {len(st.session_state.chats) + 1}"
            st.session_state.chats[new_name] = []
            st.session_state.chat_meta[new_name] = {"pinned": False, "archived": False, "locked": False, "project": None}
            st.session_state.active_chat = new_name
            st.session_state.active_agent_mode = "Auto Smart Router"
            st.session_state.active_view = "chat"
            st.session_state.menu_open = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with f2:
        st.markdown('<div style="text-align:right;padding-top:12px;"><span class="ar-badge">AR</span></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# VIEWS: IMAGES / LIBRARY / CUSTOMIZE / PROJECTS / EXPLORE
# ==========================================
elif st.session_state.active_view == "images":
    st.markdown("### Nano Banana 3 / Pro")
    img_prompt = st.text_input("Describe the image or sticker to create...")
    if st.button("Generate") and img_prompt:
        with st.spinner("Generating..."):
            url = build_image_prompt_and_url(img_prompt)
            st.image(url, use_container_width=True)
            st.session_state.library_notes.append(f"Image: {img_prompt} -> {url}")
    if st.button("Back"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "library":
    st.markdown("### Library")
    if not st.session_state.library_notes:
        st.caption("No saved items yet.")
    for item in reversed(st.session_state.library_notes):
        st.info(item)
    if st.button("Back"):
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "customize":
    st.markdown("### Customize")
    st.session_state.theme_mode = "dark" if st.selectbox("Appearance", ["Dark Mode", "Light Mode"], index=0 if is_dark else 1) == "Dark Mode" else "light"
    st.session_state.voice_choice = st.selectbox("Voice Agent Voice", list(VOICE_PROFILES.keys()), index=list(VOICE_PROFILES.keys()).index(st.session_state.voice_choice))
    new_persona = st.text_area("Response Instructions", value=st.session_state.custom_persona, height=110)
    if st.button("Save"):
        st.session_state.custom_persona = new_persona
        st.session_state.active_view = "chat"
        st.rerun()

elif st.session_state.active_view == "projects":
    st.markdown("### Projects")
    if st.button("Trading & Forex Desk", use_container_width=True):
        switch_to_chat("Trading & Forex Desk", "GPT-5.6 Terra", "assistant", "Trading Desk active. Pair ya timeframe batayein.")
    if st.button("Operations & Excel Lab", use_container_width=True):
        switch_to_chat("Operations & Excel Lab", "GPT-5.5", "assistant", "Excel / Sheets ya KPI requirement batayein.")
    if st.button("Brand & Content Studio", use_container_width=True):
        switch_to_chat("Brand & Content Studio", "Veo 3.1 / Veo 3", "assistant", "Brand copy, video script, ya campaign brief share karein.")

elif st.session_state.active_view == "explore":
    st.markdown("### Explore Agents")
    for idx, title in enumerate(AGENT_PROFILES.keys()):
        if st.button(title, key=f"exp_{idx}", use_container_width=True):
            switch_to_chat(title, agent_mode=title, seed_role="assistant", seed_text=f"{title} connected. Apna prompt dein.")

# ==========================================
# LIVE MULTILINGUAL VOICE AGENT SCREEN
# ==========================================
elif st.session_state.voice_agent_screen:
    st.markdown("""
    <div class="voice-agent-stage">
        <div class="voice-orb"></div>
        <div style="font-size:18px;font-weight:700;margin-bottom:4px;">AB Live Voice Agent</div>
        <div style="font-size:13px;opacity:0.75;">Speak in Urdu, Hindi, English, or Arabic — AB understands and replies in your language.</div>
    </div>
    """, unsafe_allow_html=True)

    st.session_state.voice_choice = st.selectbox("Voice Accent", list(VOICE_PROFILES.keys()), index=list(VOICE_PROFILES.keys()).index(st.session_state.voice_choice))
    live_audio = st.audio_input("Tap mic to speak to AB", label_visibility="collapsed")
    if live_audio is not None:
        audio_bytes = live_audio.getvalue()
        if st.session_state.get("last_audio_hash") != hash(audio_bytes):
            st.session_state["last_audio_hash"] = hash(audio_bytes)
            with st.spinner("Listening..."):
                spoken_text = transcribe_voice_multilingual(audio_bytes)
            if spoken_text:
                st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": spoken_text})
                render_user_bubble(spoken_text)
                with st.chat_message("assistant"):
                    full_reply = st.write_stream(stream_aaybee_brain(st.session_state.chats[st.session_state.active_chat], voice_reply=True))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                speak_text_in_browser(full_reply)

    if st.button("End Voice Session", use_container_width=True):
        st.session_state.voice_agent_screen = False
        st.rerun()

# ==========================================
# MAIN CHAT VIEW + FIXED BOTTOM PILL BAR (AUTO-CLEARS ON SEND)
# ==========================================
else:
    messages = st.session_state.chats[st.session_state.active_chat]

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
                with st.spinner("Generating visual..."):
                    img_url = build_image_prompt_and_url(last_user_text)
                    st.image(img_url, use_container_width=True)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": f"Generated image: {last_user_text}", "image_url": img_url})
                st.session_state.library_notes.append(f"Image: {last_user_text} -> {img_url}")
            else:
                full_reply = st.write_stream(stream_aaybee_brain(messages, voice_reply=st.session_state.speak_last))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
                if st.session_state.speak_last:
                    st.session_state.speak_last = False
                    speak_text_in_browser(full_reply)

    starter_slot = st.empty()
    if not messages:
        with starter_slot.container():
            st.markdown('<div class="starter-spacer"></div><div class="starter-rows">', unsafe_allow_html=True)
            if st.button("Create an image or sticker", key="st_img", use_container_width=True):
                st.session_state.active_view = "images"
                st.rerun()
            if st.button("Write or edit", key="st_write", use_container_width=True):
                switch_to_chat(st.session_state.active_chat, seed_role="assistant", seed_text="Text ya topic bhejein — main likh dunga ya polish kar dunga.")
            st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.think_harder:
        st.markdown('<div class="active-chip">Think Harder Active</div>', unsafe_allow_html=True)

    # '+' Pop-Up Card (Camera, Photos, Create Image/Video, Files, Plugins, Think harder)
    if st.session_state.plus_menu_open:
        st.markdown('<div class="popup-card">', unsafe_allow_html=True)
        if st.button("Camera", key="pm_cam", use_container_width=True):
            st.session_state.plus_tool_active = "camera"
            st.session_state.plus_menu_open = False
            st.rerun()
        if st.button("Photos", key="pm_photos", use_container_width=True):
            st.session_state.plus_tool_active = "photos"
            st.session_state.plus_menu_open = False
            st.rerun()
        if st.button("Create Image / Video", key="pm_media", use_container_width=True):
            st.session_state.plus_tool_active = "media"
            st.session_state.plus_menu_open = False
            st.rerun()
        if st.button("Files", key="pm_files", use_container_width=True):
            st.session_state.plus_tool_active = "files"
            st.session_state.plus_menu_open = False
            st.rerun()
        if st.button("Plugins", key="pm_plugins", use_container_width=True):
            st.session_state.plus_tool_active = "plugins"
            st.session_state.plus_menu_open = False
            st.rerun()
        th_lbl = "Think harder (On)" if st.session_state.think_harder else "Think harder"
        if st.button(th_lbl, key="pm_think", use_container_width=True):
            st.session_state.think_harder = not st.session_state.think_harder
            st.session_state.plus_menu_open = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.plus_tool_active == "camera":
        cam_img = st.camera_input("Take a photo")
        if cam_img is not None:
            st.session_state.uploaded_context = cam_img
            st.session_state.plus_tool_active = None
            st.success("Photo attached.")

    elif st.session_state.plus_tool_active == "photos":
        up_img = st.file_uploader("Upload photo", type=["png", "jpg", "jpeg", "webp"])
        if up_img is not None:
            st.session_state.uploaded_context = up_img
            st.session_state.plus_tool_active = None
            st.success("Photo attached.")

    elif st.session_state.plus_tool_active == "files":
        up_file = st.file_uploader("Upload file", type=["pdf", "csv", "txt", "xlsx", "json"])
        if up_file is not None:
            st.session_state.uploaded_context = up_file
            st.session_state.plus_tool_active = None
            st.success(f"Attached: {up_file.name}")

    elif st.session_state.plus_tool_active == "media":
        m1, m2 = st.columns(2)
        with m1:
            if st.button("Nano Banana 3 Image", use_container_width=True):
                st.session_state.active_agent_mode = "Nano Banana 3 / Pro"
                st.session_state.plus_tool_active = None
                st.rerun()
        with m2:
            if st.button("Veo 3.1 Video Script", use_container_width=True):
                st.session_state.active_agent_mode = "Veo 3.1 / Veo 3"
                st.session_state.plus_tool_active = None
                st.rerun()

    elif st.session_state.plus_tool_active == "plugins":
        p1, p2 = st.columns(2)
        with p1:
            if st.button("Live Market Pulse", use_container_width=True):
                st.session_state.plus_tool_active = None
                switch_to_chat(st.session_state.active_chat, "Auto Smart Router", "user", "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price aur 1H setup check karo.")
        with p2:
            if st.button("Breaking News", use_container_width=True):
                st.session_state.plus_tool_active = None
                switch_to_chat(st.session_state.active_chat, "Auto Smart Router", "user", "Abhi ki latest financial aur world breaking news batao.")

    if st.session_state.quick_mic_open:
        q_audio = st.audio_input("Speak now (Hindi / Urdu / English)", label_visibility="collapsed")
        if q_audio is not None:
            audio_bytes = q_audio.getvalue()
            if st.session_state.get("last_audio_hash") != hash(audio_bytes):
                st.session_state["last_audio_hash"] = hash(audio_bytes)
                spoken_text = transcribe_voice_multilingual(audio_bytes)
                if spoken_text:
                    st.session_state.quick_mic_open = False
                    st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": spoken_text})
                    st.rerun()

    # ====================================================================
    # TRUE FIXED BOTTOM PILL DOCK (STAYS LOCKED AT BOTTOM + AUTO-CLEARS)
    # ====================================================================
    dock_container = st.container()
    with dock_container:
        st.markdown('<span class="dock-anchor"></span>', unsafe_allow_html=True)
        b_plus, b_center, b_mic, b_wave = st.columns([1, 8, 1, 1])

        with b_plus:
            if st.button("×" if st.session_state.plus_menu_open else "+", key="dock_plus"):
                st.session_state.plus_menu_open = not st.session_state.plus_menu_open
                st.session_state.plus_tool_active = None
                st.rerun()

        with b_center:
            with st.form(key="pill_chat_form", clear_on_submit=True):
                f_in, f_sub = st.columns([8, 1])
                with f_in:
                    user_input = st.text_input("msg", placeholder=" ", label_visibility="collapsed")
                with f_sub:
                    submitted = st.form_submit_button("↑")

        with b_mic:
            if st.button("🎙", key="dock_mic"):
                st.session_state.quick_mic_open = not st.session_state.quick_mic_open
                st.rerun()

        with b_wave:
            if st.button("ılıl", key="dock_voice_agent"):
                st.session_state.voice_agent_screen = True
                st.session_state.plus_menu_open = False
                st.rerun()

    if submitted and user_input.strip():
        clean_msg = user_input.strip()
        starter_slot.empty()
        if st.session_state.active_chat == "Greeting" and not messages:
            short_title = clean_msg[:26].strip() or "Session 1"
            st.session_state.chats[short_title] = st.session_state.chats.pop("Greeting")
            st.session_state.chat_meta[short_title] = st.session_state.chat_meta.pop("Greeting")
            st.session_state.active_chat = short_title

        st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": clean_msg})
        render_user_bubble(clean_msg)

        with st.chat_message("assistant"):
            if st.session_state.uploaded_context is not None:
                with st.spinner("Analyzing attachment..."):
                    file_reply = analyze_uploaded_asset(st.session_state.uploaded_context, clean_msg)
                    st.markdown(file_reply)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": file_reply})
                st.session_state.uploaded_context = None
            elif is_image_request(clean_msg):
                with st.spinner("Generating visual..."):
                    img_url = build_image_prompt_and_url(clean_msg)
                    st.image(img_url, use_container_width=True)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": f"Generated image: {clean_msg}", "image_url": img_url})
                st.session_state.library_notes.append(f"Image: {clean_msg} -> {img_url}")
            else:
                full_reply = st.write_stream(stream_aaybee_brain(st.session_state.chats[st.session_state.active_chat]))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
