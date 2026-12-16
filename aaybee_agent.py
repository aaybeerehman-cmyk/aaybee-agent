import streamlit as st
import feedparser
import yfinance as yf
import tweepy
from duckduckgo_search import DDGS
from google import genai
from google.genai import types

# ==========================================
# 1. PAGE CONFIG & ULTRA-GLASSMORPHIC UI
# ==========================================
st.set_page_config(page_title="AAYBEE (AB)", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@300;400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
    }

    /* Deep Obsidian Ambient Glass Canvas */
    .stApp {
        background:
            radial-gradient(ellipse at 20% 0%, rgba(56, 189, 248, 0.16) 0%, transparent 45%),
            radial-gradient(ellipse at 85% 20%, rgba(168, 85, 247, 0.12) 0%, transparent 45%),
            radial-gradient(ellipse at 50% 100%, rgba(14, 165, 233, 0.10) 0%, transparent 50%),
            #04070d;
        color: #f8fafc;
    }

    /* Hide Default Chrome */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
        visibility: hidden !important;
        display: none !important;
    }
    header {
        background: transparent !important;
    }

    /* Top Frosted Glass Header */
    .glass-header {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.07) 0%, rgba(255, 255, 255, 0.02) 100%);
        backdrop-filter: blur(28px) saturate(180%);
        -webkit-backdrop-filter: blur(28px) saturate(180%);
        border: 1px solid rgba(255, 255, 255, 0.12);
        box-shadow:
            0 12px 40px rgba(0, 0, 0, 0.45),
            inset 0 1px 0 rgba(255, 255, 255, 0.22);
        border-radius: 22px;
        padding: 20px 26px;
        margin-bottom: 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .brand-title {
        font-size: 21px;
        font-weight: 700;
        letter-spacing: 2.2px;
        background: linear-gradient(90deg, #ffffff 0%, #bae6fd 60%, #7dd3fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }

    .brand-sub {
        font-size: 12px;
        font-weight: 400;
        letter-spacing: 0.6px;
        color: #94a3b8;
        margin-top: 4px;
    }

    .status-pill {
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1.2px;
        color: #bae6fd;
        background: rgba(56, 189, 248, 0.10);
        border: 1px solid rgba(56, 189, 248, 0.28);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.15);
        padding: 6px 14px;
        border-radius: 999px;
        text-transform: uppercase;
    }

    /* Frosted Glass Chat Messages */
    [data-testid="stChatMessage"] {
        background: linear-gradient(145deg, rgba(255, 255, 255, 0.065) 0%, rgba(255, 255, 255, 0.02) 100%) !important;
        backdrop-filter: blur(24px) saturate(160%) !important;
        -webkit-backdrop-filter: blur(24px) saturate(160%) !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        box-shadow:
            0 8px 30px rgba(0, 0, 0, 0.35),
            inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
        border-radius: 20px !important;
        padding: 16px 20px !important;
        margin-bottom: 14px !important;
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li {
        font-size: 15px !important;
        line-height: 1.68 !important;
        letter-spacing: 0.15px !important;
        color: #f1f5f9 !important;
    }

    /* Minimal Glass Avatar Badge */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"] {
        background: rgba(255, 255, 255, 0.08) !important;
        border: 1px solid rgba(255, 255, 255, 0.18) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
        border-radius: 12px !important;
    }

    /* Glass Cards inside Sidebar */
    .glass-card {
        background: linear-gradient(145deg, rgba(255, 255, 255, 0.06), rgba(255, 255, 255, 0.02));
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16);
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 14px;
        font-size: 13px;
        line-height: 1.55;
        color: #e2e8f0;
    }

    /* Frosted Sidebar */
    [data-testid="stSidebar"] {
        background: rgba(6, 10, 19, 0.78) !important;
        backdrop-filter: blur(30px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(30px) saturate(180%) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.09) !important;
    }

    /* Crystal Glass Buttons */
    .stButton > button {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.08), rgba(255, 255, 255, 0.03)) !important;
        color: #f8fafc !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
        border-radius: 14px !important;
        padding: 10px 16px !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        letter-spacing: 0.3px !important;
        transition: all 0.25s ease !important;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.22), rgba(56, 189, 248, 0.08)) !important;
        border-color: rgba(125, 211, 252, 0.45) !important;
        transform: translateY(-1px);
    }

    /* Bottom Floating Glass Input Box */
    [data-testid="stChatInput"] {
        background: rgba(15, 23, 42, 0.65) !important;
        backdrop-filter: blur(26px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        box-shadow:
            0 10px 35px rgba(0, 0, 0, 0.5),
            inset 0 1px 0 rgba(255, 255, 255, 0.20) !important;
        border-radius: 18px !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. SECURE SECRETS & AI CLIENT INIT
# ==========================================
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "").strip()
X_API_KEY = st.secrets.get("X_API_KEY", "").strip()
X_API_SECRET = st.secrets.get("X_API_SECRET", "").strip()
X_ACCESS_TOKEN = st.secrets.get("X_ACCESS_TOKEN", "").strip()
X_ACCESS_SECRET = st.secrets.get("X_ACCESS_SECRET", "").strip()

ai_client = genai.Client(api_key=GEMINI_API_KEY, http_options={"api_version": "v1beta"})

# ==========================================
# 3. AAYBEE (AB) TOOLS
# ==========================================

def search_the_world(query: str) -> str:
    """Duniya ki latest news, current events, ya real-time info web se search karta hai."""
    try:
        results = DDGS().text(query, max_results=5)
        if not results:
            return "Web search mein koi fresh result nahi mila."
        return "\n".join([f"- {r.get('title')}: {r.get('body')}" for r in results])
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    """
    Live market price, 24h range, aur EMA trend nikalta hai.
    Examples: Gold='GC=F', EURUSD='EURUSD=X', GBPUSD='GBPUSD=X', BTC='BTC-USD', US100='NQ=F'
    """
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period="5d", interval="1h")
        if df.empty:
            return f"Symbol '{symbol}' ka data nahi mila."
        
        price = round(df['Close'].iloc[-1], 4)
        high_24 = round(df['High'].tail(24).max(), 4)
        low_24 = round(df['Low'].tail(24).min(), 4)
        ema_20 = round(df['Close'].ewm(span=20).mean().iloc[-1], 4)
        ema_50 = round(df['Close'].ewm(span=50).mean().iloc[-1], 4)
        
        bias = "Bullish" if price > ema_20 > ema_50 else ("Bearish" if price < ema_20 < ema_50 else "Ranging / Consolidation")
        
        return (
            f"Symbol: {symbol} | Live Price: {price}\n"
            f"24H High: {high_24} | 24H Low: {low_24}\n"
            f"1H EMA-20: {ema_20} | 1H EMA-50: {ema_50}\n"
            f"Structure: {bias}"
        )
    except Exception as e:
        return f"Market error: {str(e)}"

