"""
Irfan Voice Studio - Multilingual Real-Time Voice Agent
- Sign in with an OpenAI (sk-...) or Anthropic (sk-ant-...) API key, or continue as guest.
- Live, hands-free conversation: interrupt the voice assistant at any moment. She stops talking, listens to
  everything you say, understands it, then answers.
- Real-time noise suppression, echo cancellation and auto-gain run in the browser (getUserMedia).

Run:     streamlit run app.py
Deploy:  push app.py, requirements.txt and .streamlit/config.toml to GitHub -> Streamlit Community Cloud.
Use Chrome or Edge (they provide the speech-recognition engine).
"""

import base64
import html
import json
import re
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Irfan Voice Studio", page_icon="🎙️", layout="wide")

THEMES = {
    "light": {
        "bg": "#f5f7fb", "surface": "#ffffff", "surface_2": "#edf1f7",
        "text": "#172033", "muted": "#475569", "faint": "#64748b",
        "border": "#cbd5e1", "accent": "#4f46e5", "accent_hover": "#4338ca",
        "accent_soft": "#e0e7ff", "accent_text": "#3730a3",
        "brand_start": "#4338ca", "brand_mid": "#a21caf", "brand_end": "#0e7490",
        "user_bubble": "#e0e7ff", "assistant_bubble": "#ffffff",
        "input": "#ffffff", "shadow": "#17203318",
    },
    "dark": {
        "bg": "#080b16", "surface": "#111629", "surface_2": "#1a2136",
        "text": "#eef2ff", "muted": "#c0c9df", "faint": "#9aa6c2",
        "border": "#39425e", "accent": "#6755df", "accent_hover": "#8171ef",
        "accent_soft": "#302b61", "accent_text": "#e5e0ff",
        "brand_start": "#a5b4fc", "brand_mid": "#f0abfc", "brand_end": "#67e8f9",
        "user_bubble": "#302b61", "assistant_bubble": "#171d30",
        "input": "#111629", "shadow": "#00000035",
    },
}
try:
    # Keep the sign-in screen aligned with the dark studio shell; once authenticated,
    # honor the user's selected Streamlit theme as before.
    THEME_NAME = "dark" if not st.session_state.get("auth") else ("light" if st.context.theme.type == "light" else "dark")
except Exception:
    THEME_NAME = "dark"
THEME_CLASS = f"theme-{THEME_NAME}"
THEME_VARS = ";".join(f"--aria-{key.replace('_', '-') }:{value}" for key, value in THEMES[THEME_NAME].items())

# ----------------------------------------------------------------------------
# Styling, languages and texts
# ----------------------------------------------------------------------------
CSS = """
<style>
:root{__ARIA_THEME_VARS__}
.stApp{background:var(--aria-bg);color:var(--aria-text)}
header[data-testid="stHeader"]{background:transparent}
[data-testid="stAppDeployButton"]{display:none!important}
.block-container{max-width:980px;padding-top:1.2rem}
[data-testid="stSidebar"]{background:var(--aria-surface);border-right:1px solid var(--aria-border);max-width:250px!important}
section[data-testid="stSidebar"]>div,
section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:0!important}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{margin-top:-2.5rem!important}
.nav-group{font-size:.64rem;font-weight:700;letter-spacing:.1em;color:var(--aria-muted);opacity:1;margin:.55rem 0 .1rem .35rem}
.nav-icon{height:2.05rem;display:flex;align-items:center;justify-content:center;color:var(--aria-muted);opacity:1}
.nav-icon svg{width:18px;height:18px}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]{min-height:2.05rem!important;padding:.25rem .5rem!important;font-size:.85rem!important}
[data-testid="stSidebar"]{color:var(--aria-text)}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:var(--aria-muted)!important}
[data-testid="stSidebar"] label{color:var(--aria-text)!important}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]{background:var(--aria-accent)!important;border-color:var(--aria-accent)!important;color:#fff!important}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]:hover{background:var(--aria-accent-hover)!important;border-color:var(--aria-accent-hover)!important}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]{background:var(--aria-surface-2)!important;border:1px solid var(--aria-border)!important;color:var(--aria-text)!important}

.title{text-align:center;margin:4px 0 0}
.title h1{font-size:2.3rem;font-weight:800;letter-spacing:-.02em;margin:0;
  background:linear-gradient(90deg,var(--aria-brand-start),var(--aria-brand-mid),var(--aria-brand-end));-webkit-background-clip:text;background-clip:text;color:transparent}
.title h1,.lg-title h1{transform-style:preserve-3d;transform-origin:center;filter:drop-shadow(0 3px 0 var(--aria-accent)) drop-shadow(0 12px 12px var(--aria-shadow));animation:agent-title-3d 5s ease-in-out infinite}
@keyframes agent-title-3d{0%,100%{transform:perspective(900px) rotateX(0deg) rotateY(-1deg) translateY(0)}50%{transform:perspective(900px) rotateX(5deg) rotateY(1deg) translateY(-3px)}}
@media(prefers-reduced-motion:reduce){.title h1,.lg-title h1{animation:none;transform:none}}
.title p{color:var(--aria-muted);opacity:1;margin:2px 0 0}
.studio-hero{text-align:center;padding:1.5rem 1rem 1.2rem;margin:0 0 1.1rem;border:1px solid var(--aria-border);border-radius:24px;
  background:radial-gradient(ellipse at 50% 0%,var(--aria-accent-soft),transparent 68%),var(--aria-surface);box-shadow:0 18px 55px var(--aria-shadow)}
.studio-kicker{font-size:.72rem;font-weight:750;letter-spacing:.16em;color:var(--aria-accent);text-transform:uppercase}
.studio-hero h1{margin:.35rem 0;font-size:2.15rem;font-weight:800;letter-spacing:-.035em;
  background:linear-gradient(90deg,var(--aria-brand-start),var(--aria-brand-mid),var(--aria-brand-end));-webkit-background-clip:text;background-clip:text;color:transparent}
.studio-hero p{margin:0;color:var(--aria-muted)}
.voice-profile{min-height:220px;padding:1.1rem;border:1px solid var(--aria-border);border-radius:18px;background:var(--aria-surface);
  transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease}
.voice-profile.active{border-color:var(--aria-accent);box-shadow:0 0 0 1px var(--aria-accent),0 14px 36px var(--aria-shadow)}
.voice-profile:hover{transform:translateY(-3px)}
.voice-profile-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem}
.voice-glyph{width:48px;height:48px;display:grid;place-items:center;border-radius:15px;color:var(--aria-accent-text);
  background:linear-gradient(135deg,var(--aria-accent-soft),var(--aria-surface-2))}
.voice-glyph svg{width:24px;height:24px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.voice-badge{font-size:.68rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--aria-accent-text);
  background:var(--aria-accent-soft);padding:.3rem .55rem;border-radius:20px}
.voice-profile h3{margin:0 0 .3rem;font-size:1.15rem;color:var(--aria-text)}
.voice-profile p{min-height:3.5rem;margin:.2rem 0 .75rem;color:var(--aria-muted);font-size:.88rem;line-height:1.5}
.voice-tech{font-size:.75rem;color:var(--aria-faint)}
.studio-selected{margin:1.2rem 0 .7rem;padding:.8rem 1rem;border-left:3px solid var(--aria-accent);border-radius:0 12px 12px 0;
  background:var(--aria-surface-2);color:var(--aria-text)}
@media(prefers-reduced-motion:reduce){.voice-profile{transition:none}.voice-profile:hover{transform:none}}

/* ---- giant mic orb ---- */
.orb-wrap{position:relative;height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center}
.ring{position:absolute;top:50%;left:50%;width:190px;height:190px;margin:-110px 0 0 -95px;border-radius:50%;
  border:2px solid #a78bfa;opacity:0;animation:ring 3.2s ease-out infinite}
.ring.r2{animation-delay:1.05s;border-color:#f0abfc}.ring.r3{animation-delay:2.1s;border-color:#67e8f9}
@keyframes ring{0%{transform:scale(.9);opacity:.75}100%{transform:scale(2.1);opacity:0}}
.orb{position:relative;width:190px;height:190px;border-radius:50%;display:grid;place-items:center;
  background:conic-gradient(from 210deg,#6366f1,#a855f7,#ec4899,#22d3ee,#6366f1);
  box-shadow:0 0 70px #8b5cf6aa,0 0 150px #ec489955,inset 0 0 40px #ffffff44;animation:float 4.5s ease-in-out infinite}
.orb:before{content:"";position:absolute;inset:10px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#2b2f6b,#0c0f26 70%)}
.orb img{position:relative;width:160px;height:160px;object-fit:contain;filter:drop-shadow(0 0 12px #c4b5fd)}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}
.eq{display:flex;gap:5px;height:26px;align-items:flex-end;margin-top:26px}
.eq i{width:5px;border-radius:4px;background:linear-gradient(#a78bfa,#22d3ee);animation:eq 1.1s ease-in-out infinite}
.eq i:nth-child(2n){animation-delay:.2s}.eq i:nth-child(3n){animation-delay:.45s}.eq i:nth-child(5n){animation-delay:.7s}
@keyframes eq{0%,100%{height:5px}50%{height:26px}}
.cue{text-align:center;font-size:1.02rem;opacity:.85;margin-top:2px}
.voice-status{display:flex;align-items:center;justify-content:center;gap:9px;margin:5px 0 0;color:var(--aria-text);font-size:.9rem;font-weight:650}
.voice-status:before{content:"";width:8px;height:8px;border-radius:50%;background:#94a3b8;box-shadow:0 0 0 4px #94a3b820}
.voice-status.listening:before{background:#22d3ee;box-shadow:0 0 0 4px #22d3ee30,0 0 12px #22d3ee}
.voice-status.thinking:before{background:#fbbf24;box-shadow:0 0 0 4px #fbbf2430;animation:pulse 1s infinite}
.voice-status.speaking:before{background:#f0abfc;box-shadow:0 0 0 4px #f0abfc30,0 0 12px #f0abfc}
.voice-status.idle:before{background:#94a3b8}
@keyframes pulse{50%{opacity:.4;transform:scale(.8)}}

/* ---- recorder widget, enlarged and glassy ---- */
[data-testid="stAudioInput"]{zoom:1.25;max-width:520px;margin:0 auto;border-radius:60px;
  background:var(--aria-surface);border:1px solid var(--aria-border);box-shadow:0 8px 24px var(--aria-shadow);padding:2px}
[data-testid="stAudioInput"] button svg{filter:drop-shadow(0 0 6px #a78bfa)}

/* ---- chips ---- */
.chips{text-align:center;margin:14px 0 6px}
.chip{display:inline-block;margin:3px;padding:4px 12px;border-radius:30px;font-size:.78rem;
  background:var(--aria-accent-soft);color:var(--aria-accent-text);border:1px solid var(--aria-border)}
.chip.off{background:var(--aria-surface-2);color:var(--aria-muted);border-color:var(--aria-border)}

/* ---- chat ---- */
[data-testid="stChatMessage"]{background:var(--aria-surface);border:1px solid var(--aria-border);border-radius:20px;
  box-shadow:0 8px 24px var(--aria-shadow);padding:.9rem 1.1rem}
.msg{font-size:1.08rem;line-height:1.6}
[data-testid="stPills"] button{border-radius:30px;background:var(--aria-surface)!important;color:var(--aria-text)!important;border:1px solid var(--aria-border)!important;font-weight:650;opacity:1!important;transition:background .15s ease,border-color .15s ease,transform .15s ease}
[data-testid="stPills"] button:hover{background:var(--aria-surface-2)!important;border-color:var(--aria-accent)!important;transform:translateY(-1px)}
[data-testid="stPills"] button[aria-pressed="true"]{background:var(--aria-accent)!important;color:#fff!important;border:1px solid var(--aria-accent)!important;box-shadow:0 0 0 2px color-mix(in srgb,var(--aria-accent) 25%,transparent),0 5px 18px var(--aria-shadow)}
[data-testid="stPills"] button p{color:inherit!important}

/* ---- login ---- */
[data-testid="stForm"]{background:var(--aria-surface);border:1px solid var(--aria-border);border-radius:26px;padding:26px 26px 14px;
  box-shadow:0 20px 50px var(--aria-shadow)}
[data-testid="stForm"] input{border-radius:14px}
[data-testid="stFormSubmitButton"] button{width:100%;min-height:50px;border:0;border-radius:14px;padding:.75rem 0;font-size:1rem;font-weight:700;
  background:linear-gradient(90deg,#6366f1,#a855f7,#ec4899);color:#fff;box-shadow:0 8px 30px #a855f766}
[data-testid="stFormSubmitButton"] button:hover{filter:brightness(1.12);color:#fff}
.lg-title{text-align:center;margin-top:-6px}
.lg-title h1{font-size:2.6rem;font-weight:800;margin:0;letter-spacing:-.02em;
  background:linear-gradient(90deg,var(--aria-brand-start),var(--aria-brand-mid),var(--aria-brand-end));-webkit-background-clip:text;background-clip:text;color:transparent}
.lg-title p{color:var(--aria-muted);opacity:1;margin:4px 0 14px}
.fine{text-align:center;font-size:.78rem;color:var(--aria-muted);opacity:1;margin-top:8px}
.feat{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:6px 0 16px}
.feat span{font-size:.78rem;padding:4px 12px;border-radius:30px;background:var(--aria-surface-2);border:1px solid var(--aria-border);color:var(--aria-text)}
</style>
"""
CSS = CSS.replace("__ARIA_THEME_VARS__", THEME_VARS)
if not st.session_state.get("auth"):
    CSS = CSS.replace("</style>", """
[data-testid="stTextInput"] [data-baseweb="input"]{background:var(--aria-surface-2)!important;border:1px solid #ffffff!important;border-radius:12px!important;outline:1px solid #ffffff!important;outline-offset:-1px;box-shadow:inset 0 1px 2px #0005!important}
[data-testid="stTextInput"] [data-baseweb="input"]>div{background:var(--aria-surface-2)!important;border:1px solid #ffffff!important;border-radius:11px!important}
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within,[data-testid="stTextInput"] [data-baseweb="input"]>div:focus-within{border-color:#a78bfa!important;outline-color:#a78bfa!important;box-shadow:0 0 0 2px #8b5cf655!important}
[data-testid="stTextInput"] input{background:var(--aria-surface-2)!important;color:var(--aria-text)!important;border:2px solid #fff!important;border-radius:10px!important;min-height:44px!important;box-sizing:border-box!important}
[data-testid="stTextInput"] input::placeholder{color:var(--aria-faint)!important;opacity:1}
[data-testid="stForm"] label{color:var(--aria-text)!important}
[data-testid="stButton"] button{background:var(--aria-surface-2)!important;color:var(--aria-text)!important;border-color:var(--aria-border)!important}
""" + "</style>")
st.markdown(CSS, unsafe_allow_html=True)

