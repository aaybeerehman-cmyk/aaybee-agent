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
st.set_page_config(page_title="AB", layout="wide", initial_sidebar_state="collapsed")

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
            radial-gradient(ellipse at 18% 5%, rgba(56, 189, 248, 0.16) 0%, transparent 45%),
            radial-gradient(ellipse at 85% 25%, rgba(168, 85, 247, 0.12) 0%, transparent 45%),
            radial-gradient(ellipse at 50% 95%, rgba(14, 165, 233, 0.11) 0%, transparent 50%),
            #04070d;
        color: #f8fafc;
    }

    /* Hide Default Streamlit Toolbar/Footer but KEEP Sidebar Toggle Visible */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
        visibility: hidden !important;
        display: none !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Style the Left Sidebar Open/Collapse Button as a Sleek Glass Pill */
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapseButton"] button {
        background: rgba(255, 255, 255, 0.08) !important;
        backdrop-filter: blur(20px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
        border: 1px solid rgba(125, 211, 252, 0.32) !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        border-radius: 14px !important;
        color: #e0f2fe !important;
    }

    .block-container {
        padding-top: 2.2rem !important;
        max-width: 860px !important;
    }

    /* Frosted Glass Chat Messages */
    [data-testid="stChatMessage"] {
        background: linear-gradient(145deg, rgba(255, 255, 255, 0.07) 0%, rgba(255, 255, 255, 0.02) 100%) !important;
        backdrop-filter: blur(26px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.11) !important;
        box-shadow:
            0 10px 34px rgba(0, 0, 0, 0.40),
            inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
        border-radius: 22px !important;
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

    /* Left Drawer Frosted Glass Panel */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(8, 13, 24, 0.88) 0%, rgba(5, 8, 16, 0.94) 100%) !important;
        backdrop-filter: blur(32px) saturate(190%) !important;
        -webkit-backdrop-filter: blur(32px) saturate(190%) !important;
        border-right: 1px solid rgba(125, 211, 252, 0.16) !important;
        box-shadow: 12px 0 40px rgba(0, 0, 0, 0.6) !important;
    }

    .sidebar-section-label {
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 1.6px;
        text-transform: uppercase;
        color: #7dd3fc;
        margin: 14px 0 8px 2px;
        opacity: 0.9;
    }

    /* Crystal Glass Drawer Agent Buttons */
    [data-testid="stSidebar"] .stButton > button {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.065), rgba(255, 255, 255, 0.02)) !important;
        backdrop-filter: blur(18px) !important;
        color: #e2e8f0 !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.15) !important;
        border-radius: 14px !important;
        padding: 9px 14px !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        text-align: left !important;
        justify-content: flex-start !important;
        transition: all 0.22s ease !important;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.22), rgba(129, 140, 248, 0.10)) !important;
        border-color: rgba(125, 211, 252, 0.50) !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
        color: #ffffff !important;
        transform: translateX(3px);
    }

    /* ==========================================================
       CUSTOM NEON-GLOW ROUNDED GLASS INPUT BOX (NO RED BORDER)
       ========================================================== */
    [data-testid="stBottom"] {
        background: transparent !important;
    }

    [data-testid="stBottom"] > div {
        background: transparent !important;
    }

    [data-testid="stChatInput"] {
        background: linear-gradient(135deg, rgba(17, 25, 44, 0.72) 0%, rgba(10, 15, 28, 0.82) 100%) !important;
        backdrop-filter: blur(28px) saturate(190%) !important;
        -webkit-backdrop-filter: blur(28px) saturate(190%) !important;
        border: 1px solid rgba(56, 189, 248, 0.35) !important;
        border-radius: 28px !important;
        box-shadow:
            0 0 22px rgba(56, 189, 248, 0.18),
            0 10px 32px rgba(0, 0, 0, 0.55),
            inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        padding: 4px 8px !important;
        transition: all 0.28s ease !important;
    }

    /* Kill Streamlit's Default Red Focus Ring & Replace with Soft Cyan-Indigo Neon Glow */
    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"] > div:focus-within,
    [data-testid="stChatInput"] textarea:focus {
        border-color: rgba(125, 211, 252, 0.85) !important;
        outline: none !important;
        box-shadow:
            0 0 26px rgba(56, 189, 248, 0.38),
            0 0 48px rgba(129, 140, 248, 0.18),
            inset 0 1px 0 rgba(255, 255, 255, 0.30) !important;
    }

    [data-testid="stChatInput"] > div {
        border: none !important;
        box-shadow: none !important;
        background: transparent !important;
    }

    [data-testid="stChatInput"] textarea {
        color: #f8fafc !important;
        font-size: 15px !important;
        caret-color: #38bdf8 !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #94a3b8 !important;
    }

    /* Neon Glass Send Button */
    [data-testid="stChatInputSubmitButton"] {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.32), rgba(129, 140, 248, 0.28)) !important;
        border: 1px solid rgba(125, 211, 252, 0.55) !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.3) !important;
        border-radius: 50% !important;
        color: #ffffff !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stChatInputSubmitButton"]:hover {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.55), rgba(129, 140, 248, 0.45)) !important;
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.55) !important;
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
# 3. AAYBEE (AB) MULTI-AGENT TOOLS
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
Tum ek ultra-refined, sharp, aur executive Personal AI Co-Pilot ho jiske paas multiple specialized agent capabilities hain.

