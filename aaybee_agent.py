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
if "active_chat" not in st.session_state:
    st.session_state.active_chat = "Greeting"
if "menu_open" not in st.session_state:
    st.session_state.menu_open = False
if "voice_open" not in st.session_state:
    st.session_state.voice_open = False
if "speak_last" not in st.session_state:
    st.session_state.speak_last = False
if "voice_choice" not in st.session_state:
    st.session_state.voice_choice = "Executive Male (Deep)"
if "active_agent_mode" not in st.session_state:
    st.session_state.active_agent_mode = "Auto Smart Router"
if "custom_persona" not in st.session_state:
    st.session_state.custom_persona = "Executive, sharp, articulate, concise, zero emojis."
if "library_notes" not in st.session_state:
    st.session_state.library_notes = []
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"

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
    drawer_bg = "rgba(11, 15, 26, 0.97)"
    user_pill_bg = "rgba(37, 99, 235, 0.28)"
    user_pill_border = "rgba(96, 165, 250, 0.35)"
    user_text = "#ffffff"
    input_bg = "rgba(24, 28, 40, 0.94)"
    input_border = "rgba(255, 255, 255, 0.14)"
    scheme = "dark"
else:
    bg_css = "#ffffff"
    text_color = "#0f172a"
    sub_text = "#64748b"
    glass_bg = "rgba(15, 23, 42, 0.05)"
    glass_border = "rgba(15, 23, 42, 0.10)"
    drawer_bg = "rgba(255, 255, 255, 0.98)"
    user_pill_bg = "#eff6ff"
    user_pill_border = "#dbeafe"
    user_text = "#0f172a"
    input_bg = "#f4f4f6"
    input_border = "#e2e8f0"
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

    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {{
        visibility: hidden !important; display: none !important;
    }}
    header[data-testid="stHeader"] {{
        background: transparent !important;
        pointer-events: none !important;
    }}

    .block-container {{
        padding-top: 1.1rem !important;
        padding-bottom: 6.2rem !important;
        max-width: 760px !important;
    }}

    /* Top Header Row: Left '=' + Right Theme & New Chat Pills (Exact ChatGPT Top Bar) */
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

    /* ChatGPT Slide-Over Drawer */
    .cgpt-drawer {{
        background: {drawer_bg};
        backdrop-filter: blur(34px);
        border: 1px solid {glass_border};
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
        border-radius: 24px;
        padding: 16px 14px;
        margin-bottom: 16px;
        width: 100%;
        max-width: 370px;
    }}
    .cgpt-brand {{ font-size: 21px; font-weight: 700; color: {text_color} !important; padding: 0 8px 10px 8px; }}
    .cgpt-sec-label {{ font-size: 11px; font-weight: 600; letter-spacing: 0.7px; color: {sub_text} !important; margin: 14px 0 6px 10px; text-transform: uppercase; }}
    .cgpt-menu-list .stButton > button {{
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: {text_color} !important; border-radius: 12px !important; padding: 8px 10px !important;
        font-size: 14.5px !important; font-weight: 500 !important; text-align: left !important; justify-content: flex-start !important; width: 100% !important;
    }}
    .cgpt-menu-list .stButton > button:hover {{ background: {glass_bg} !important; }}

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

    /* General Buttons & Inputs */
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

    /* Starter Rows Just Above Chat Input (Exact Screenshot 2 Layout) */
    .starter-spacer {{ min-height: 48vh; }}
    .starter-rows .stButton > button {{
        background: transparent !important; border: none !important; box-shadow: none !important;
        color: {sub_text} !important; padding: 9px 6px !important; font-size: 14.5px !important;
        text-align: left !important; justify-content: flex-start !important;
    }}

    /* Compact Inline Voice Pill Above Input (Only Visible When Voice Waveform Tapped) */
    .voice-inline-card {{
        background: {glass_bg};
        border: 1px solid {glass_border};
        border-radius: 20px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }}

    /* Bottom Floating Pill Input Bar (Exact ChatGPT Bottom Pill Style) */
    [data-testid="stBottom"], [data-testid="stBottom"] > div {{ background: transparent !important; }}
    [data-testid="stChatInput"] {{
        background: {input_bg} !important;
        border: 1px solid {input_border} !important;
        border-radius: 999px !important;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.22) !important;
        padding: 3px 8px !important;
    }}
    [data-testid="stChatInput"]:focus-within {{
        border-color: #3b82f6 !important;
    }}
    [data-testid="stChatInput"] div, [data-testid="stChatInput"] textarea {{
        background: transparent !important; border: none !important; box-shadow: none !important; outline: none !important;
    }}
    [data-testid="stChatInput"] textarea {{
        color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; font-size: 15px !important; padding-left: 10px !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder {{
        color: {sub_text} !important; -webkit-text-fill-color: {sub_text} !important;
    }}
    [data-testid="stChatInputSubmitButton"] {{
        background: #2563eb !important;
        border: none !important; border-radius: 50% !important; color: #ffffff !important;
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
messages = st.session_state.chats[st.session_state.active_chat]

# ==========================================
# ALL SPECIALIZED AGENTS (GPT-5 SERIES + GEMINI 3.x + CREATIVE ENGINES)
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
# LAZY TOOLS (ONLY LOADED WHEN TRIGGERED)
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

def stream_aaybee_brain(chat_history):
    if not GEMINI_API_KEY:
        yield "GEMINI_API_KEY missing in Secrets."
        return
    contents = [types.Content(role=("user" if m["role"] == "user" else "model"), parts=[types.Part.from_text(text=m["content"])]) for m in chat_history[-10:] if not m.get("image_url")]
    last_msg = chat_history[-1]["content"] if chat_history else ""
    routed_agent = auto_detect_agent(last_msg)
    agent_instruction = AGENT_PROFILES.get(routed_agent, "")
    sys_prompt = f"Tumhara naam Aaybee (AB) hai. Active Agent: {routed_agent}. {agent_instruction} Tone: {st.session_state.custom_persona}. Strict Rule: Kabhi emoji use mat karo. Instant, crisp, aur executive jawab do."
    active_tools = [search_the_world, get_market_setup, get_breaking_financial_news, publish_on_x] if needs_live_tools(last_msg) else None

    # Fastest models first for instant zero-lag replies
    fast_models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]
    if routed_agent in ["Gemini Deep Think", "GPT-5.5", "GPT-5.6 Terra"]:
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

# ==========================================
# VOICE ENGINE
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

def toggle_theme():
    st.session_state.theme_mode = "light" if st.session_state.theme_mode == "dark" else "dark"

def toggle_voice():
    st.session_state.voice_open = not st.session_state.voice_open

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
# TOP HEADER (EXACT CLEAN CHATGPT TOP BAR — NO DROPDOWN)
# ==========================================
c_left, c_spacer, c_theme, c_voice, c_new = st.columns([1, 5, 1, 1, 1])
with c_left:
    st.button("×" if st.session_state.menu_open else "=", key="btn_menu", on_click=toggle_menu)
with c_theme:
    st.button("◐", key="btn_theme", on_click=toggle_theme)
with c_voice:
    st.button("ılıl", key="btn_voice_top", on_click=toggle_voice)
with c_new:
    if st.button("✎", key="btn_quick_new"):
        new_name = f"Session {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.active_chat = new_name
        st.session_state.active_agent_mode = "Auto Smart Router"
        st.session_state.active_view = "chat"
        st.session_state.menu_open = False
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
# MAIN CHAT VIEW (EXACT CHATGPT HOME & CHAT LOOK)
# ==========================================
else:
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
                full_reply = st.write_stream(stream_aaybee_brain(messages))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
                if st.session_state.speak_last:
                    st.session_state.speak_last = False
                    speak_text_in_browser(full_reply)

    # Starter Prompts When Chat is Empty (Matches Screenshot 2 Bottom Rows)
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

    # Compact Voice Panel (Opens Only When Top-Right Waveform 'ılıl' Tapped)
    if st.session_state.voice_open:
        st.markdown('<div class="voice-inline-card">', unsafe_allow_html=True)
        v1, v2 = st.columns([1.4, 2])
        with v1:
            st.session_state.voice_choice = st.selectbox("Voice", list(VOICE_PROFILES.keys()), index=list(VOICE_PROFILES.keys()).index(st.session_state.voice_choice), label_visibility="collapsed")
        with v2:
            audio_val = st.audio_input("Speak", label_visibility="collapsed")
            if audio_val is not None:
                audio_bytes = audio_val.getvalue()
                if st.session_state.get("last_audio_hash") != hash(audio_bytes):
                    st.session_state["last_audio_hash"] = hash(audio_bytes)
                    spoken_text = transcribe_voice(audio_bytes)
                    if spoken_text:
                        st.session_state.chats[st.session_state.active_chat].append({"role": "user", "content": spoken_text})
                        st.session_state.speak_last = True
                        st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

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
                with st.spinner("Generating visual..."):
                    img_url = build_image_prompt_and_url(user_input)
                    st.image(img_url, use_container_width=True)
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": f"Generated image: {user_input}", "image_url": img_url})
                st.session_state.library_notes.append(f"Image: {user_input} -> {img_url}")
            else:
                full_reply = st.write_stream(stream_aaybee_brain(st.session_state.chats[st.session_state.active_chat]))
                st.session_state.chats[st.session_state.active_chat].append({"role": "assistant", "content": full_reply})
                st.session_state.library_notes.append(full_reply[:220])