MIC_SVG = """<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
<rect x="9" y="2.5" width="6" height="11.5" rx="3" fill="#fff" fill-opacity=".92"/>
<path d="M5.5 11a6.5 6.5 0 0 0 13 0"/><path d="M12 17.5V21"/><path d="M8.5 21h7"/></svg>"""
ROBOT_DATA_URI = "data:image/png;base64," + base64.b64encode(Path(__file__).with_name("aria_robot.png").read_bytes()).decode("ascii")

# ----------------------------------------------------------------------------
# Languages
# ----------------------------------------------------------------------------
# label -> (speech-recognition locale, gTTS code, reply-language key, name for AI prompt)
LANGUAGES = {
    "🇬🇧 English": ("en-US", "en", "en", "English"),
    "🇵🇰 اردو": ("ur-PK", "ur", "ur", "Urdu"),
    "🇮🇳 ਪੰਜਾਬੀ": ("pa-IN", "pa", "pa", "Punjabi (Gurmukhi script)"),
    "🇵🇰 پنجابی": ("ur-PK", "ur", "ur", "Urdu"),  # Shahmukhi: recognised via the Urdu engine
    "🇪🇸 Español": ("es-ES", "es", "es", "Spanish"),
    "🇷🇺 Русский": ("ru-RU", "ru", "ru", "Russian"),
    "🇮🇳 हिन्दी": ("hi-IN", "hi", "en", "Hindi"),
    "🇸🇦 العربية": ("ar-SA", "ar", "en", "Arabic"),
    "🇫🇷 Français": ("fr-FR", "fr", "en", "French"),
    "🇩🇪 Deutsch": ("de-DE", "de", "en", "German"),
}

CUES = {
    "en": "Tap the recorder below and speak", "ur": "نیچے ریکارڈر دبائیں اور بولیں",
    "pa": "ਹੇਠਾਂ ਰਿਕਾਰਡਰ ਦਬਾਓ ਤੇ ਬੋਲੋ", "es": "Pulsa el grabador de abajo y habla",
    "ru": "Нажмите на запись ниже и говорите",
}

T = {
    "en": dict(hi="Hello! I'm Aria, your voice assistant. How can I help?", time="It's {t}.", date="Today is {d}.",
               name="I'm Aria, a voice agent built with Streamlit.", thanks="You're welcome!", bye="Goodbye! Talk soon.",
               help="I can tell the time and date, do quick maths, tell jokes and clean noisy audio.",
               stop="Okay, I'll stay quiet.", zero="I can't divide by zero.", eq="That equals {r}.",
               fb="I heard: {q}. I couldn't find an answer. Sign in with an AI key for full conversation.",
               jokes=["Why do programmers prefer dark mode? Because light attracts bugs.",
                      "Why did the developer go broke? He used up all his cache."]),
    "ur": dict(hi="السلام علیکم! میں آریا ہوں، آپ کا وائس اسسٹنٹ۔ میں آپ کی کیا مدد کر سکتا ہوں؟", time="اس وقت {t} بجے ہیں۔",
               date="آج {d} ہے۔", name="میں آریا ہوں، ایک وائس ایجنٹ۔", thanks="خوش آمدید!", bye="خدا حافظ! پھر ملیں گے۔",
               help="میں وقت اور تاریخ بتا سکتا ہوں، حساب کر سکتا ہوں، لطیفے سنا سکتا ہوں اور شور کم کر سکتا ہوں۔",
               stop="ٹھیک ہے، میں خاموش رہوں گا۔", zero="صفر سے تقسیم نہیں ہو سکتی۔", eq="جواب ہے {r}۔",
               fb="میں نے سنا: {q}۔",
               jokes=["استاد نے پوچھا: بتاؤ سب سے تیز چیز کیا ہے؟ شاگرد بولا: جناب، رزلٹ، کیونکہ آنے سے پہلے ہی سب کو پتا ہوتا ہے!",
                      "مریض نے ڈاکٹر سے کہا: مجھے بھولنے کی بیماری ہے۔ ڈاکٹر نے پوچھا: کب سے؟ مریض بولا: کب سے کیا؟"]),
    "pa": dict(hi="ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਆਰੀਆ ਹਾਂ, ਤੁਹਾਡੀ ਆਵਾਜ਼ ਵਾਲੀ ਸਹਾਇਕ। ਮੈਂ ਕਿਵੇਂ ਮਦਦ ਕਰਾਂ?", time="ਹੁਣ {t} ਵੱਜੇ ਹਨ।",
               date="ਅੱਜ {d} ਹੈ।", name="ਮੈਂ ਆਰੀਆ ਹਾਂ, ਇੱਕ ਵੌਇਸ ਏਜੰਟ।", thanks="ਕੋਈ ਗੱਲ ਨਹੀਂ!", bye="ਅਲਵਿਦਾ! ਫੇਰ ਮਿਲਾਂਗੇ।",
               help="ਮੈਂ ਸਮਾਂ ਤੇ ਤਾਰੀਖ ਦੱਸ ਸਕਦਾ ਹਾਂ, ਹਿਸਾਬ ਕਰ ਸਕਦਾ ਹਾਂ, ਚੁਟਕਲੇ ਸੁਣਾ ਸਕਦਾ ਹਾਂ ਤੇ ਰੌਲਾ ਘਟਾ ਸਕਦਾ ਹਾਂ।",
               stop="ਠੀਕ ਹੈ, ਮੈਂ ਚੁੱਪ ਰਹਾਂਗਾ।", zero="ਸਿਫ਼ਰ ਨਾਲ ਭਾਗ ਨਹੀਂ ਹੋ ਸਕਦਾ।", eq="ਜਵਾਬ ਹੈ {r}।",
               fb="ਮੈਂ ਸੁਣਿਆ: {q}।", jokes=["ਅਧਿਆਪਕ ਨੇ ਪੁੱਛਿਆ: ਸਭ ਤੋਂ ਤੇਜ਼ ਕੀ ਹੈ? ਬੱਚਾ ਬੋਲਿਆ: ਜੀ, ਨਤੀਜਾ, ਆਉਣ ਤੋਂ ਪਹਿਲਾਂ ਹੀ ਸਭ ਨੂੰ ਪਤਾ ਹੁੰਦਾ ਹੈ!"]),
    "es": dict(hi="¡Hola! Soy Aria, tu asistente de voz. ¿En qué puedo ayudarte?", time="Son las {t}.", date="Hoy es {d}.",
               name="Soy Aria, un agente de voz creado con Streamlit.", thanks="¡De nada!", bye="¡Adiós! Hasta pronto.",
               help="Puedo decir la hora y la fecha, hacer cálculos, contar chistes y limpiar el ruido.",
               stop="De acuerdo, me quedo callado.", zero="No se puede dividir entre cero.", eq="El resultado es {r}.",
               fb="Escuché: {q}.", jokes=["¿Por qué los programadores prefieren el modo oscuro? Porque la luz atrae a los bichos.",
                                          "¿Qué le dice un bit a otro? Nos vemos en el bus."]),
    "ru": dict(hi="Здравствуйте! Я Ария, ваш голосовой помощник. Чем могу помочь?", time="Сейчас {t}.", date="Сегодня {d}.",
               name="Я Ария, голосовой агент на Streamlit.", thanks="Пожалуйста!", bye="До свидания! До скорой встречи.",
               help="Я могу назвать время и дату, посчитать, рассказать анекдот и убрать шум.",
               stop="Хорошо, молчу.", zero="На ноль делить нельзя.", eq="Получается {r}.",
               fb="Я услышала: {q}.", jokes=["Почему программисты любят тёмную тему? Потому что свет привлекает баги.",
                                            "Программист ушёл в магазин за хлебом и до сих пор в цикле."]),
}


# ----------------------------------------------------------------------------
# Login (OpenAI or Anthropic key)
# ----------------------------------------------------------------------------
ss = st.session_state
ss.setdefault("auth", None)  # {"name","key","mode","provider"}
ss.setdefault("nav_page", "Voice Chat")
ss.setdefault("pref_language_choice", next(iter(LANGUAGES)))
ss.setdefault("agent_name_pref", "Irfan's Voice Agent")
ss.setdefault("pref_voice_category", "Female")
ss.setdefault("pref_tts_voice", "nova")
ss.setdefault("pref_voice_lang", "")
ss.setdefault("pref_voice_pitch", 1.0)
if "voice_category" in ss:  # discard stale selection from the former session-state widget
    del ss["voice_category"]
    ss.pref_voice_category = "Female"


def validate_key(key):
    """Returns (ok, message, provider). Auto-detects the provider; uses a free list-models call."""
    if key.startswith("sk-ant-"):
        provider, url, hdr = "anthropic", "https://api.anthropic.com/v1/models", {"x-api-key": key, "anthropic-version": "2023-06-01"}
    elif key.startswith("sk-"):
        provider, url, hdr = "openai", "https://api.openai.com/v1/models", {"Authorization": f"Bearer {key}"}
    else:
        return False, "That doesn't look like an OpenAI (sk-…) or Anthropic (sk-ant-…) API key.", None
    try:
        r = requests.get(url, headers=hdr, timeout=15)
    except Exception as e:
        return False, f"Couldn't reach the provider ({type(e).__name__}). Check your connection and try again.", None
    if r.status_code == 200:
        return True, "", provider
    if r.status_code in (401, 403):
        return False, "The API key was rejected. Please check it and try again.", None
    return False, f"The provider returned status {r.status_code}. Check your billing/quota and try again.", None