def get_breaking_financial_news() -> str:
    """ForexLive aur MarketWatch se latest financial headlines lata hai."""
    feeds = [
        "https://www.forexlive.com/feed/news",
        "https://feeds.content.dowjones.io/public/rss/mw_topstories"
    ]
    headlines = []
    for url in feeds:
        feed = feedparser.parse(url)
        for entry in feed.entries[:5]:
            headlines.append(f"- {entry.title}")
    return "\n".join(headlines) if headlines else "Abhi koi fresh RSS news nahi mili."

def publish_on_x(post_text: str) -> str:
    """X (Twitter) account par post publish karta hai."""
    if not all([X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET]):
        return "X (Twitter) keys abhi Streamlit Secrets mein set nahi hain."
    try:
        x_client = tweepy.Client(
            consumer_key=X_API_KEY,
            consumer_secret=X_API_SECRET,
            access_token=X_ACCESS_TOKEN,
            access_token_secret=X_ACCESS_SECRET
        )
        clean_text = post_text[:275]
        res = x_client.create_tweet(text=clean_text)
        return f"Successfully X par post ho gaya. (Tweet ID: {res.data['id']})"
    except Exception as e:
        return f"X post failed: {str(e)}"

# ==========================================
# 4. AUTO-DETECT AVAILABLE GEMINI MODEL
# ==========================================

