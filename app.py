import streamlit as st
import streamlit.components.v1 as components
import time
import re
import os
import html
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq

# --- SECURE KEY LOADING ---
try:
    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
except Exception:
    load_dotenv("api.env")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Customer Support AI Agent", page_icon="🛒", layout="centered")

# --- TEXTING-APP STYLING ---
st.markdown("""
<style>
    /* App shell */
    .stApp { background-color: #0E1117 !important; }
    [data-testid="stToolbar"], [data-testid="stDecoration"], footer { display: none !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    .block-container { padding-top: 1.2rem !important; padding-bottom: 7rem !important; max-width: 720px !important; }

    /* Conversation header */
    .hdr { display:flex; align-items:center; gap:12px; padding:12px 16px; margin-bottom:6px;
           background:#171a21; border:1px solid #262a33; border-radius:16px; }
    .hav { width:44px; height:44px; border-radius:50%; display:flex; align-items:center; justify-content:center;
           font-size:22px; background:linear-gradient(135deg,#2f9bff,#0a6cff); flex-shrink:0; }
    .hname { color:#fff; font-weight:600; font-size:16px; line-height:1.2; }
    .hstat { color:#8a8f98; font-size:12.5px; display:flex; align-items:center; gap:6px; margin-top:2px; }
    .dot { width:8px; height:8px; border-radius:50%; background:#30d158; display:inline-block; }
    .day { text-align:center; color:#8a8f98; font-size:12px; margin:14px 0 10px; }

    /* Message rows */
    .row { display:flex; align-items:flex-end; gap:8px; margin:2px 0 8px; }
    .row.user { justify-content:flex-end; }
    .row.bot  { justify-content:flex-start; }
    .col { max-width:76%; display:flex; flex-direction:column; }
    .row.user .col { align-items:flex-end; }
    .av { width:28px; height:28px; border-radius:50%; font-size:14px; flex-shrink:0; margin-bottom:18px;
          display:flex; align-items:center; justify-content:center; background:#262a33; }

    .bubble { padding:9px 14px; font-size:15.5px; line-height:1.4; color:#fff; word-wrap:break-word; }
    .bubble.user { background:linear-gradient(180deg,#2f9bff,#0a6cff); border-radius:19px 19px 5px 19px; }
    .bubble.bot  { background:#262a33; border-radius:19px 19px 19px 5px; }
    .meta { font-size:11px; color:#8a8f98; margin:3px 6px 0; }

    /* Typing indicator */
    .typing { display:flex; gap:4px; padding:4px 2px; }
    .typing span { width:7px; height:7px; border-radius:50%; background:#8a8f98; animation:blink 1.2s infinite; }
    .typing span:nth-child(2) { animation-delay:.2s; }
    .typing span:nth-child(3) { animation-delay:.4s; }
    @keyframes blink { 0%,60%,100% { opacity:.25; transform:translateY(0); } 30% { opacity:1; transform:translateY(-3px); } }
    @media (prefers-reduced-motion: reduce) { .typing span { animation:none; opacity:.6; } }

    /* Quick-reply chips (main area buttons) */
    .stButton > button { border-radius:999px; background:transparent; color:#6cb6ff;
                         border:1px solid #2f6fb3; padding:.35rem 1rem; }
    .stButton > button:hover { background:#0a6cff22; border-color:#2f9bff; color:#9ccfff; }
    [data-testid="stSidebar"] .stButton > button { border-radius:.5rem; color:inherit; border:1px solid #3e3e4a; }

    /* Message input bar */
    [data-testid="stBottom"] > div { background:#0E1117 !important; }
    [data-testid="stChatInput"] { border-radius:28px !important; background:#171a21 !important; border:1px solid #2c303a !important; }
    [data-testid="stChatInput"]:focus-within { border-color:#2f9bff !important; box-shadow:0 0 0 1px #2f9bff55 !important; }
    [data-testid="stChatInput"] textarea { color:#fff !important; }
    [data-testid="stChatInput"] button { background:#0a6cff !important; border-radius:50% !important; }
    [data-testid="stChatInput"] button svg { fill:#fff !important; color:#fff !important; }
</style>
""", unsafe_allow_html=True)

# --- HELPERS ---
GREETING = "Hello! How can I help you today?"
QUICK_REPLIES = ["📦 Track my order", "💸 Request a refund", "🏠 Change my address"]

FAKE_DB = {
    "1234": "Shipped - Arriving tomorrow",
    "5678": "Processing - Will ship in 2 days",
    "9999": "Delivered - Left at front door",
    "0000": "Cancelled",
}


def new_msg(role, content):
    return {"role": role, "content": content, "time": datetime.now().strftime("%I:%M %p").lstrip("0")}


def fmt(text):
    """Escape user/LLM text, then allow **bold** and line breaks."""
    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace("$", "&#36;").replace("\n", "<br>")


