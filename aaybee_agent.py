import streamlit as st
import feedparser
import yfinance as yf
import tweepy
from duckduckgo_search import DDGS
from google import genai
from google.genai import types

# ==========================================
# 1. PAGE CONFIG & PREMIUM GLASSMORPHIC UI
# ==========================================
st.set_page_config(page_title="Aaybee (AB)", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Deep Executive Glass Background */
    .stApp {
        background: radial-gradient(circle at 15% 15%, rgba(56, 189, 248, 0.14), transparent 40%),
                    radial-gradient(circle at 85% 80%, rgba(129, 140, 248, 0.14), transparent 45%),
                    linear-gradient(135deg, #070b14 0%, #0f172a 50%, #090d16 100%);
        color: #f1f5f9;
    }

    /* Hide Streamlit default header/footer clutter */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}

    /* Frosted Glass Header Bar */
    .glass-header {
        background: rgba(255, 255, 255, 0.04);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 18px;
        padding: 18px 22px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
    }

    .brand-title {
        font-size: 22px;
        font-weight: 700;
        letter-spacing: 0.8px;
        color: #f8fafc;
        margin: 0;
    }

    .brand-sub {
        font-size: 13px;
        color: #94a3b8;
        margin-top: 4px;
    }

    /* Glassmorphic Chat Bubbles */
    [data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.045) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 16px !important;
        padding: 14px 18px !important;
        margin-bottom: 12px !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25) !important;
    }

    /* Glass Cards inside Sidebar */
    .glass-card {
        background: rgba(255, 255, 255, 0.04);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 14px;
        padding: 14px;
        margin-bottom: 12px;
        font-size: 13px;
        line-height: 1.5;
    }

    /* Sidebar Glass Effect */
    [data-testid="stSidebar"] {
        background: rgba(10, 15, 28, 0.82) !important;
        backdrop-filter: blur(22px) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    }

    /* Glass Buttons */
    .stButton > button {
        background: rgba(255, 255, 255, 0.06) !important;
        color: #f8fafc !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 12px !important;
        padding: 10px 14px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }

    .stButton > button:hover {
        background: rgba(56, 189, 248, 0.16) !important;
        border-color: rgba(56, 189, 248, 0.45) !important;
    }

    /* Bottom Chat Input Bar Glass Styling */
    [data-testid="stChatInput"] {
        background: rgba(15, 23, 42, 0.75) !important;
        backdrop-filter: blur(18px) !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 16px !important;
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

ai_client = genai.Client(api_key=GEMINI_API_KEY)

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
# 4. FAST STREAMING BRAIN (NO EMOJIS)
# ==========================================

SYSTEM_INSTRUCTION = """
Tumhara naam Aaybee hai, aur log tumhe 'AB' keh kar bulate hain.
Tum ek ultra-fast, sharp, aur executive Personal AI Assistant ho.

Strict Rules:
1. KABHI BHI koi emoji use mat karo. Apne har jawab mein bilkul clean, professional, aur plain text/markdown formatting rakho.
2. Seedha aur tezi se jawab do. Normal conversation, translation, email drafting, grammar/spell polishing, aur general sawalon mein koi external tool call mat karo—foran apni intelligence se jawab do taake response instant aaye.
3. Sirf tab tools use karo jab user explicitly live market prices (Gold, Forex, Crypto), breaking news, current web search, ya X (Twitter) par post karne ko kahe.
4. User jis zuban mein baat kare (Roman Urdu, English, Urdu, ya Arabic), usi ke mutabiq natural aur polished jawab do. Agar user text polish ya translate karne ko kahe, toh clean aur accurate output do.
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
    for model_name in ["gemini-3.8-flash", "gemini-flash-latest"]:
        try:
            response_stream = ai_client.models.generate_content_stream(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x],
                    temperature=0.6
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
            last_error = str(e)
            continue

    yield f"API Error: {last_error}"

# ==========================================
# 5. CLEAN GLASSMORPHIC UI LAYOUT
# ==========================================

with st.sidebar:
    st.markdown('<div class="brand-title">AAYBEE (AB)</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Executive AI Co-Pilot</div>', unsafe_allow_html=True)
    st.divider()
    
    st.markdown("**Quick Market Pulse**")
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

# Top Glass Header
st.markdown("""
<div class="glass-header">
    <div class="brand-title">AAYBEE (AB)</div>
    <div class="brand-sub">Personal AI Co-Pilot • Market Intelligence • Writing & Translation • X Automation</div>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Salam. Main Aaybee (AB) hoon. Bataiye aaj kya karna hai — market setup dekhna hai, koi email ya text polish karna hai, translation chahiye, ya X par kuch post karna hai?"
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Handle pending button prompt if triggered from sidebar
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "assistant", "content": full_reply})

if user_input := st.chat_input("Command Aaybee (AB)..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "assistant", "content": full_reply})