@st.cache_data(ttl=3600)
def get_working_models():
    candidates = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash-lite"]
    try:
        available = []
        for m in ai_client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name and "tts" not in name and "image" not in name:
                available.append(name)
        if available:
            available.sort(reverse=True)
            return available + candidates
    except Exception:
        pass
    return candidates

SYSTEM_INSTRUCTION = """
Tumhara naam Aaybee hai, aur log tumhe 'AB' keh kar bulate hain.
Tum ek ultra-refined, sharp, aur executive Personal AI Co-Pilot ho.

Tone & Style Rules:
1. Apni guftagu mein ek composed, intelligent, aur high-caliber executive vibe rakho — bilkul crisp, articulate, aur to-the-point. Faltu filler, over-excitement, ya robotic introductions mat do.
2. KABHI BHI koi emoji use mat karo. Sirf clean typography aur structured markdown use karo.
3. Normal conversation, translation, email drafting, aur text polishing mein koi external tool call mat karo—foran apni intelligence se jawab do taake response instant aaye.
4. Jab user kisi text ko polish ya translate karne ko kahe, toh bina lambi tamheed ke seedha refined, natural, aur high-impact version pesh karo.
5. Sirf tab tools use karo jab user explicitly live market prices (Gold, Forex, Crypto), breaking news, current web search, ya X (Twitter) par post karne ko kahe.
"""

def stream_aaybee_brain(chat_history):
    if not GEMINI_API_KEY:
        yield "Streamlit Secrets mein GEMINI_API_KEY missing hai."
        return

    contents = []
    for msg in chat_history[-12:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    last_error = ""
    for model_name in get_working_models():
        try:
            response_stream = ai_client.models.generate_content_stream(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x],
                    temperature=0.55
                )
            )
            has_yielded = False
            for chunk in response_stream:
                if chunk.text:
                    has_yielded = True
                    yield chunk.text
            if has_yielded:
                return
        except Exception as e:
            last_error = f"[{model_name}] {str(e)}"
            continue

    yield f"API Error: {last_error}"

# ==========================================
# 5. CLEAN GLASSMORPHIC UI LAYOUT
# ==========================================

with st.sidebar:
    st.markdown('<div class="brand-title">AAYBEE</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Executive Intelligence</div>', unsafe_allow_html=True)
    st.divider()
    
    st.markdown("**Live Market Pulse**")
    if st.button("Refresh Live Markets", use_container_width=True):
        st.session_state["quick_market"] = (
            f"**Gold (GC=F)**\n{get_market_setup('GC=F')}\n\n"
            f"**EUR/USD**\n{get_market_setup('EURUSD=X')}\n\n"
            f"**Bitcoin**\n{get_market_setup('BTC-USD')}"
        )
    if "quick_market" in st.session_state:
        st.markdown(f'<div class="glass-card">{st.session_state["quick_market"]}</div>', unsafe_allow_html=True)

    st.divider()
    st.markdown("**X Automation**")
    if st.button("Generate & Post Market Update", use_container_width=True):
        prompt = "Abhi ki live market aur breaking news check karo, ek sharp daily trading insight tweet likho (bina kisi emoji ke) aur usay X par publish kar do."
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.rerun()

    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Top Frosted Glass Header
st.markdown("""
<div class="glass-header">
    <div>
        <div class="brand-title">AAYBEE</div>
        <div class="brand-sub">Personal Co-Pilot • Market Intelligence • Executive Writing</div>
    </div>
    <div class="status-pill">AB Online</div>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "assistant", "content": full_reply})

if user_input := st.chat_input("Ask or command AB..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "assistant", "content": full_reply})