Tone & Capabilities:
1. Apni guftagu mein ek composed, intelligent, aur high-caliber executive vibe rakho — bilkul crisp, articulate, aur to-the-point. Faltu filler ya robotic introductions mat do.
2. KABHI BHI koi emoji use mat karo. Sirf clean typography aur structured markdown use karo.
3. Tumharay specialized modes:
   - Market & Trading Analyst (Gold, Forex, Crypto live price, EMA trend, range structure, risk management)
   - Breaking Financial & World News Intelligence
   - X (Twitter) Content Strategist & Auto-Publisher
   - Executive Writing, Email Drafting, Grammar/Spell Fixing & Text Polishing
   - Multi-Language Translator (English, Urdu, Roman Urdu, Arabic)
   - Excel / Google Sheets Formula & Operations KPI Specialist
   - E-Commerce & Short-Form Video Script / Copy Strategist
4. Normal conversation, translation, email drafting, formula writing, aur text polishing mein koi external tool call mat karo—foran apni intelligence se jawab do taake response instant aaye.
5. Jab user kisi text ko polish ya translate karne ko kahe, toh bina lambi tamheed ke seedha refined, natural, aur high-impact version pesh karo.
6. Sirf tab tools use karo jab user explicitly live market prices, breaking news, current web search, ya X par post karne ko kahe.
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
# 5. COLLAPSIBLE LEFT AGENT DRAWER + CLEAN CHAT
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    # Section 1: Market & Trading Agents
    st.markdown('<div class="sidebar-section-label">Market & Trading</div>', unsafe_allow_html=True)
    if st.button("Live Market Pulse", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Gold (GC=F), EUR/USD (EURUSD=X), aur Bitcoin (BTC-USD) ka live price, 24H range, aur 1H EMA structure check karke sharp summary do."
        })
        st.rerun()
    if st.button("Gold & Forex Setup", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Gold (GC=F) aur GBP/USD (GBPUSD=X) ka live technical structure aur key levels check karke intraday bias batao."
        })
        st.rerun()
    if st.button("Breaking News", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Abhi ki latest global aur financial breaking news check karke top market-moving highlights batao."
        })
        st.rerun()

    # Section 2: Social & Brand Agents
    st.markdown('<div class="sidebar-section-label">Social & Content</div>', unsafe_allow_html=True)
    if st.button("Post to X", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Abhi ki live market aur news dekh kar ek sharp trading insight tweet likho (bina kisi emoji ke) aur usay X par publish kar do."
        })
        st.rerun()
    if st.button("X Thread / Hook Agent", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Topic batayein — main X ke liye high-retention thread aur crisp hooks tayyar kar dunga."
        })
        st.rerun()
    if st.button("Short Video Script", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Video ka topic aur duration batayein — main natural, humanistic voiceover script likh dunga."
        })
        st.rerun()

    # Section 3: Writing & Language Agents
    st.markdown('<div class="sidebar-section-label">Writing & Language</div>', unsafe_allow_html=True)
    if st.button("Polish Text", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Apna text bhejein — main usay clean, natural, aur executive tone mein polish kar dunga."
        })
        st.rerun()
    if st.button("Translate", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Text aur target language likhein (English, Urdu, Roman Urdu, ya Arabic) — main foran translate kar dunga."
        })
        st.rerun()
    if st.button("Draft Email", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Email ka maqsad aur recipient batayein — main ek crisp, professional draft tayyar kar dunga."
        })
        st.rerun()

    # Section 4: Operations, Data & System
    st.markdown('<div class="sidebar-section-label">Data, Ops & System</div>', unsafe_allow_html=True)
    if st.button("Excel / Sheets Agent", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Apna sheet structure ya formula requirement batayein — main exact Excel / Google Sheets formula ya logic de dunga."
        })
        st.rerun()
    if st.button("Deep Web Research", use_container_width=True):
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Kis topic par live research chahiye? Sawal likhein, main latest sources se verified summary nikal kar dunga."
        })
        st.rerun()
    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Render Clean Chat History (Zero Banners on Main Page)
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Execute if last message is from user
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "assistant", "content": full_reply})

# Neon-Glow Rounded Glass Chat Input
if user_input := st.chat_input("Ask or command AB..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        full_reply = st.write_stream(stream_aaybee_brain(st.session_state.messages))
    st.session_state.messages.append({"role": "