def bubble(role, text, ts, typing_cursor=False):
    side = "user" if role == "user" else "bot"
    body = fmt(text) + (" ▌" if typing_cursor else "")
    meta = f'<div class="meta">{ts}{" ✓✓" if side == "user" else ""}</div>' if ts else ""
    avatar = '<div class="av">🛒</div>' if side == "bot" else ""
    # Keep this on one line with no indentation, or Markdown turns it into a code block.
    return f'<div class="row {side}">{avatar}<div class="col"><div class="bubble {side}">{body}</div>{meta}</div></div>'


TYPING_HTML = '<div class="row bot"><div class="av">🛒</div><div class="col"><div class="bubble bot"><div class="typing"><span></span><span></span><span></span></div></div></div></div>'


def get_reply(prompt):
    # 1. Check for a number
    match = re.search(r"\d{3,}", prompt)
    extracted_num = match.group() if match else None

    # 2. Database lookup
    if extracted_num and extracted_num in FAKE_DB:
        response = f"I found order #{extracted_num}! Its current status is: **{FAKE_DB[extracted_num]}**."
        if any(w in prompt.lower() for w in ("human", "someone", "agent")):
            response += " I am also connecting you to a human agent now."
        return response

    # 3. LLM Fallback
    try:
        messages_for_llm = [
            {
                "role": "system",
                "content": """You are a helpful, polite e-commerce customer support assistant for a store that sells Motor Spare Parts and Clothing.
                Your job is to help users track orders, get refunds, or change addresses.
                If they want to track an order or get a refund, ask them for their order number.
                If they ask for a human, say 'Connecting you to a human agent now.'
                Keep your answers brief (1-2 sentences).""",
            }
        ]
        for msg in st.session_state.messages[-6:]:
            messages_for_llm.append({"role": msg["role"], "content": msg["content"]})

        chat_completion = client.chat.completions.create(
            messages=messages_for_llm,
            model="openai/gpt-oss-120b",
            max_tokens=150,
            temperature=0.5,
        )
        response = chat_completion.choices[0].message.content
        if not response or response.strip() == "":
            response = "I didn't quite catch that. Could you please clarify?"
        return response

    except Exception as e:
        st.error(f"API Error: {e}")
        return "I'm having a little trouble connecting right now. Please try again."


# --- SIDEBAR ---
with st.sidebar:
    st.title("Support Center")
    st.write("Welcome to our AI-powered store support. We sell **Motor Spare Parts** and **Clothing**.")
    st.divider()

    if st.button("🔄 Start New Chat", use_container_width=True):
        st.session_state.messages = [new_msg("assistant", GREETING)]
        st.rerun()

    st.divider()
    st.caption("Powered by Groq & Streamlit")

# --- STATE ---
if "messages" not in st.session_state:
    st.session_state.messages = [new_msg("assistant", GREETING)]

# --- CONVERSATION HEADER ---
st.markdown(
    '<div class="hdr"><div class="hav">🛒</div><div>'
    '<div class="hname">Customer Support AI Agent</div>'
    '<div class="hstat"><span class="dot"></span>Online · usually replies instantly</div>'
    '</div></div>',
    unsafe_allow_html=True,
)

# --- INPUT (chat_input stays pinned to the bottom wherever it is called) ---
prompt = st.chat_input("Message")
if not prompt:
    prompt = st.session_state.pop("pending", None)  # set by quick-reply chips
if prompt:
    st.session_state.messages.append(new_msg("user", prompt))

# --- CHAT HISTORY ---
history_html = '<div class="day">Today</div>' + "".join(
    bubble(m["role"], m["content"], m.get("time", "")) for m in st.session_state.messages
)
st.markdown(history_html, unsafe_allow_html=True)

# --- QUICK REPLIES (only before the first user message) ---
if len(st.session_state.messages) == 1 and not prompt:
    cols = st.columns(len(QUICK_REPLIES))
    for col, label in zip(cols, QUICK_REPLIES):
        if col.button(label, use_container_width=True):
            st.session_state.pending = label
            st.rerun()

# --- BOT REPLY ---
if prompt:
    slot = st.empty()
    slot.markdown(TYPING_HTML, unsafe_allow_html=True)

    response = get_reply(prompt)
    time.sleep(0.4)

    reply = new_msg("assistant", response)
    st.session_state.messages.append(reply)

    # Typing effect
    shown = ""
    for word in response.split():
        shown += word + " "
        time.sleep(0.05)
        slot.markdown(bubble("assistant", shown, "", typing_cursor=True), unsafe_allow_html=True)
    slot.markdown(bubble("assistant", response, reply["time"]), unsafe_allow_html=True)

# --- SCROLL TO LATEST MESSAGE ---
components.html(
    """<script>
    const m = window.parent.document.querySelector('[data-testid="stMain"], section.main');
    if (m) m.scrollTo({top: m.scrollHeight, behavior: 'smooth'});
    </script>""",
    height=0,
)