def login_screen():
    st.markdown(
        f'<div class="orb-wrap" style="height:260px"><div class="ring"></div><div class="ring r2"></div>'
        f'<div class="ring r3"></div><div class="orb"><img src="{ROBOT_DATA_URI}" alt="Irfan Voice Studio assistant"></div></div>'
        f'<div class="lg-title"><h1>Welcome to {html.escape(ss.get("agent_name_pref") or "Irfan's Voice Agent")}</h1><p>Your multilingual voice agent</p></div>'
        '<div class="feat"><span>🎙️ Voice in</span><span>🔇 Noise cancellation</span>'
        '<span>🌍 10 languages</span><span>🔊 Voice out</span></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.6, 1])
    with mid:
        with st.form("login", clear_on_submit=False):
            name = st.text_input("Your name", placeholder="e.g. Ayesha")
            agent_name_input = st.text_input("Voice agent name", value=ss.get("agent_name_pref") or "Irfan's Voice Agent",
                                             key="login_agent_name", placeholder="e.g. Irfan's voice agent",
                                             help="Leave blank to use your name, followed by ‘voice agent’. You can choose any name.")
            key = st.text_input("API key (OpenAI or Anthropic)", type="password", placeholder="sk-…",
                                help="Paste your OpenAI key (sk-…) or Anthropic key (sk-ant-…). The provider is detected automatically.")
            submit_cols = st.columns([1, 2, 1])
            with submit_cols[1]:
                go = st.form_submit_button("Sign in  →", use_container_width=True)
        if go:
            if not key.strip():
                st.error("Please enter your API key, or continue as a guest below.")
            else:
                with st.spinner("Verifying your key…"):
                    ok, msg, prov = validate_key(key.strip())
                if ok:
                    user_name = name.strip() or "Friend"
                    chosen_agent_name = agent_name_input.strip() or f"{user_name}'s Voice Agent"
                    ss.agent_name_pref = chosen_agent_name
                    ss.auth = {"name": user_name, "agent_name": chosen_agent_name,
                               "key": key.strip(), "mode": "ai", "provider": prov}
                    st.rerun()
                else:
                    st.error(msg)
        if st.button("Continue as guest (free mode, basic answers)", use_container_width=True):
            ss.agent_name_pref = ss.get("agent_name_pref") or "Irfan's Voice Agent"
            ss.auth = {"name": "Guest", "agent_name": ss.agent_name_pref,
                       "key": None, "mode": "guest", "provider": None}
            st.rerun()
        st.markdown('<div class="fine">🔒 Your key is used for this session and passed to the browser voice component to make provider requests. Do not use a shared or untrusted deployment.</div>',
                    unsafe_allow_html=True)


if not ss.auth:
    login_screen()
    st.stop()
ss.auth.setdefault("agent_name", ss.get("agent_name_pref") or f"{ss.auth.get('name', 'Irfan')}'s Voice Agent")
ss.agent_name_pref = ss.auth["agent_name"]
agent_name = ss.auth["agent_name"]


COMPONENT = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--aria-text);background:transparent}
.stage{display:flex;flex-direction:column;align-items:center}
.orb-wrap{position:relative;height:270px;width:100%;display:flex;align-items:center;justify-content:center}
.ring{position:absolute;top:50%;left:50%;width:190px;height:190px;margin:-95px 0 0 -95px;border-radius:50%;border:2px solid #a78bfa;opacity:0}
.ring.r2{border-color:#f0abfc;animation-delay:1.05s!important}.ring.r3{border-color:#67e8f9;animation-delay:2.1s!important}
.listening .ring,.speaking .ring{animation:ring 3.2s ease-out infinite}
@keyframes ring{0%{transform:scale(.9);opacity:.75}100%{transform:scale(2.1);opacity:0}}
.orb{position:relative;width:190px;height:190px;border-radius:50%;border:0;cursor:pointer;display:grid;place-items:center;padding:0;
  background:conic-gradient(from 210deg,#6366f1,#a855f7,#ec4899,#22d3ee,#6366f1);
  box-shadow:0 0 60px #8b5cf6aa,0 0 130px #ec489955,inset 0 0 40px #ffffff44;transition:box-shadow .3s,filter .3s;transform:scale(var(--s,1))}
.orb:before{content:"";position:absolute;inset:10px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#2b2f6b,#0c0f26 70%)}
.orb img{position:relative;width:174px;height:174px;object-fit:contain;filter:drop-shadow(0 0 12px #c4b5fd);pointer-events:none}
.idle .orb{filter:saturate(.55) brightness(.85)}
.listening .orb{box-shadow:0 0 70px #22d3eeaa,0 0 150px #6366f188,inset 0 0 40px #ffffff44}
.thinking .orb{animation:think 1s ease-in-out infinite alternate}
@keyframes think{from{filter:brightness(.8)}to{filter:brightness(1.3)}}
.speaking .orb{background:conic-gradient(from 210deg,#ec4899,#f97316,#a855f7,#ec4899);box-shadow:0 0 80px #ec4899cc,0 0 160px #f9731666,inset 0 0 40px #ffffff44}
canvas{width:100%;max-width:520px;height:54px}
#label{font-weight:600;font-size:1.05rem;margin-top:4px;text-align:center}
#cap{min-height:28px;margin:8px auto 0;max-width:640px;opacity:1;text-align:center;padding:5px 12px;border-radius:12px;background:var(--aria-surface-2);color:var(--aria-text)}
#applied{font-size:.75rem;opacity:.55;margin-top:2px}
.conversation{width:min(100%,720px);margin-top:8px;border:1px solid var(--aria-border);background:var(--aria-surface);border-radius:18px;padding:10px 12px;box-shadow:0 8px 24px var(--aria-shadow)}
.conversation-head{display:flex;justify-content:space-between;align-items:center;padding:0 2px 8px;color:var(--aria-muted);font-size:.82rem;font-weight:700;letter-spacing:.03em}
.conversation-head button{border:0;background:transparent;color:var(--aria-accent-text);padding:5px 9px;border-radius:12px;cursor:pointer;font:inherit;font-size:.78rem}
.conversation-head button:hover{background:var(--aria-accent-soft)}
#log{height:230px;overflow-y:auto;display:flex;flex-direction:column;gap:10px;padding:8px 5px;scroll-behavior:smooth}
.m{max-width:88%;padding:10px 14px;border-radius:16px;font-size:1rem;line-height:1.55;border:1px solid var(--aria-border);overflow-wrap:anywhere;color:var(--aria-text)}
.m.u{align-self:flex-end;background:var(--aria-user-bubble);border-bottom-right-radius:5px}
.m.a{align-self:flex-start;background:var(--aria-assistant-bubble);border-bottom-left-radius:5px}
.role{display:block;font-size:.7rem;font-weight:700;color:var(--aria-muted);margin-bottom:3px;letter-spacing:.04em}
.message-text{white-space:pre-wrap}
.sources{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;font-size:.75rem}
.sources-label{color:var(--aria-muted);font-weight:650}
.sources a{color:var(--aria-accent-text);text-decoration:underline;text-underline-offset:2px}
.sources a:hover{color:var(--aria-accent)}
.m.cut{opacity:.6;border-style:dashed}.m.cut:after{content:"  ✂ interrupted";font-size:.75rem;color:#f0abfc}
.m.hint{font-size:.85rem;opacity:.75}
#note{min-height:20px;font-size:.85rem;color:var(--aria-muted);text-align:center;padding:0 14px;margin-top:2px}
.nolog #log{display:none}
.nolog .conversation{display:none}
.actions{display:flex;justify-content:center;align-items:center;gap:9px;flex-wrap:wrap;margin:10px auto 5px}
.actions button,.text-entry button{border:1px solid var(--aria-border);background:var(--aria-surface-2);color:var(--aria-text);padding:8px 15px;border-radius:24px;cursor:pointer;font:inherit;font-size:.86rem;transition:background .15s,border-color .15s}
.actions button:hover,.text-entry button:hover{background:var(--aria-accent-soft);border-color:var(--aria-accent)}
.actions button.primary,.text-entry button{background:var(--aria-accent);border-color:var(--aria-accent);color:#fff}
.actions button[aria-pressed="true"]{background:#7f1d1d;border-color:#f87171}
.actions button:disabled{opacity:.45;cursor:not-allowed}
.text-entry{width:min(100%,720px);display:flex;gap:8px;margin:4px auto 12px}
.text-entry input{min-width:0;flex:1;border:1px solid var(--aria-border);background:var(--aria-input);color:var(--aria-text);border-radius:24px;padding:9px 14px;font:inherit;outline:none}
.text-entry input:focus{border-color:var(--aria-accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--aria-accent) 24%,transparent)}
.text-entry input::placeholder{color:var(--aria-faint);opacity:1}
@media(max-width:560px){.orb-wrap{height:230px}.orb{width:164px;height:164px}.orb img{width:150px;height:150px}.conversation{padding:8px}.m{max-width:95%}.actions button{padding:8px 12px}}
</style></head>
<body class="__THEME_CLASS__" style="__ARIA_THEME_VARS__">
<div id="app" class="idle"><div class="stage">
  <div class="orb-wrap"><div class="ring"></div><div class="ring r2"></div><div class="ring r3"></div>
    <button class="orb" id="orb" aria-label="Start or stop the conversation">
      <img src="__ROBOT_IMAGE__" alt="Irfan Voice Studio assistant">
    </button></div>
  <canvas id="cv" aria-hidden="true"></canvas>
  <div id="label" class="voice-status idle" role="status" aria-live="polite"></div>
  <div id="cap" aria-live="polite" aria-label="Live transcript"></div><div id="note"></div><div id="applied"></div>
  <div class="actions" aria-label="Microphone and reply controls">
    <button id="muteb" type="button" aria-pressed="false">Mute mic</button>
    <button id="stopb" type="button" class="primary">Stop reply</button>
  </div>
  <section class="conversation" aria-label="Conversation transcript">
    <div class="conversation-head"><span>Conversation</span><button id="clr" type="button">Clear chat</button></div>
    <div id="log" aria-live="polite" aria-relevant="additions text"></div>
  </section>
  <form class="text-entry" id="textform" aria-label="Send a text message">
    <input id="textinput" type="text" autocomplete="off" placeholder="Type a message to the assistant…" aria-label="Message the assistant">
    <button type="submit" class="primary">Send</button>
  </form>
</div>
</div>

<script>
const C=__CONFIG__;
try{const saved=JSON.parse(localStorage.getItem('aria_voice_studio_v1')||'{}');
  C.voiceCategory=saved.category||C.voiceCategory;C.ttsVoice=saved.voiceId||C.ttsVoice;
  C.ttsVoice=saved.manualVoice?C.ttsVoice:(C.voiceCategory==='Female'?'nova':C.voiceCategory==='Male'?'onyx':C.ttsVoice);
  C.voiceLocale=saved.voiceLocale||C.lang;C.voiceTtsLang=saved.voiceTtsLang||C.ttsLang;
  C.browserVoice=saved.browserName||'';C.browserVoiceLang=saved.browserLang||'';
  if(Number.isFinite(Number(saved.rate)))C.rate=Number(saved.rate);
  if(Number.isFinite(Number(saved.pitch)))C.voicePitch=Number(saved.pitch);
}catch(e){}
const $=id=>document.getElementById(id);
const app=$('app'),log=$('log'),cap=$('cap'),label=$('label'),orb=$('orb'),cv=$('cv'),g=cv.getContext('2d'),L=C.ui;
let state='idle',active=false,stream=null,actx=null,an=null,td=null,fd=null,rec=null,muted=false;
let hist=[],ctrl=null,ttsCtrl=null,audioEl=null,audioURL=null,curText='',spokenIdx=0,carry='',vadMs=0,voiceGateUntil=0,lastT=performance.now(),lv=0,spkId=0,sid=0,lastBot=null,hinted=false,responseStartedAt=0,activePlaybackEngine='',playbackAudioStarted=false,lastSpokenText='',speechEchoUntil=0;
const STOP=/^\s*(stop|cancel|quiet|be quiet|enough|стоп|хватит|тихо|para|basta|silencio|رکو|بس|خاموش|ਰੁਕੋ|ਬੱਸ|चुप)/;
const norm=s=>s.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu,' ').split(/\s+/).filter(Boolean);
const cut=(t,n)=>n>=t.length?t:t.slice(0,n).replace(/\s+\S*$/,'').trim();

let awake=!C.wake,awakeTimer=null;
const WAKE=/\b(hey|ok|okay|hi|oye|hola)\s+(irfan|irfaan|aria|area|arya|ariya)\b|^\s*(irfan|irfaan|aria|arya|ariya)\b|عرفان|آریا|ария|ਆਰੀਆ/i;
function setState(s){state=s;if(s!=='speaking'){vadMs=0;voiceGateUntil=0}app.className=s+(C.showText?'':' nolog');label.className='voice-status '+s;label.textContent=muted&&s==='listening'?'Microphone muted':((s==='listening'&&C.wake&&!awake)?L.sleeping:L[s]);$('muteb').disabled=!active;$('stopb').disabled=s!=='speaking'&&s!=='thinking'}
function playbackDiag(event,id=spkId,details={}){console.info('[ARIA playback]',{event,responseId:id,engine:activePlaybackEngine,elapsedMs:responseStartedAt?Math.round(performance.now()-responseStartedAt):0,queueLength:audioEl?1:0,...details})}
function touchAwake(){if(!C.wake)return;awake=true;clearTimeout(awakeTimer);awakeTimer=setTimeout(()=>{if(state==='listening'){awake=false;setState('listening')}else touchAwake()},C.awakeMs)}
function note(t){$('note').textContent=t}
function addMsg(who,text,cls,citations=[]){if(cls==='hint'&&!C.showText)note(text);const d=document.createElement('div');d.className='m '+who+(cls?' '+cls:'');d.dir='auto';const role=document.createElement('span');role.className='role';role.textContent=who==='u'?'You':'Assistant';const body=document.createElement('div');body.className='message-text';body.textContent=text;body.dir='auto';d.append(role,body);if(who==='a'&&citations.length){const sources=document.createElement('div');sources.className='sources';const label=document.createElement('span');label.className='sources-label';label.textContent='Sources:';sources.append(label);citations.slice(0,3).forEach(c=>{const a=document.createElement('a');a.href=c.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=c.title||new URL(c.url).hostname;sources.append(a)});d.append(sources);if(!C.showText)note('Sources: '+citations.slice(0,3).map(c=>c.title||new URL(c.url).hostname).join(' · '))}log.appendChild(d);log.scrollTop=log.scrollHeight;return d}
function fitCanvas(){const r=cv.getBoundingClientRect(),dpr=window.devicePixelRatio||1;cv.width=Math.max(1,Math.floor(r.width*dpr));cv.height=Math.max(1,Math.floor(r.height*dpr));g.setTransform(dpr,0,0,dpr,0,0)}
new ResizeObserver(fitCanvas).observe(cv);window.addEventListener('resize',fitCanvas);fitCanvas();
function drawWave(){
  requestAnimationFrame(drawWave);
  const now=performance.now(),r=cv.getBoundingClientRect(),W=r.width,H=r.height;if(!W||!H)return;
  if(active&&an&&td){an.getByteTimeDomainData(td);let sum=0;for(const v of td){const x=(v-128)/128;sum+=x*x}const rms=Math.sqrt(sum/td.length);lv=lv*.72+rms*.28;
    const dt=now-lastT;lastT=now;const thr=0.09-0.007*C.sens;
    if(state==='speaking'){if(rms>thr)vadMs+=dt;else vadMs=Math.max(0,vadMs-dt);if(vadMs>=C.vadHold){vadMs=0;if(now>voiceGateUntil){voiceGateUntil=now+1500;playbackDiag('voice-activity-gate-open',spkId,{sensitivity:C.sens})}}}else{vadMs=0;voiceGateUntil=0}
    an.getByteFrequencyData(fd);
  }else{lv*=.9;lastT=now}
  orb.style.setProperty('--s',(1+Math.min(lv*2.2,.22)).toFixed(3));
  g.clearRect(0,0,W,H);const n=Math.max(20,Math.floor(W/11)),w=W/n,t=now/300,gr=g.createLinearGradient(0,0,W,0);gr.addColorStop(0,'#6366f1');gr.addColorStop(.5,'#ec4899');gr.addColorStop(1,'#22d3ee');g.fillStyle=gr;
  for(let i=0;i<n;i++){let a=active&&fd?fd[Math.floor(i/n*fd.length*.6)]/255:0;if(state==='idle')a=.035+.05*Math.abs(Math.sin(t*.65+i*.24));else if(state==='thinking')a=.08+.35*Math.abs(Math.sin(t+i*.22));else if(state==='speaking')a=.15+.55*Math.abs(Math.sin(t+i*.4))*Math.abs(Math.cos(t*.6+i*.23));else if(state==='listening')a=Math.max(a,.06+.16*Math.abs(Math.sin(t+i*.22)));const h=Math.max(2,a*H*.95);g.beginPath();g.roundRect(i*w+1,(H-h)/2,Math.max(1,w-2),h,4);g.fill()}
}
drawWave();
setState('idle');

/* ---------------- microphone, cancellation, level meter ---------------- */
async function start(){
  try{
    stream=await navigator.mediaDevices.getUserMedia({audio:{noiseSuppression:C.ns,echoCancellation:C.ec,autoGainControl:C.ag}});
  }catch(e){addMsg('a',L.denied,'hint');return}
  actx=new (window.AudioContext||window.webkitAudioContext)();actx.resume();
  const src=actx.createMediaStreamSource(stream);an=actx.createAnalyser();an.fftSize=1024;
  td=new Uint8Array(an.fftSize);fd=new Uint8Array(an.frequencyBinCount);src.connect(an);
  const s=stream.getAudioTracks()[0].getSettings();
  $('applied').textContent='noise '+(s.noiseSuppression?'✓':'✗')+' · echo '+(s.echoCancellation?'✓':'✗')+' · gain '+(s.autoGainControl?'✓':'✗');
  active=true;
  if(!startRec()){stop();return}
  lastT=performance.now();
  if(C.wake){setState('listening')}else botSay(C.ui.ready);
}
function setMuted(value){
  muted=value;if(stream)stream.getAudioTracks().forEach(t=>t.enabled=!muted);
  $('muteb').textContent=muted?'Unmute mic':'Mute mic';$('muteb').setAttribute('aria-pressed',String(muted));
  if(muted){try{rec&&rec.stop()}catch(_){}}else if(active)startRec();
  if(state==='listening')setState('listening');
}
function stop(){
  active=false;muted=false;try{rec&&rec.stop()}catch(_){}
  if(stream)stream.getTracks().forEach(t=>t.stop());
  try{actx&&actx.close()}catch(_){}
  stopSpeaking('session-stop');sid++;if(ctrl){ctrl.abort();ctrl=null}
  $('muteb').textContent='Mute mic';$('muteb').setAttribute('aria-pressed','false');cap.textContent='';setState('idle');
}

/* ---------------- listening (always on, even while Aria talks) ---------------- */
function startRec(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){addMsg('a',L.nosr,'hint');return false}
  const recognition=new SR();rec=recognition;recognition.lang=C.lang;recognition.continuous=true;recognition.interimResults=true;
  recognition.onresult=onResult;
  recognition.onerror=e=>{if(e.error==='not-allowed'||e.error==='service-not-allowed'){addMsg('a',L.denied,'hint');stop()}};
  recognition.onend=()=>{if(active&&!muted&&rec===recognition)setTimeout(()=>{if(active&&!muted&&rec===recognition)try{recognition.start()}catch(_){}},250)};
  try{recognition.start()}catch(_){}
  return true;
}
function isEcho(h){                            // ignore Aria's audio leaking into the microphone
  const duringPlayback=state==='speaking'&&!!curText;
  const ref=duringPlayback?curText:(performance.now()<=speechEchoUntil?lastSpokenText:'');
  if(!ref)return false;
  const set=new Set(norm(ref)),w=norm(h);
  return w.length>0&&w.every(x=>set.has(x))&&(duringPlayback||w.length>1);
}
function onResult(e){
  let interim='',fin='';
  for(let i=e.resultIndex;i<e.results.length;i++){const r=e.results[i];if(r.isFinal)fin+=r[0].transcript;else interim+=r[0].transcript}
  const heard=(fin||interim).trim();if(!heard||isEcho(heard))return;
  if(state==='speaking'){
    const recognizedSpeech=!!fin.trim(),energyConfirmed=performance.now()<=voiceGateUntil;
    if(recognizedSpeech&&energyConfirmed)bargeIn();
    else{cap.textContent=heard;return}          // require speech recognition and microphone energy before interrupting
  }else if(state==='thinking')interruptThinking();  // still talking while Aria was thinking: wait for the rest
  if(!C.wake||awake||WAKE.test(heard))cap.textContent=heard;
  if(fin.trim())handleUser(fin.trim());
}

/* ---------------- interruption handling ---------------- */
function bargeIn(){
  if(state!=='speaking')return;
  playbackDiag('interrupted');
  const spoken=stopSpeaking('recognized-interruption');
  hist.push({role:'assistant',content:(spoken||'(nothing yet)')+' … [interrupted by the user]'});
  if(lastBot)lastBot.classList.add('cut');
  curText='';setState('listening');
}
function interruptThinking(){
  sid++;if(ctrl){ctrl.abort();ctrl=null}
  const last=hist[hist.length-1];
  if(last&&last.role==='user'){carry=last.content;hist.pop()}   // merge the earlier words with the new ones
  setState('listening');
}
function handleUser(text){
  cap.textContent='';
  if(C.wake&&!awake){
    if(!WAKE.test(text))return;                 // asleep: ignore everything except the wake word
    text=text.replace(WAKE,'').replace(/^[\s,.!?]+/,'').trim();
    awake=true;touchAwake();
    if(!text){botSay(C.ui.yes);return}
  }
  touchAwake();
  if(STOP.test(text.toLowerCase())){addMsg('u',text);carry='';setState('listening');return}
  addMsg('u',text);
  const full=carry?carry+' '+text:text;carry='';
  hist.push({role:'user',content:full});
  ask();
}

/* ---------------- thinking ---------------- */
function merge(h){
  const out=[];for(const m of h){if(out.length&&out[out.length-1].role===m.role)out[out.length-1].content+=' '+m.content;else out.push({role:m.role,content:m.content})}
  while(out.length&&out[0].role!=='user')out.shift();return out;
}
async function ask(){
  setState('thinking');const my=++sid;ctrl=new AbortController();let reply,citations=[];
  try{const result=await getReply(ctrl.signal);if(typeof result==='string')reply=result;else{reply=result.text;citations=result.citations||[]}}
  catch(e){if(e.name==='AbortError'||my!==sid)return;reply=L.err+' ('+e.message+')';hist.pop()}
  if(my!==sid)return;
  ctrl=null;botSay(reply,citations);
}
async function getReply(signal){
  if(!C.provider)return await local(hist[hist.length-1].content,signal);
  const msgs=merge(hist.slice(-12));
  if(C.provider==='openai'){
    const r=await fetch('https://api.openai.com/v1/responses',{method:'POST',signal,headers:{'Authorization':'Bearer '+C.key,'Content-Type':'application/json'},
      body:JSON.stringify({model:C.oaModel,instructions:C.system,input:msgs,max_output_tokens:260,reasoning:{effort:'low'},
        tools:[{type:'web_search'}],tool_choice:'auto',max_tool_calls:1})});
    if(!r.ok)throw new Error('OpenAI '+r.status);
    const data=await r.json(),parts=[],citations=[];
    for(const item of data.output||[])if(item.type==='message')for(const part of item.content||[])if(part.type==='output_text'){
      if(part.text)parts.push(part.text);
      for(const a of part.annotations||[])if(a.type==='url_citation'&&a.url)citations.push({url:a.url,title:a.title||''});
    }
    const unique=[...new Map(citations.map(c=>[c.url,c])).values()];
    const text=parts.join('\n').trim();if(!text)throw new Error('OpenAI returned no text');
    return {text,citations:unique};
  }
  const r=await fetch('https://api.anthropic.com/v1/messages',{method:'POST',signal,headers:{'x-api-key':C.key,'anthropic-version':'2023-06-01','anthropic-dangerous-direct-browser-access':'true','content-type':'application/json'},
    body:JSON.stringify({model:C.anModel,max_tokens:260,system:C.system,messages:msgs,
      tools:[{type:'web_search_20250305',name:'web_search',max_uses:1}]})});
  if(!r.ok)throw new Error('Anthropic '+r.status);
  const data=await r.json(),parts=[],citations=[];
  for(const block of data.content||[]){
    if(block.type==='text'&&block.text)parts.push(block.text);
    for(const c of block.citations||[])if(c.url)citations.push({url:c.url,title:c.title||''});
    if(block.type==='web_search_tool_result')for(const c of block.content||[])if(c.url)citations.push({url:c.url,title:c.title||''});
  }
  const unique=[...new Map(citations.map(c=>[c.url,c])).values()];
  const text=parts.join('\n').trim();if(!text)throw new Error('Anthropic returned no text');
  return {text,citations:unique};
}
/* guest mode: basic intents + Wikipedia */
const KW={hi:['hello','hi','hey','hola','привет','здравствуйте','سلام','ہیلو','ਸਤ ਸ੍ਰੀ ਅਕਾਲ','ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ','नमस्ते'],
 time:['time','hora','время','который час','کتنے بجے','وقت','ਸਮਾਂ','ਕਿੰਨੇ ਵੱਜੇ','समय'],
 date:['date','today','what day','fecha','hoy','дата','сегодня','تاریخ','آج','ਤਾਰੀਖ','ਅੱਜ','तारीख'],
 name:['your name','who are you','cómo te llamas','как тебя зовут','آپ کا نام','ਤੁਹਾਡਾ ਨਾਮ'],
 joke:['joke','chiste','анекдот','لطیفہ','ਚੁਟਕਲਾ'],thanks:['thank','gracias','спасибо','شکریہ','ਧੰਨਵਾਦ'],
 bye:['bye','goodbye','adiós','пока','خدا حافظ','ਅਲਵਿਦਾ'],help:['help','ayuda','помощь','مدد','ਮਦਦ']};
async function local(q,signal){
  const t=q.toLowerCase(),w=t.split(/[\s,.!?؟۔]+/),T=C.tr;
  const has=k=>KW[k].some(x=>x.length<=3?w.includes(x):t.includes(x));
  for(const k of ['hi','time','date','name','joke','thanks','bye','help']){
    if(has(k)){
      if(k==='time')return T.time.replace('{t}',new Date().toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}));
      if(k==='date')return T.date.replace('{d}',new Date().toLocaleDateString(C.lang,{weekday:'long',year:'numeric',month:'long',day:'numeric'}));
      if(k==='joke')return T.jokes[Math.floor(Math.random()*T.jokes.length)];
      return T[k];
    }
  }
  const m=t.replace(/times|multiplied by|×/g,'*').replace(/plus/g,'+').replace(/minus/g,'-').replace(/divided by|÷/g,'/').match(/(-?\d+(?:\.\d+)?)\s*([+\-*x\/])\s*(-?\d+(?:\.\d+)?)/);
  if(m){const a=+m[1],b=+m[3],o=m[2];if(o==='/'&&b===0)return T.zero;const r={'+':a+b,'-':a-b,'*':a*b,'x':a*b,'/':a/b}[o];return T.eq.replace('{r}',String(Math.round(r*1e6)/1e6))}
  try{
    const s=q.replace(/[?.!؟]+$/,'').replace(/^\s*(please\s+)?(tell me (about|who|what)|what('s| is| are| was)|who('s| is| was| are)|where('s| is)|define|explain|the|a|an)\s+/i,'');
    const j=await (await fetch(`https://${C.wiki}.wikipedia.org/w/api.php?action=query&list=search&srsearch=${encodeURIComponent(s)}&format=json&srlimit=1&origin=*`,{signal})).json();
    const h=j.query&&j.query.search[0];
    if(h){const p=await (await fetch(`https://${C.wiki}.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(h.title)}`,{signal})).json();
      if(p.extract)return p.extract.split(/(?<=[.!?۔।])\s+/).slice(0,2).join(' ').slice(0,450)}
  }catch(e){if(e.name==='AbortError')throw e}
  return T.fb.replace('{q}',q);
}

/* ---------------- speaking ---------------- */
function botSay(text,citations=[]){note('');lastBot=addMsg('a',text,null,citations);speak(text)}
function speak(text){
  curText=text;spokenIdx=0;responseStartedAt=performance.now();playbackAudioStarted=false;const id=++spkId;
  activePlaybackEngine=C.provider==='openai'&&C.voiceCategory!=='Childlike synthetic'?'openai-tts-1':'browser-speech';
  setState('speaking');playbackDiag('response-start',id,{characters:text.length});
  if(!C.speak)return done(id);
  if(activePlaybackEngine==='openai-tts-1')openaiTTS(text,id);else browserTTS(text,id);
}
function done(id,outcome='complete'){if(id!==spkId||state!=='speaking')return;if(playbackAudioStarted){lastSpokenText=curText;speechEchoUntil=performance.now()+1600}playbackAudioStarted=false;playbackDiag(outcome==='complete'?'response-complete':'response-partial',id);hist.push({role:'assistant',content:curText});curText='';touchAwake();setState('listening')}
function browserSpeechSegments(text){
  try{if(typeof Intl.Segmenter==='function')return Array.from(new Intl.Segmenter(C.voiceLocale||C.lang,{granularity:'sentence'}).segment(text),x=>({start:x.index,end:x.index+x.segment.length}))}catch(_){}
  const protectedText=text.replace(/(\d)\.(?=\d)/g,'$1\uE000').replace(/\b((?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|p\.m|a\.m|U\.S|U\.K))\./gi,'$1\uE001');
  const units=[];let start=0;const boundary=/[.!?\u3002\uFF01\uFF1F\u061F\u06D4\u0964\u0965]+["'\u201D\u2019)]*(?:\s+|$)/gu;let m;
  while((m=boundary.exec(protectedText))){const end=boundary.lastIndex;if(end>start){units.push({start,end});start=end}}
  if(start<text.length)units.push({start,end:text.length});return units.length?units:[{start:0,end:text.length}];
}
function browserSpeechChunks(text,max=220,min=75){
  const units=browserSpeechSegments(text),chunks=[];let start=null,end=null;
  const flush=()=>{if(start!==null&&end>start)chunks.push({start,end,text:text.slice(start,end)});start=null;end=null};
  for(const unit of units){
    if(unit.end-unit.start>max){flush();let partStart=unit.start;
      while(unit.end-partStart>max){let cutAt=text.lastIndexOf(' ',partStart+max);if(cutAt<=partStart)cutAt=text.indexOf(' ',partStart+max);if(cutAt<0||cutAt>=unit.end)break;chunks.push({start:partStart,end:cutAt,text:text.slice(partStart,cutAt)});partStart=cutAt}
      if(partStart<unit.end){start=partStart;end=unit.end;flush()}continue;
    }
    if(start===null){start=unit.start;end=unit.end}
    else if(unit.end-start<=max)end=unit.end;
    else{flush();start=unit.start;end=unit.end}
  }
  flush();
  if(chunks.length>1&&chunks[chunks.length-1].text.trim().length<min){const last=chunks.pop(),prev=chunks[chunks.length-1];prev.end=last.end;prev.text=text.slice(prev.start,last.end)}
  return chunks.length?chunks:[{start:0,end:text.length,text}];
}
function browserTTS(text,id){
  const vs=speechSynthesis.getVoices(),p=(C.voiceLocale||C.lang).toLowerCase();
  const local=vs.filter(v=>v.lang.toLowerCase()===p||v.lang.toLowerCase().replace('_','-').startsWith(C.voiceTtsLang||C.ttsLang));
  const femaleName=/\b(female|zira|samantha|victoria|karen|moira|tessa|fiona|susan|joanna|ava|allison|salli|kendra|kimberly|ivy|aria|jenny|hazel|linda|amy|emma|olivia|sara|catrina|heera|raveena|veena|siri female|google.*female)\b/i;
  const maleName=/\b(male|david|mark|george|james|daniel|fred|guy|richard|tom|lee|oliver|aaron|gordon|john|michael|paul|ravi|heami|google.*male)\b/i;
  const chosen=vs.find(v=>v.name===C.browserVoice&&v.lang===C.browserVoiceLang);
  const v=chosen||(C.voiceCategory==='Male'?local.find(v=>maleName.test(v.name)):
    C.voiceCategory==='Female'?local.find(v=>femaleName.test(v.name)):
    local[0]||vs.find(v=>v.lang.toLowerCase()===p));
  if(!v&&(C.voiceCategory==='Female'||C.voiceCategory==='Male')){note('No '+C.voiceCategory.toLowerCase()+' browser voice is identified for this language. Choose an installed voice in Voice Studio.');playbackDiag('voice-unavailable',id);return done(id,'partial')}
  if(!v&&(C.voiceTtsLang||C.ttsLang)!=='en'){note(text);if(!hinted){hinted=true;addMsg('a',L.novoice,'hint')}playbackDiag('voice-unavailable',id);return done(id,'partial')}
  const chunks=browserSpeechChunks(text),pitch=C.voiceCategory==='Childlike synthetic'?Math.max(1.35,Number(C.voicePitch)||1.55):(Number(C.voicePitch)||1);
  let index=0,retries=0,chunkAttempt=0;
  activePlaybackEngine=activePlaybackEngine==='browser-speech-fallback'?'browser-speech-fallback':'browser-speech';
  playbackDiag('tts-request-start',id,{sequence:1,total:chunks.length,queueLength:chunks.length});
  speechSynthesis.cancel();
  const playNext=()=>{
    if(id!==spkId||state!=='speaking')return;
    if(index>=chunks.length){playbackDiag('playback-complete',id,{sequence:chunks.length,total:chunks.length,queueLength:0});return done(id)}
    const chunk=chunks[index],sequence=index+1,attempt=++chunkAttempt,u=new SpeechSynthesisUtterance(chunk.text);u.lang=C.voiceLocale||C.lang;u.rate=C.rate;u.pitch=pitch;if(v)u.voice=v;
    playbackDiag('chunk-start',id,{sequence,total:chunks.length,attempt,queueLength:chunks.length-index});
    u.onboundary=e=>{if(id===spkId&&attempt===chunkAttempt)spokenIdx=chunk.start+e.charIndex};
    u.onstart=()=>{if(id===spkId&&attempt===chunkAttempt){playbackAudioStarted=true;playbackDiag('playback-start',id,{sequence,total:chunks.length,attempt})}};
    u.onend=()=>{if(id!==spkId||attempt!==chunkAttempt)return;spokenIdx=chunk.end;playbackDiag('chunk-complete',id,{sequence,total:chunks.length,queueLength:chunks.length-index-1});index++;retries=0;playNext()};
    u.onerror=e=>{if(id!==spkId||attempt!==chunkAttempt)return;playbackDiag('chunk-failed',id,{sequence,total:chunks.length,error:e.error||'speech-synthesis-error',attempt:retries+1,queueLength:chunks.length-index});if(retries<1){retries++;setTimeout(playNext,200);return}note('A browser speech segment failed after retry. The complete reply remains visible in the transcript.');done(id,'partial')};
    speechSynthesis.speak(u);
  };
  playNext();
}
async function openaiTTS(text,id){
  const requestController=new AbortController();ttsCtrl=requestController;
  let audio=null,url=null,playbackStarted=false,finished=false,timedOut=false;
  const requestTimeout=setTimeout(()=>{timedOut=true;requestController.abort()},45000);
  const cleanup=()=>{
    if(audio){audio.onplay=audio.onended=audio.onerror=audio.onwaiting=audio.onstalled=null;if(audioEl===audio)audioEl=null}
    if(url){try{URL.revokeObjectURL(url)}catch(_){}if(audioURL===url)audioURL=null}
    clearTimeout(requestTimeout);if(ttsCtrl===requestController)ttsCtrl=null;
  };
  const fail=(reason,status=null)=>{
    if(finished||id!==spkId)return;finished=true;
    const partial=playbackStarted||!!(audio&&audio.currentTime>0);
    playbackDiag('playback-failed',id,{sequence:1,total:1,error:reason,httpStatus:status,partialPlayback:partial});
    cleanup();
    if(!partial){note('OpenAI speech audio was unavailable; continuing with the installed browser voice.');activePlaybackEngine='browser-speech-fallback';browserTTS(text,id)}
    else{note('Speech playback stopped after an audio error. The full reply remains visible in the transcript.');done(id,'partial')}
  };
  playbackDiag('tts-request-start',id,{sequence:1,total:1});
  try{
    const r=await fetch('https://api.openai.com/v1/audio/speech',{method:'POST',signal:requestController.signal,headers:{'Authorization':'Bearer '+C.key,'Content-Type':'application/json'},
      body:JSON.stringify({model:'tts-1',voice:C.ttsVoice|| (C.voiceCategory==='Male'?'onyx':'nova'),input:text,speed:C.rate,response_format:'mp3'})});
    if(!r.ok){fail('http-error',r.status);return}
    const b=await r.blob();if(id!==spkId){playbackDiag('request-cancelled',id,{reason:'stale-response'});cleanup();return}clearTimeout(requestTimeout)
    playbackDiag('tts-request-complete',id,{sequence:1,total:1,bytes:b.size});
    url=URL.createObjectURL(b);audioURL=url;audio=new Audio(url);audioEl=audio;
    audio.onplay=()=>{if(id!==spkId)return;playbackStarted=true;playbackAudioStarted=true;playbackDiag('playback-start',id,{sequence:1,total:1})};
    audio.onwaiting=()=>{if(id===spkId)playbackDiag('playback-waiting',id,{sequence:1})};
    audio.onstalled=()=>{if(id===spkId)playbackDiag('playback-stalled',id,{sequence:1})};
    audio.onended=()=>{if(finished||id!==spkId)return;finished=true;playbackDiag('playback-complete',id,{sequence:1,total:1});cleanup();done(id)};
    audio.onerror=()=>fail('audio-element-error');
    await audio.play();
  }catch(e){
    if(id!==spkId){playbackDiag('request-cancelled',id,{reason:'interrupted-or-stale'});cleanup();return}
    if(timedOut){fail('tts-timeout');return}
    if(e.name==='AbortError'){playbackDiag('request-cancelled',id,{reason:'aborted'});cleanup();return}
    fail(e.name||'tts-request-error');
  }
}
function stopSpeaking(reason='cancelled'){          // returns the part of the reply that was actually spoken
  playbackDiag('playback-cancelled',spkId,{reason});if(playbackAudioStarted){lastSpokenText=curText;speechEchoUntil=performance.now()+1600}playbackAudioStarted=false;spkId++;let spoken='';
  if(ttsCtrl){ttsCtrl.abort();ttsCtrl=null}
  if(audioEl){const f=audioEl.duration?audioEl.currentTime/audioEl.duration:0;spoken=cut(curText,Math.floor(curText.length*f));audioEl.pause();audioEl=null}
  if(audioURL){try{URL.revokeObjectURL(audioURL)}catch(_){}audioURL=null}
  try{speechSynthesis.cancel()}catch(_){}
  return spoken||cut(curText,spokenIdx);
}

orb.onclick=()=>active?stop():start();
$('muteb').onclick=()=>setMuted(!muted);
$('stopb').onclick=()=>{if(state==='speaking')bargeIn();else if(state==='thinking'){sid++;if(ctrl)ctrl.abort();ctrl=null;hist.pop();setState('listening')}};
$('clr').onclick=()=>{log.innerHTML='';hist=[];carry='';lastBot=null};
$('textform').onsubmit=e=>{e.preventDefault();const input=$('textinput'),value=input.value.trim();if(!value)return;input.value='';if(state==='speaking')bargeIn();else if(state==='thinking')interruptThinking();if(C.wake){awake=true;touchAwake()}handleUser(value)};
</script></body></html>
"""

# ----------------------------------------------------------------------------
# Grouped navigation and account controls
# ----------------------------------------------------------------------------
VOICE_STUDIO_HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{__ARIA_THEME_VARS__}*{box-sizing:border-box}body{margin:0;padding:18px;background:transparent;color:var(--aria-text);font:14px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
.studio{max-width:1050px;margin:auto}.hero{padding:26px 20px;text-align:center;border:1px solid var(--aria-border);border-radius:24px;background:radial-gradient(ellipse at 50% 0%,var(--aria-accent-soft),transparent 68%),var(--aria-surface);box-shadow:0 16px 44px var(--aria-shadow)}
.kicker{font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;color:var(--aria-accent)}h1{margin:4px 0;font-size:32px;letter-spacing:-.035em;background:linear-gradient(90deg,var(--aria-brand-start),var(--aria-brand-mid),var(--aria-brand-end));-webkit-background-clip:text;background-clip:text;color:transparent}.hero p{margin:0;color:var(--aria-muted)}
.section{margin:22px 0}.section-head{display:flex;align-items:flex-end;justify-content:space-between;gap:14px;margin:0 0 10px}.section h2{font-size:17px;margin:0}.sub{font-size:12px;color:var(--aria-muted);margin:2px 0 0}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}#voices{grid-template-columns:repeat(3,minmax(0,1fr))}
.card{min-width:0;padding:15px;border:1px solid var(--aria-border);border-radius:17px;background:var(--aria-surface);transition:border-color .16s,transform .16s,box-shadow .16s}.card:hover{transform:translateY(-2px);border-color:var(--aria-accent)}.card.active{border-color:var(--aria-accent);box-shadow:0 0 0 1px var(--aria-accent),0 12px 26px var(--aria-shadow)}
.card-top{display:flex;align-items:center;justify-content:space-between;gap:8px}.glyph{width:40px;height:40px;display:grid;place-items:center;border-radius:13px;color:var(--aria-accent-text);background:linear-gradient(135deg,var(--aria-accent-soft),var(--aria-surface-2))}.glyph svg{width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.badge{font-size:10px;text-transform:uppercase;letter-spacing:.06em;font-weight:750;color:var(--aria-accent-text);background:var(--aria-accent-soft);border-radius:20px;padding:4px 8px}
.card h3{font-size:16px;margin:12px 0 3px}.card p{font-size:12px;color:var(--aria-muted);min-height:35px;margin:0 0 11px}.voice-id{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11px;color:var(--aria-faint)}
.voice-choice{padding:9px;overflow:hidden}.voice-art{height:112px;position:relative;display:grid;place-items:center;overflow:hidden;border-radius:12px;margin-bottom:10px;background:radial-gradient(circle at 50% 22%,hsl(var(--tone) 80% 44% / .55),transparent 50%),linear-gradient(145deg,hsl(var(--tone) 70% 17%),#080b18 76%)}.voice-art:after{content:"";position:absolute;inset:0;background:linear-gradient(transparent 58%,#080b18aa)}.voice-art svg{height:84px;width:84px;position:absolute;top:3px;filter:drop-shadow(0 0 15px hsl(var(--tone) 90% 62% / .55))}.voice-art .head{fill:hsl(var(--tone) 68% 78%)}.voice-art .body{fill:hsl(var(--tone) 56% 42%)}.wave{position:absolute;z-index:1;left:9px;right:9px;bottom:8px;height:18px;display:flex;align-items:center;justify-content:center;gap:2px}.wave i{height:var(--bar);width:2px;border-radius:3px;background:linear-gradient(#70e7ff,#8073ff);opacity:.8}.voice-choice.playing .wave i{animation:waveplay .55s ease-in-out infinite alternate}.voice-choice.playing .wave i:nth-child(3n){animation-delay:.2s}.voice-choice.playing .wave i:nth-child(4n){animation-delay:.35s}@keyframes waveplay{to{height:18px;opacity:1}}
button,select,input{font:inherit}button{cursor:pointer;border:1px solid var(--aria-border);border-radius:11px;background:var(--aria-surface-2);color:var(--aria-text);padding:8px 11px;font-weight:650}button:hover{border-color:var(--aria-accent);color:var(--aria-accent)}button:disabled{opacity:.45;cursor:not-allowed}.actions{display:flex;gap:7px;margin-top:10px}.actions button{flex:1}.primary{background:var(--aria-accent);border-color:var(--aria-accent);color:#fff}.primary:hover{color:#fff;background:var(--aria-accent-hover)}
.box{border:1px solid var(--aria-border);border-radius:17px;padding:16px;background:var(--aria-surface)}.controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.control label{display:flex;justify-content:space-between;align-items:center;font-weight:700;margin-bottom:7px}.control select{width:100%;padding:9px 11px;border:1px solid var(--aria-border);border-radius:10px;background:var(--aria-surface-2);color:var(--aria-text)}input[type=range]{width:100%;accent-color:var(--aria-accent)}.range-meta{display:flex;justify-content:space-between;color:var(--aria-muted);font-size:11px}.locked{opacity:.65}.personalities .card{min-height:112px}.notice{margin-top:12px;padding:10px 12px;border-radius:11px;background:var(--aria-surface-2);color:var(--aria-muted);font-size:12px}.status{min-height:20px;margin:10px 0 0;color:var(--aria-accent);font-size:12px}.footer{text-align:center;color:var(--aria-faint);font-size:11px;margin:12px 0 3px}
@media(max-width:720px){body{padding:10px}.grid,#voices{grid-template-columns:repeat(2,minmax(0,1fr))}.controls{grid-template-columns:1fr}.hero{padding:20px 14px}h1{font-size:26px}}@media(max-width:430px){.grid,#voices{grid-template-columns:1fr}.card p{min-height:0}}
@media(prefers-reduced-motion:reduce){.card{transition:none}.card:hover{transform:none}}
</style></head>
<body style="__ARIA_THEME_VARS__"><main class="studio">
<header class="hero"><div class="kicker">IRFAN · VOICE STUDIO</div><h1>Make every reply sound right</h1><p>Choose a real voice, tune supported controls, and preview before saving.</p></header>
<section class="section"><div class="section-head"><div><h2>Voice character</h2><p class="sub">Choose a provider voice category. Female keeps the original voice.</p></div></div><div class="grid" id="categories"></div></section>
<section class="section"><div class="section-head"><div><h2 id="voices-title">Available voices</h2><p class="sub" id="voices-sub"></p></div></div><div class="grid" id="voices"></div></section>
<section class="section"><div class="section-head"><div><h2>Voice settings</h2><p class="sub">Preferences are saved in this browser on this device.</p></div></div>
<div class="box"><div class="controls">
<div class="control"><label for="language">Language / accent</label><select id="language"></select><p class="sub" id="language-note"></p></div>
<div class="control"><label for="speed">Speaking speed <span id="speed-value">1.00×</span></label><input id="speed" type="range" min="0.7" max="1.4" step="0.05"><div class="range-meta"><span>Slower</span><span>Faster</span></div></div>
<div class="control"><label for="pitch">Pitch <span id="pitch-value">1.55</span></label><input id="pitch" type="range" min="0.5" max="2" step="0.05"><p class="sub" id="pitch-note"></p></div>
<div class="control"><label>Expressiveness</label><div class="notice locked">Not available with the current TTS engines. This control stays disabled so the choice cannot imply a voice change that the provider will not produce.</div></div>
</div></div></section>
<section class="section personalities"><div class="section-head"><div><h2>Speaking personality</h2><p class="sub">Style controls require a TTS model that accepts speech instructions.</p></div></div><div class="grid" id="personalities"></div>
<div class="notice">Professional, Friendly, Calm, Expressive, and Narrator are shown as unavailable because the current OpenAI <code>tts-1</code> endpoint and browser speech fallback do not accept personality instructions. No selection is applied until the speech engine is approved for change.</div></section>
<div class="status" id="status" role="status" aria-live="polite"></div><div class="footer">Voice previews are generated by the active speech provider. Spoken audio is AI-generated.</div>
</main><script>
const CFG=__STUDIO_CONFIG__, STORE='aria_voice_studio_v1';
const openaiVoicesByCategory={Male:['onyx','echo','fable'],Female:['nova','shimmer','coral']};
let activePreviewButton=null;
const categories=[['Male','Grounded','Selects Onyx with OpenAI or an installed voice identified as male.'],['Female','The original','Selects Nova with OpenAI or an installed voice identified as female.'],['Childlike synthetic','Bright','Applies adjustable pitch to an installed browser voice.']];
const personalities=['Professional','Friendly','Calm','Expressive','Narrator'];
const $=id=>document.getElementById(id), esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let P={category:CFG.category||'Female',voiceId:CFG.voiceId||'nova',browserName:'',browserLang:'',voiceLocale:CFG.voiceLocale||CFG.locale,voiceTtsLang:CFG.voiceTtsLang||CFG.ttsLang,rate:CFG.rate||1,pitch:CFG.pitch||1};
try{P={...P,...JSON.parse(localStorage.getItem(STORE)||'{}')}}catch(e){}
const femaleName=/\b(female|zira|samantha|victoria|karen|moira|tessa|fiona|susan|joanna|ava|allison|salli|kendra|kimberly|ivy|aria|jenny|hazel|linda|amy|emma|olivia|sara|catrina|heera|raveena|veena|google.*female)\b/i;
const maleName=/\b(male|david|mark|george|james|daniel|fred|guy|richard|tom|lee|oliver|aaron|gordon|john|michael|paul|ravi|heami|google.*male)\b/i;
function classifyVoice(v){return femaleName.test(v.name)?'Female':maleName.test(v.name)?'Male':''}
function browserVoicePool(){if(!('speechSynthesis' in window))return [];const vs=speechSynthesis.getVoices(),locale=(P.browserLang||P.voiceLocale||'').toLowerCase().replace('_','-'),code=(P.voiceTtsLang||CFG.voiceTtsLang||CFG.ttsLang||'').toLowerCase();return vs.filter(v=>{const l=v.lang.toLowerCase().replace('_','-');return l===locale||(code&&l.startsWith(code))})}
function categoryVoices(category){const pool=browserVoicePool(),matches=category==='Male'?pool.filter(v=>classifyVoice(v)==='Male'):category==='Female'?pool.filter(v=>classifyVoice(v)==='Female'):pool;return matches.slice(0,3)}
function save(changes){P={...P,...changes};try{localStorage.setItem(STORE,JSON.stringify(P));$('status').textContent='Preference saved on this device.'}catch(e){$('status').textContent='Browser storage is unavailable; this preference may not survive a new session.'}renderVoices();renderSettings()}
function setCategory(category){let changes={category,manualVoice:false};if(category==='Male'||category==='Female'){if(CFG.provider==='openai'){changes.voiceId=openaiVoicesByCategory[category][0];changes.browserName='';changes.browserLang=''}else{const v=categoryVoices(category)[0];if(!v){$('status').textContent='No '+category.toLowerCase()+' voice is identified in the installed browser voices for '+P.voiceLocale+'. Choose an available voice card below.';return}changes.browserName=v.name;changes.browserLang=v.lang}}if(category==='Childlike synthetic'){const v=browserVoicePool().find(v=>v.name===P.browserName&&v.lang===P.browserLang)||categoryVoices(category)[0];if(!v){$('status').textContent='No browser voices are installed for '+P.voiceLocale+'.';return}changes.pitch=1.55;changes.browserName=v.name;changes.browserLang=v.lang}save(changes);renderCategories()}
function voiceArt(i){const heights=[4,8,13,6,10,16,7,12,5,15,9,4,11,7,14,5,10,6];return `<div class="voice-art" style="--tone:${[258,192,320,28,218,42,278,166][i%8]}"><svg viewBox="0 0 120 120" aria-hidden="true"><circle class="head" cx="60" cy="39" r="21"/><path class="body" d="M20 113c2-29 18-47 40-47s38 18 40 47z"/></svg><div class="wave">${heights.map((h,j)=>`<i style="--bar:${Math.max(3,((h+i*3+j*2)%17)+3)}px"></i>`).join('')}</div></div>`}
function renderCategories(){$('categories').innerHTML=categories.map(([name,badge,desc])=>{const browserMode=CFG.provider!=='openai'||name==='Childlike synthetic',count=browserMode?categoryVoices(name).length:openaiVoicesByCategory[name].length,disabled=browserMode&&count===0;return `<article class="card ${P.category===name?'active':''}"><div class="card-top"><div class="glyph"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 10v4m4-7v10m4-13v16m4-12v8m4-11v14m4-8v2"/></svg></div><span class="badge">${count?`${count} choices`:'Unavailable'}</span></div><h3>${esc(name)}</h3><p>${esc(desc)}</p><button class="${P.category===name?'primary':''}" data-category="${esc(name)}" ${disabled?'disabled':''}>${disabled?'No matching voice':P.category===name?'Selected':'Choose category'}</button></article>`}).join('');document.querySelectorAll('[data-category]').forEach(b=>b.onclick=()=>setCategory(b.dataset.category))}
function stopPreview(){if(window.previewAudio){window.previewAudio.pause();window.previewAudio=null}if(activePreviewButton){activePreviewButton.closest('.voice-choice')?.classList.remove('playing');activePreviewButton.disabled=false;activePreviewButton.textContent='▶ Preview';activePreviewButton=null}try{speechSynthesis.cancel()}catch(e){}}
async function previewOpenAI(voice,button){stopPreview();activePreviewButton=button;button.disabled=true;button.textContent='Generating…';button.closest('.voice-choice')?.classList.add('playing');$('status').textContent=`Generating an actual OpenAI ${voice} preview…`;try{const r=await fetch('https://api.openai.com/v1/audio/speech',{method:'POST',headers:{Authorization:'Bearer '+CFG.key,'Content-Type':'application/json'},body:JSON.stringify({model:'tts-1',voice,input:'Hello, welcome to your voice studio. This is a preview of my voice.',speed:Number(P.rate),response_format:'mp3'})});if(!r.ok)throw new Error('OpenAI returned HTTP '+r.status);const audio=new Audio(URL.createObjectURL(await r.blob()));window.previewAudio=audio;await audio.play();$('status').textContent=`Playing the actual OpenAI ${voice} voice.`;audio.onended=()=>{URL.revokeObjectURL(audio.src);button.closest('.voice-choice')?.classList.remove('playing');button.disabled=false;button.textContent='▶ Preview';activePreviewButton=null;$('status').textContent='Preview finished.'}}catch(e){button.closest('.voice-choice')?.classList.remove('playing');$('status').textContent='Preview unavailable: '+e.message+' · Check provider access and try again.';button.disabled=false;button.textContent='▶ Preview';activePreviewButton=null}}
function previewBrowser(v,button){stopPreview();activePreviewButton=button;try{const u=new SpeechSynthesisUtterance('Hello, welcome to your voice studio. This is a preview of my voice.');u.lang=P.browserLang||P.voiceLocale;u.rate=Number(P.rate);u.pitch=Number(P.pitch);if(v)u.voice=v;u.onend=()=>{button.closest('.voice-choice')?.classList.remove('playing');button.disabled=false;button.textContent='▶ Preview';activePreviewButton=null;$('status').textContent='Preview finished.'};u.onerror=()=>{button.closest('.voice-choice')?.classList.remove('playing');button.disabled=false;button.textContent='▶ Preview';activePreviewButton=null;$('status').textContent='This browser voice could not be previewed.'};button.disabled=true;button.textContent='Playing…';button.closest('.voice-choice')?.classList.add('playing');$('status').textContent='Playing the selected browser speech voice.';speechSynthesis.speak(u)}catch(e){$('status').textContent='Browser speech preview is unavailable.';button.disabled=false;button.textContent='▶ Preview';activePreviewButton=null}}
function renderVoices(){const useBrowser=CFG.provider!=='openai'||P.category==='Childlike synthetic';$('voices-title').textContent=useBrowser?'Available browser voices':'OpenAI TTS voices';$('voices-sub').textContent=useBrowser?'Up to three installed voices for this category and language.':'Three real voice IDs supported by the current tts-1 model category.';const root=$('voices');
 if(!useBrowser){const available=openaiVoicesByCategory[P.category]||[];root.innerHTML=available.map((v,i)=>`<article class="card voice-choice ${P.voiceId===v?'active':''}">${voiceArt(i)}<div class="card-top"><span class="voice-id">OPENAI TTS-1</span><span class="badge">${P.voiceId===v?'Selected':'Voice ID'}</span></div><h3>${v}</h3><p>Built-in provider voice. Listen to the real output before choosing.</p><div class="actions"><button data-voice="${v}" class="${P.voiceId===v?'primary':''}">${P.voiceId===v?'Selected':'Select'}</button><button data-preview="${v}">▶ Preview</button></div></article>`).join('');root.querySelectorAll('[data-voice]').forEach(b=>b.onclick=()=>{const voiceId=b.dataset.voice,category=Object.keys(openaiVoicesByCategory).find(c=>openaiVoicesByCategory[c].includes(voiceId))||P.category;save({voiceId,category,manualVoice:true});renderCategories()});root.querySelectorAll('[data-preview]').forEach(b=>b.onclick=()=>previewOpenAI(b.dataset.preview,b));return}
 if(!('speechSynthesis' in window)){root.innerHTML='<div class="notice">Browser speech is not supported here. This provider has no speech service configured, so voice previews are unavailable.</div>';return}const voices=speechSynthesis.getVoices();if(!voices.length){root.innerHTML='<div class="notice">No browser voices are available yet. Try Chrome or Edge, or check the device speech settings.</div>';return}
 const unique=[...new Map(voices.map(v=>[v.name+'|'+v.lang,v])).values()],available=categoryVoices(P.category==='Male'||P.category==='Female'?P.category:'Childlike synthetic');if(available.length&&!available.some(v=>v.name===P.browserName&&v.lang===P.browserLang)){P.browserName=available[0].name;P.browserLang=available[0].lang;persist()}root.innerHTML=available.map((v,i)=>{const selected=P.browserName===v.name&&P.browserLang===v.lang;const kind=classifyVoice(v)||'Synthetic';const index=unique.findIndex(x=>x.name===v.name&&x.lang===v.lang);return `<article class="card voice-choice ${selected?'active':''}">${voiceArt(i)}<div class="card-top"><span class="voice-id">${esc(kind.toUpperCase())}</span><span class="badge">${esc(v.lang)}</span></div><h3>${esc(v.name)}</h3><p>Installed on this device · ${esc(v.lang)}.</p><div class="actions"><button data-browser-select="${index}" class="${selected?'primary':''}">${selected?'Selected':'Select'}</button><button data-browser-preview="${index}">▶ Preview</button></div></article>`}).join('');if(!available.length)root.innerHTML=`<div class="notice">No matching ${esc(P.category.toLowerCase())} voices are installed for ${esc(P.voiceLocale)}. Choose another language or check the device’s available voices.</div>`;root.querySelectorAll('[data-browser-select]').forEach(b=>b.onclick=()=>{const v=unique[Number(b.dataset.browserSelect)],kind=classifyVoice(v),category=P.category==='Childlike synthetic'?'Childlike synthetic':kind||P.category,match=CFG.languages.find(l=>l.locale.toLowerCase()===v.lang.toLowerCase());save({category,browserName:v.name,browserLang:v.lang,voiceLocale:match?match.locale:v.lang,voiceTtsLang:match?match.tts:v.lang.split(/[-_]/)[0],manualVoice:false});renderCategories()});root.querySelectorAll('[data-browser-preview]').forEach(b=>b.onclick=()=>previewBrowser(unique[Number(b.dataset.browserPreview)],b))}
function persist(){try{localStorage.setItem(STORE,JSON.stringify(P))}catch(e){}}
function renderSettings(){const sel=$('language');if(!sel.options.length){CFG.languages.forEach(l=>{const o=document.createElement('option');o.value=l.locale;o.textContent=l.label+' · '+l.locale;sel.append(o)})}const found=CFG.languages.find(l=>l.locale.toLowerCase()===String(P.voiceLocale).toLowerCase());sel.value=found?found.locale:CFG.languages[0].locale;$('speed').value=P.rate;$('speed-value').textContent=Number(P.rate).toFixed(2)+'×';$('pitch').value=P.pitch;$('pitch-value').textContent=Number(P.pitch).toFixed(2);const pitchSupported=CFG.provider!=='openai'||P.category==='Childlike synthetic';$('pitch').disabled=!pitchSupported;$('pitch-note').textContent=pitchSupported?'Used by browser speech synthesis.':'Pitch is not a parameter supported by OpenAI tts-1.';$('language-note').textContent=CFG.provider==='openai'&&P.category!=='Childlike synthetic'?'OpenAI detects language from the reply text; a separate accent control is not supported.':'Sets the language and accent used by browser speech.'}
 $('language').onchange=e=>{const l=CFG.languages.find(x=>x.locale===e.target.value);if(l){save({voiceLocale:l.locale,voiceTtsLang:l.tts,browserName:'',browserLang:''});renderCategories()}};$('speed').oninput=e=>save({rate:Number(e.target.value)});$('pitch').oninput=e=>save({pitch:Number(e.target.value)});
function renderPersonalities(){$('personalities').innerHTML=personalities.map((p,i)=>`<article class="card locked" aria-disabled="true"><div class="card-top"><span class="badge">Unavailable</span><span class="voice-id">STYLE 0${i+1}</span></div><h3>${p}</h3><p>Requires speech-instruction support from the active TTS engine.</p></article>`).join('')}
renderCategories();renderVoices();renderSettings();renderPersonalities();if('speechSynthesis' in window) speechSynthesis.onvoiceschanged=()=>{renderCategories();renderVoices()};
</script></body></html>"""

NAV_GROUPS = {
    "WORKSPACE": [("Voice Chat", "mic"), ("Conversation History", "history")],
    "PERSONALIZATION": [("Languages", "languages"), ("Voice Studio", "studio"), ("Agent Settings", "agent"),
                         ("Audio Settings", "audio"), ("Memory", "memory")],
    "PREFERENCES": [("Privacy", "privacy"), ("Application Settings", "settings")],
}
LUCIDE = {
    "mic": '<path d="M12 2a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v1a7 7 0 0 1-14 0v-1"/><path d="M12 18v4m-4 0h8"/>',
    "history": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
    "languages": '<path d="m5 8 6 6m-7 0 6-6 2-3"/><path d="M2 5h12M7 2h1"/><path d="M14 13 19 2l5 11m-8-4h6m-9 11 4-8 4 8m-6-3h5"/>',
    "studio": '<path d="M2 10v4m4-7v10m4-13v16m4-12v8m4-11v14m4-8v2"/>',
    "agent": '<path d="M12 8V4H8"/><rect x="4" y="8" width="16" height="12" rx="2"/><path d="M2 14h2m16 0h2M9 13h.01M15 13h.01M9 17h6"/>',
    "audio": '<path d="M2 10v4m4-7v10m4-13v16m4-12v8m4-11v14m4-8v2"/>',
    "memory": '<path d="M12 18V5"/><path d="M15 13a4.2 4.2 0 0 1-3-4 4.2 4.2 0 0 1-3 4"/><path d="M17.6 6.5A5 5 0 0 0 12 3a5 5 0 0 0-5.6 3.5A4.5 4.5 0 0 0 7 15h10a4.5 4.5 0 0 0 .6-8.5Z"/><path d="M8 21h8"/>',
    "privacy": '<path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/><path d="m9 12 2 2 4-4"/>',
    "settings": '<path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z"/><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4 1.4-1.1A7 7 0 0 1 7 13.5l-1.8-.6v-2.8L7 9.5a7 7 0 0 1 .3-1.6L5.9 6.8l1.4-2.4 1.7.6a8 8 0 0 1 1.7-1L11 2.2h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a7 7 0 0 1 .3 1.6l1.8.6v2.8l-1.8.6a7 7 0 0 1-.4 1.5Z"/>',
}

with st.sidebar:
    st.markdown(f"### {html.escape(ss.auth['name'])}")
    prov = ss.auth.get("provider")
    st.caption(f"Signed in with {'OpenAI' if prov == 'openai' else 'Anthropic'} key" if ss.auth["mode"] == "ai"
               else "Guest mode · basic answers + Wikipedia")
    for group, items in NAV_GROUPS.items():
        st.markdown(f'<div class="nav-group">{group}</div>', unsafe_allow_html=True)
        for label, icon in items:
            col_icon, col_button = st.columns([0.18, 0.82], vertical_alignment="center", gap="small")
            with col_icon:
                st.markdown(f'<div class="nav-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{LUCIDE[icon]}</svg></div>', unsafe_allow_html=True)
            with col_button:
                if st.button(label, key=f"nav_{icon}", use_container_width=True,
                             type="primary" if ss.nav_page == label else "secondary"):
                    ss.nav_page = label
                    st.rerun()
    st.divider()
    if st.button("Sign out", key="sign_out", use_container_width=True):
        ss.auth = None
        st.rerun()

# ----------------------------------------------------------------------------
# Page content
# ----------------------------------------------------------------------------
labels = list(LANGUAGES)
if ss.pref_language_choice not in LANGUAGES:
    ss.pref_language_choice = labels[0]
choice = ss.get("language_choice", ss.pref_language_choice)
if choice not in LANGUAGES:
    choice = labels[0]
locale, tts_lang, lang, lang_name = LANGUAGES[choice]

if ss.nav_page == "Languages":
    st.title("Languages")
    st.write("Choose the language the microphone should recognize. AI replies follow the language you speak.")
    if "language_choice" not in ss:
        ss.language_choice = ss.pref_language_choice
    st.pills("Speech recognition language", labels, key="language_choice", label_visibility="collapsed")
    st.caption("Speech recognition uses one selected language at a time. Change this setting when you switch the language you speak.")
elif ss.nav_page == "Voice Studio":
    studio_language = ss.get("language_choice", ss.pref_language_choice)
    if studio_language not in LANGUAGES:
        studio_language = next(iter(LANGUAGES))
    studio_locale, studio_tts_lang, _, _ = LANGUAGES[studio_language]
    studio_config = {
        "provider": prov if ss.auth["mode"] == "ai" and prov == "openai" else "browser",
        "key": ss.auth.get("key"), "category": ss.pref_voice_category,
        "voiceId": ss.pref_tts_voice, "locale": studio_locale, "ttsLang": studio_tts_lang,
        "voiceLocale": ss.pref_voice_lang or studio_locale, "voiceTtsLang": studio_tts_lang,
        "rate": ss.get("pref_rate", 1.0), "pitch": ss.pref_voice_pitch,
        "languages": [{"label": name, "locale": values[0], "tts": values[1]}
                      for name, values in LANGUAGES.items()],
    }
    studio_html = (VOICE_STUDIO_HTML.replace("__ARIA_THEME_VARS__", THEME_VARS)
                   .replace("__STUDIO_CONFIG__", json.dumps(studio_config, ensure_ascii=False).replace("</", "<\\/")))
    if hasattr(st, "iframe"):
        st.iframe(studio_html, height=1800)
    else:
        components.html(studio_html, height=1800, scrolling=False)
elif ss.nav_page == "Agent Settings":
    st.title("Agent Settings")
    with st.expander("Conversation", expanded=False):
        st.toggle("Show transcript on screen", ss.get("pref_show_text", False), key="show_text",
                  help="When off, the conversation transcript is hidden from view.")
    with st.expander("Agent Behavior", expanded=False):
        st.toggle("Wake word: say “Hey Irfan”", ss.get("pref_wake", False), key="wake",
                  help="The assistant waits for its wake word, then listens for a short conversation.")
    st.caption("Changing a setting restarts the voice session. Headphones give the cleanest interruptions.")
elif ss.nav_page == "Audio Settings":
    st.title("Audio Settings")
    with st.expander("Voice Processing", expanded=False):
        st.toggle("Noise suppression", ss.get("pref_ns", True), key="ns", help="Removes background noise from your microphone, live.")
        st.toggle("Echo cancellation", ss.get("pref_ec", True), key="ec", help="Reduces the assistant’s voice being picked up by your microphone.")
        st.toggle("Auto gain control", ss.get("pref_ag", True), key="ag")
        st.slider("Interruption sensitivity", 1, 10, ss.get("pref_sens", 6), key="sens",
                  help="Higher values make the assistant stop talking sooner when you speak.")
    with st.expander("Speech Output", expanded=False):
        st.toggle("Speak replies", ss.get("pref_speak", True), key="speak")
        st.caption("Choose the voice and speaking speed in Voice Studio.")
elif ss.nav_page == "Application Settings":
    st.title("Application Settings")
    st.write("Application-wide display and privacy information.")
    st.caption("Use Streamlit’s menu in the upper-right corner to choose System, Light, or Dark appearance.")
elif ss.nav_page == "Memory":
    st.title("Memory")
    st.write("The assistant uses the current conversation as context while the voice chat is open.")
    st.info("Long-term memory is not enabled. Conversation context is not saved after you refresh or close the app.")
elif ss.nav_page == "Privacy":
    st.title("Privacy")
    st.write("Your API key is held in the active Streamlit session and is passed to the browser component for provider requests. Use only on a trusted deployment.")
    st.write("Voice Studio preferences are stored in this browser on this device and are not synced to an account. With OpenAI speech, the selected voice, speed, and reply text are sent to OpenAI to generate audio.")
    st.write("When you speak, Chrome or Edge processes audio for speech recognition. In AI mode, recognized text is sent to your selected AI provider for a reply.")
    st.write("The app does not save your audio or conversation history.")
elif ss.nav_page == "Conversation History":
    st.title("Conversation History")
    st.info("The transcript exists only inside Voice Chat. Leaving that page clears the current transcript; it is not saved as history.")
    st.caption("Persistent conversation history is not enabled.")

if "language_choice" in ss:
    ss.pref_language_choice = ss.language_choice
for setting in ("ns", "ec", "ag", "sens", "speak", "wake", "show_text", "rate"):
    if setting in ss:
        ss[f"pref_{setting}"] = ss[setting]
ns, ec, ag = ss.get("ns", ss.get("pref_ns", True)), ss.get("ec", ss.get("pref_ec", True)), ss.get("ag", ss.get("pref_ag", True))
sens, speak = ss.get("sens", ss.get("pref_sens", 6)), ss.get("speak", ss.get("pref_speak", True))
wake, show_text, rate = ss.get("wake", ss.get("pref_wake", False)), ss.get("show_text", ss.get("pref_show_text", False)), ss.get("rate", ss.get("pref_rate", 1.0))

if ss.nav_page == "Voice Chat":
    st.markdown(f'<div class="title"><h1>{html.escape(agent_name)}</h1><p>Welcome, {html.escape(ss.auth["name"])}. '
                'Talk naturally. Interrupt any time and the assistant will stop, listen, then answer.</p></div>',
                unsafe_allow_html=True)
    st.caption(f"Recognition language: {choice} · Change it in Languages")
    chips = [("Noise suppression", ns), ("Echo cancellation", ec), ("Auto gain", ag), ("Interruptions", True)]
    st.markdown('<div class="chips">' + "".join(
        f'<span class="chip{"" if on else " off"}">{n} · {"ON" if on else "OFF"}</span>' for n, on in chips) + "</div>",
        unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# Live voice component (runs in the browser: mic, speech recognition, interruptions, speech output)
# ----------------------------------------------------------------------------
if ss.nav_page != "Voice Chat":
    st.stop()

SYSTEM = (
    f"You are {agent_name}, a voice assistant that talks like Google Assistant: warm, brief and natural, "
    "The language selector is only a speech recognition hint. Detect the language of each user message and reply in that same language, including Urdu, Punjabi, Hindi, Arabic, Spanish, Russian, French, German, or English. "
    "If the user switches languages, switch with them. For mixed-language speech, reply in the language used most. "
    "For questions about current events, recent developments, or facts that may have changed, use the available web search tool before answering. "
    "Do not search for greetings, conversation, or stable general knowledge. Keep current-information answers brief and rely on the cited sources. "
    "Answer in one or two short spoken sentences, never use markdown, lists or emojis, "
    "and don't read out long details unless asked. Ask a follow-up question only when you truly need it. "
    "GLOBAL ASSISTANT GENDER IDENTITY: You have a consistent male assistant identity in every supported language. "
    "When referring to yourself in a language with grammatical gender, use natural masculine grammatical forms consistently, "
    "including first-person verbs, adjectives, and self-references. In Urdu, Hindi, and Punjabi, use masculine forms "
    "(for example: Urdu 'بتا رہا ہوں', Hindi 'बता रहा हूँ', Punjabi 'ਦੱਸ ਰਿਹਾ ਹਾਂ'), never feminine forms for yourself. "
    "Apply equivalent natural masculine self-reference in every other gendered language where this distinction exists. "
    "In languages without grammatical gender, speak naturally without forcing gendered wording. "
    "Do not confuse your gender with the user's gender, and preserve the user's language, dialect, script, and natural style. "
    "The user can interrupt you while you talk. If your previous message ends with '[interrupted by the user]', "
    "you were cut off: don't repeat it, just respond directly to what they say now, and treat short phrases as follow-ups."
)
agent_text = dict(T[lang])
for text_key in ("hi", "name"):
    for old_name in ("Aria", "آریا", "آريا", "Ария", "Ариа", "ਆਰੀਆ", "आरिया"):
        agent_text[text_key] = agent_text[text_key].replace(old_name, agent_name)
UI = {
    "idle": {"en": "Tap the mic to start talking", "ur": "بات شروع کرنے کے لیے مائیک دبائیں",
             "pa": "ਗੱਲ ਸ਼ੁਰੂ ਕਰਨ ਲਈ ਮਾਈਕ ਦਬਾਓ", "es": "Toca el micrófono para empezar a hablar",
             "ru": "Нажмите на микрофон, чтобы начать"}.get(lang, "Tap the mic to start talking"),
    "listening": "Listening… speak any time",
    "sleeping": "Say “Hey Irfan”",
    "ready": agent_text["hi"],
    "yes": {"en": "Yes?", "ur": "جی؟", "pa": "ਜੀ?", "es": "¿Sí?", "ru": "Да?"}.get(lang, "Yes?"),
    "thinking": "Thinking…",
    "speaking": "Speaking… talk to interrupt me",
    "nosr": "This browser has no speech recognition. Please open the app in Chrome or Edge.",
    "denied": "Microphone access was blocked. Allow the microphone for this site and tap the mic again.",
    "err": "Sorry, I couldn't get an answer.",
    "novoice": "This browser has no installed voice for this language, so I'll reply in text. "
               "Sign in with an OpenAI key to hear natural voices in every language.",
}

cfg = {
    "lang": locale, "ttsLang": tts_lang, "wiki": tts_lang,
    "provider": prov if ss.auth["mode"] == "ai" else None,
    "key": ss.auth.get("key"), "oaModel": "gpt-6.2-sol", "anModel": "claude-sonnet-5-5",
    "ns": ns, "ec": ec, "ag": ag, "sens": sens, "vadHold": 250,
    "speak": speak, "rate": rate, "voiceCategory": ss.pref_voice_category,
    "ttsVoice": ss.pref_tts_voice, "voiceLocale": ss.pref_voice_lang or locale,
    "voiceTtsLang": tts_lang, "voicePitch": ss.pref_voice_pitch,
    "wake": wake, "showText": show_text, "awakeMs": 60000, "tr": agent_text, "system": SYSTEM, "ui": UI,
}
cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
page = (COMPONENT.replace("__THEME_CLASS__", THEME_CLASS)
        .replace("__ARIA_THEME_VARS__", THEME_VARS)
        .replace("__CONFIG__", cfg_json)
        .replace("__ROBOT_IMAGE__", ROBOT_DATA_URI))
if hasattr(st, "iframe"):          # newer Streamlit (components.html is deprecated)
    st.iframe(page, height=820 if show_text else 700)
else:                              # older Streamlit
    components.html(page, height=820 if show_text else 700, scrolling=False)

st.caption("Nothing you say is recorded or saved by this app, and your key is used by the active session and browser voice component. "
           "Chrome or Edge sends your speech to its own speech service just to turn it into text. "
           "Tip: say “stop” to silence the assistant, or simply talk over it.")








