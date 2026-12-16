import streamlit as st
import feedparser
import yfinance as yf
import tweepy
from duckduckgo_search import DDGS
from google import genai
from google.genai import types

# ==========================================
# 1. PAGE CONFIG & GLASSMORPHIC STYLING
# ==========================================
st.set_page_config(page_title="Aaybee (AB) — Personal AI Agent", page_icon="⚡", layout="wide")

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
    }
    .glass-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 14px;
    }
    .brand-title {
        font-size: 28px;
        font-weight: 800;
        letter-spacing: 1px;
        background: linear-gradient(90deg, #38bdf8, #818cf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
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

if GEMINI_API_KEY.startswith("AQ."):
    ai_client = genai.Client(vertexai=True, api_key=GEMINI_API_KEY)
else:
    ai_client = genai.Client(api_key=GEMINI_API_KEY)

# ==========================================
# 3. AAYBEE (AB) KE TOOLS
# ==========================================

def search_the_world(query: str) -> str:
    """Duniya ki koi bhi latest news, event, ya general info live web se search karta hai."""
    try:
        results = DDGS().text(query, max_results=5)
        if not results:
            return "Web search mein koi fresh result nahi mila."
        formatted = []
        for r in results:
            formatted.append(f"- {r.get('title')}: {r.get('body')}")
        return "\n".join(formatted)
    except Exception as e:
        return f"Search error: {str(e)}"

def get_market_setup(symbol: str = "GC=F") -> str:
    """
    Kisi bhi market asset ka live price, 24h range, aur EMA trend nikalta hai.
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
            f"Market Structure: {bias}"
        )
    except Exception as e:
        return f"Market error: {str(e)}"

def get_breaking_financial_news() -> str:
    """ForexLive aur MarketWatch se latest global financial headlines lata hai."""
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
        return "X (Twitter) keys abhi Streamlit Secrets mein set nahi hain. Pehle woh daalein."
    try:
        x_client = tweepy.Client(
            consumer_key=X_API_KEY,
            consumer_secret=X_API_SECRET,
            access_token=X_ACCESS_TOKEN,
            access_token_secret=X_ACCESS_SECRET
        )
        clean_text = post_text[:275]
        res = x_client.create_tweet(text=clean_text)
        return f"Successfully X par post ho gaya! (Tweet ID: {res.data['id']})"
    except Exception as e:
        return f"X post failed: {str(e)}"

# ==========================================
# 4. AAYBEE (AB) BRAIN WITH AUTO-FALLBACK
# ==========================================

SYSTEM_INSTRUCTION = """
Tumhara naam Aaybee hai, aur log tumhe 'AB' (pronounced A-B) keh kar bulate hain.
Tum ek ultra-smart, loyal, aur all-rounder Personal AI Agent ho.

Tumhari Khasiyat:
1. Tumhe duniya ka sab kuch pata hai — chahe woh global politics ho, technology, business, history, daily life advice, ya financial markets.
2. Jab bhi user koi latest event, world news, ya kisi bhi topic par current info pooche, apna 'search_the_world' tool use karke live internet se exact jawab do.
3. Jab user trading setups, Gold, Forex, Crypto, ya kisi pair ka analysis pooche, toh 'get_market_setup' aur 'get_breaking_financial_news' tools use karke price structure, key levels, news impact, aur next possibilities batao.
4. Jab user kahe ke X (Twitter) par post karo, toh pehle khud ek sharp, engaging trading post likho aur 'publish_on_x' tool call karke post kar do (aur confirm karo ke kya post hua).
5. Hamesha natural, friendly Roman Urdu + English mix mein baat karo jaise ek smart personal partner baat karta hai.
"""

def run_aaybee_brain(chat_history):
    if not GEMINI_API_KEY:
        return "⚠️ Streamlit Secrets mein GEMINI_API_KEY missing hai."

    contents = []
    for msg in chat_history:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    last_error = ""
    for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            response = ai_client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x],
                    temperature=0.7
                )
            )
            return response.text
        except Exception as e:
            last_error = str(e)
            continue

    return f"⚠️ API Error: {last_error}"

# ==========================================
# 5. UI LAYOUT: SIDEBAR + DEDICATED CHAT BOX
# ==========================================

with st.sidebar:
    st.markdown('<div class="brand-title">⚡ AAYBEE (AB)</div>', unsafe_allow_html=True)
    st.caption("Your Personal AI Co-Pilot • All-Rounder & Trading Agent")
    st.divider()
    
    st.subheader("📊 Quick Market Pulse")
    if st.button("Refresh Live Markets", use_container_width=True):
        st.session_state["quick_market"] = (
            f"**Gold (GC=F):**\n{get_market_setup('GC=F')}\n\n"
            f"**EUR/USD:**\n{get_market_setup('EURUSD=X')}\n\n"
            f"**Bitcoin:**\n{get_market_setup('BTC-USD')}"
        )
    if "quick_market" in st.session_state:
        st.markdown(f'<div class="glass-card">{st.session_state["quick_market"]}</div>', unsafe_allow_html=True)

    st.divider()
    st.subheader("🐦 Quick X Auto-Post")
    if st.button("Generate & Post Daily Market Update", use_container_width=True):
        with st.spinner("AB market analyze karke X par post kar raha hai..."):
            prompt = "Abhi ki live market aur breaking news check karo, ek zabardast daily trading insight tweet likho aur usay abhi X par publish kar do."
            st.session_state.messages.append({"role": "user", "content": prompt})
            reply = run_aaybee_brain(st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.rerun()

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.markdown("### 💬 Chat with Aaybee (AB)")
st.caption("Mujhse duniya ki koi bhi baat poochein, trade setups dhoondwayein, news impact samjhein, ya X account handle karwayein.")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Salam! Main **Aaybee (AB)** hoon — aapka personal AI agent. Bataiye aaj kya karna hai? Koi trade setup dhoondna hai, world news ka market impact dekhna hai, X par post karni hai, ya duniya ke kisi bhi topic par baat karni hai?"
        }
    ]

for message in st.session_state.messages:
    avatar = "⚡" if message["role"] == "assistant" else "🧑‍💻"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

if user_input := st.chat_input("Aaybee (AB) ko koi bhi command dein..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(user_input)

    with st.chat_message("assistant", avatar="⚡"):
        with st.spinner("AB soch raha hai aur live data check kar raha hai..."):
            reply = run_aaybee_brain(st.session_state.messages)
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
