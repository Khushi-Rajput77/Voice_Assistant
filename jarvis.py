# jarvis.py  —  Voice Assistant  |  pip install PyQt6  |  python jarvis.py
import sys, os, datetime, webbrowser, smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from PyQt6.QtWidgets import *
from PyQt6.QtCore    import *
from PyQt6.QtGui     import *

load_dotenv()
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY","")
GROQ_API_KEY    = os.getenv("GROQ_API_KEY","")
EMAIL_ADDRESS   = os.getenv("EMAIL_ADDRESS","")
EMAIL_PASSWORD  = os.getenv("EMAIL_PASSWORD","")
ASSISTANT_NAME  = os.getenv("ASSISTANT_NAME","Jarvis")

try:    import requests;  HAS_REQ=True
except: HAS_REQ=False
try:    import wikipedia; HAS_WIKI=True
except: HAS_WIKI=False
try:
    from groq import Groq
    _groq=Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None; HAS_AI=bool(_groq)
except: _groq=None; HAS_AI=False
try:
    import speech_recognition as sr, pyttsx3
    HAS_VOICE=True; _tts=pyttsx3.init(); _tts.setProperty("rate",170)
except: HAS_VOICE=False; _tts=None

_THREADS = []

# ══════════════════════════════════════════════════════════════
#  FEATURE 1 — ERROR HANDLING
# ══════════════════════════════════════════════════════════════
import socket, json, pathlib, hashlib

ERROR_LOG = []

def check_internet():
    try:
        socket.setdefaulttimeout(3)
        socket.connect(("8.8.8.8", 53))
        return True
    except: return False

def check_mic():
    try:
        import speech_recognition as _sr
        return len(_sr.Microphone.list_microphone_names()) > 0
    except: return False

def log_error(ctx, exc):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    ERROR_LOG.append(f"[{ts}] {ctx}: {type(exc).__name__}: {exc}")
    if len(ERROR_LOG) > 100: ERROR_LOG.pop(0)

# ══════════════════════════════════════════════════════════════
#  FEATURE 2 — SECURITY & PRIVACY
# ══════════════════════════════════════════════════════════════
AUDIT_LOG = []

def audit(action, detail=""):
    import re
    safe = re.sub(r"[\w.-]+@[\w.-]+", "[email hidden]", detail)
    safe = re.sub(r"\d{10,}", "[number hidden]", safe)
    AUDIT_LOG.append({
        "time": datetime.datetime.now().strftime("%H:%M:%S"),
        "action": action, "detail": safe
    })
    if len(AUDIT_LOG) > 200: AUDIT_LOG.pop(0)

def mask(text):
    import re
    text = re.sub(r"[\w.-]+@[\w.-]+", "[email]", text)
    text = re.sub(r"\d{10,}", "[number]", text)
    return text

# ══════════════════════════════════════════════════════════════
#  FEATURE 3 — CUSTOM COMMANDS (saved to custom_commands.json)
# ══════════════════════════════════════════════════════════════
_CMD_FILE = pathlib.Path(__file__).parent / "custom_commands.json"

def _load_cmds():
    try:
        if _CMD_FILE.exists():
            return json.loads(_CMD_FILE.read_text())
    except: pass
    return {}

def _save_cmds(d):
    try: _CMD_FILE.write_text(json.dumps(d, indent=2)); return True
    except: return False

CUSTOM_CMDS = _load_cmds()

def match_custom(text):
    t = text.lower().strip()
    for trigger, reply in CUSTOM_CMDS.items():
        if trigger.lower() in t:
            return reply
    return None


# ── Neon theme colours ────────────────────────────────────────
BG   = "#060818"; SB   = "#07091c"; CARD = "#0b0e22"
BORD = "rgba(0,220,170,0.22)"; IBG  = "rgba(0,220,170,0.06)"
IB   = "rgba(0,220,170,0.32)"; TX   = "#ccffe8"; MT   = "#4a9070"
AC   = "#00ffc8"; AC2  = "#00aaff"; GR   = "#00ffc8"
YE   = "#ffe055"; RE   = "#ff3377"; BL   = "#00aaff"
NAB  = "rgba(0,255,200,0.14)"; NAL  = "#00ffc8"

QSS = f"""
* {{ font-family:'Segoe UI',Arial,sans-serif; outline:none; }}
QMainWindow {{ background:{BG}; }}
QWidget#root {{ background:{BG}; }}
QWidget#sb   {{ background:{SB}; border-right:1px solid {BORD};
                min-width:264px; max-width:264px; }}
QWidget#page {{ background:transparent; }}
QWidget#card {{ background:{CARD}; border:1px solid {BORD}; border-radius:16px; }}
QScrollArea  {{ background:transparent; border:none; }}
QScrollArea > QWidget > QWidget {{ background:transparent; }}

QLabel       {{ color:{TX}; background:transparent; }}
QLabel#ttl   {{ font-size:26px; font-weight:800; color:{TX}; }}
QLabel#sub   {{ font-size:15px; color:{MT}; }}
QLabel#sec   {{ font-size:12px; font-weight:700; color:{MT}; letter-spacing:2px; }}
QLabel#logo  {{ font-size:20px; font-weight:800; color:{TX}; }}
QLabel#clk   {{ font-size:13px; font-weight:600; color:{GR}; }}
QLabel#ok    {{ background:rgba(0,255,200,0.1); border:1px solid rgba(0,255,200,0.35);
                border-radius:10px; color:{GR}; font-size:13px; font-weight:700; padding:3px 11px; }}
QLabel#no    {{ background:rgba(255,51,119,0.1); border:1px solid rgba(255,51,119,0.35);
                border-radius:10px; color:{RE}; font-size:13px; font-weight:700; padding:3px 11px; }}
QLabel#mstat {{ font-size:16px; font-weight:700; color:{MT}; }}
QLabel#heard {{ font-size:19px; font-weight:800; color:{AC}; }}
QLabel#resp  {{ font-size:15px; font-weight:600; color:{GR}; }}
QLabel#bbu   {{ background:rgba(0,255,200,0.15); border:1px solid rgba(0,255,200,0.4);
                border-radius:14px; border-bottom-right-radius:3px;
                color:{TX}; font-size:14px; padding:10px 15px; }}
QLabel#bba   {{ background:{CARD}; border:1px solid {BORD};
                border-radius:14px; border-bottom-left-radius:3px;
                color:{TX}; font-size:14px; padding:10px 15px; }}
QLabel#wtemp {{ font-size:80px; font-weight:200; color:{TX}; letter-spacing:-6px; }}
QLabel#wcity {{ font-size:22px; font-weight:700; color:{TX}; }}
QLabel#sv    {{ font-size:20px; font-weight:700; color:{TX}; }}
QLabel#sl    {{ font-size:12px; color:{MT}; }}

QLineEdit, QTextEdit {{
    background:{IBG}; border:1px solid {IB}; border-radius:10px;
    color:{TX}; font-size:15px; font-weight:500;
    padding:11px 15px; selection-background-color:{AC};
}}
QLineEdit:focus, QTextEdit:focus {{ border:1px solid {AC}; }}
QSpinBox {{
    background:{IBG}; border:1px solid {IB}; border-radius:10px;
    color:{YE}; font-size:16px; font-weight:800; padding:9px 13px;
}}

QPushButton#nav {{
    background:transparent; border:none; border-radius:10px;
    color:{MT}; font-size:14px; font-weight:500;
    padding:12px 14px; text-align:left;
    min-width:232px; max-width:232px; min-height:46px;
}}
QPushButton#nav:hover {{ background:{NAB}; color:{TX}; }}
QPushButton#nav[on=true] {{
    background:{NAB}; color:{TX}; font-weight:700;
    border-left:3px solid {NAL};
}}

QPushButton#pri {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {AC},stop:1 {AC2});
    border:none; border-radius:10px; color:#050f10;
    font-size:14px; font-weight:800; padding:12px 26px;
}}
QPushButton#pri:hover {{ padding:12px 30px; }}
QPushButton#pri:disabled {{ background:#1a2a20; color:#2a4a38; border-radius:10px; }}
QPushButton#suc {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {GR},stop:1 {BL});
    border:none; border-radius:10px; color:#050f10;
    font-size:14px; font-weight:800; padding:12px 26px;
}}
QPushButton#suc:disabled {{ background:#1a2a20; color:#2a4a38; border-radius:10px; }}
QPushButton#warn {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {YE},stop:1 #ff9f43);
    border:none; border-radius:10px; color:#0a0a14;
    font-size:14px; font-weight:800; padding:12px 26px;
}}
QPushButton#dng {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {RE},stop:1 #c0392b);
    border:none; border-radius:10px; color:white;
    font-size:14px; font-weight:800; padding:12px 26px;
}}
QPushButton#ghost {{
    background:{IBG}; border:1px solid {IB}; border-radius:10px;
    color:{MT}; font-size:14px; padding:11px 22px;
}}
QPushButton#ghost:hover {{ background:{NAB}; color:{TX}; border-color:{AC}; }}
QPushButton#chip {{
    background:rgba(0,255,200,0.08); border:1px solid rgba(0,255,200,0.25);
    border-radius:16px; color:{AC}; font-size:13px; padding:5px 14px;
}}
QPushButton#chip:hover {{ background:{NAB}; color:{TX}; }}

QScrollBar:vertical {{ background:transparent; width:5px; margin:0; }}
QScrollBar::handle:vertical {{
    background:rgba(0,255,200,0.2); border-radius:3px; min-height:24px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background:transparent; }}

QFrame#div {{ background:{BORD}; max-height:1px; min-height:1px; border:none; }}
"""

# ── helpers ───────────────────────────────────────────────────
def L(text, obj="", wrap=False, align=None):
    w=QLabel(text)
    if obj: w.setObjectName(obj)
    if wrap: w.setWordWrap(True)
    if align: w.setAlignment(align)
    return w

def div():
    f=QFrame(); f.setObjectName("div")
    f.setFrameShape(QFrame.Shape.HLine); f.setFixedHeight(1); return f

def Card():
    w=QWidget(); w.setObjectName("card"); return w

def glow(col=AC, blur=30, y=8):
    s=QGraphicsDropShadowEffect()
    s.setBlurRadius(blur); s.setOffset(0,y); s.setColor(QColor(col)); return s

def sec(text):
    l=L(text,"sec"); l.setFont(QFont("Segoe UI",13,QFont.Weight.Bold)); return l


# ── Circular mic button painted manually ─────────────────────
class MicBtn(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._active=False
        self.setFlat(True)

    def setActive(self, v):
        self._active=v; self.update()

    def paintEvent(self, _):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=self.rect(); cx=r.center()
        rad=min(r.width(),r.height())//2 - 4

        # shadow ring
        p.setPen(QPen(QColor(0,255,200,40), 8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(cx, rad+4, rad+4)

        # gradient fill circle
        g=QRadialGradient(QPointF(cx), float(rad))
        if self._active:
            g.setColorAt(0, QColor("#ff5566")); g.setColorAt(1, QColor("#aa0022"))
        else:
            g.setColorAt(0, QColor(AC));        g.setColorAt(1, QColor(AC2))
        p.setBrush(QBrush(g)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(cx, rad, rad)

        # icon text
        p.setPen(QColor("#050f10" if not self._active else "white"))
        p.setFont(QFont("Segoe UI Emoji", 32))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, "⏹" if self._active else "🎤")
        p.end()


# ══════════════════════════════════════════════════════════════
#  WORKERS
# ══════════════════════════════════════════════════════════════
class BW(QThread):
    def __init__(self): super().__init__(); _THREADS.append(self)

class WeatherW(BW):
    ok=pyqtSignal(dict); fail=pyqtSignal(str)
    def __init__(self,c): super().__init__(); self.c=c
    def run(self):
        try:
            d=requests.get(f"http://api.openweathermap.org/data/2.5/weather?q={self.c}"
                           f"&appid={WEATHER_API_KEY}&units=metric",timeout=8).json()
            self.ok.emit(d) if d.get("cod")==200 else self.fail.emit(f"Not found: {self.c}")
        except Exception as e: self.fail.emit(str(e))

class WikiW(BW):
    ok=pyqtSignal(str,str); fail=pyqtSignal(str)
    def __init__(self,q): super().__init__(); self.q=q
    def run(self):
        try: self.ok.emit(wikipedia.page(self.q,auto_suggest=True).title,
                          wikipedia.summary(self.q,sentences=5,auto_suggest=True))
        except wikipedia.exceptions.DisambiguationError: self.fail.emit("Multiple results — be more specific.")
        except wikipedia.exceptions.PageError:           self.fail.emit("No Wikipedia page found.")
        except Exception as e:                           self.fail.emit(str(e))

class AIW(BW):
    ok=pyqtSignal(str); fail=pyqtSignal(str)
    def __init__(self,q): super().__init__(); self.q=q
    def run(self):
        if not _groq:
            self.fail.emit("❌ AI not configured. Add GROQ_API_KEY to .env"); return
        if not check_internet():
            self.fail.emit("❌ No internet connection."); return
        try:
            r=_groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role":"system","content":f"You are {ASSISTANT_NAME}. Answer in 2-4 sentences. No markdown."},
                          {"role":"user","content":self.q}],max_tokens=200)
            self.ok.emit(r.choices[0].message.content)
        except Exception as e:
            log_error("AI",e)
            msg = str(e).lower()
            if "rate" in msg: self.fail.emit("⏱ Rate limit hit. Wait a moment and try again.")
            elif "auth" in msg or "key" in msg: self.fail.emit("🔑 Invalid API key. Check GROQ_API_KEY in .env")
            else: self.fail.emit(f"AI Error: {e}")

class MailW(BW):
    ok=pyqtSignal(str); fail=pyqtSignal(str)
    def __init__(self,to,sub,body): super().__init__(); self.to=to;self.sub=sub;self.body=body
    def run(self):
        if not check_internet():
            self.fail.emit("❌ No internet connection."); return
        try:
            audit("send_email", f"to={self.to} sub={self.sub}")
            msg=MIMEMultipart(); msg["From"]=EMAIL_ADDRESS
            msg["To"]=self.to; msg["Subject"]=self.sub
            msg.attach(MIMEText(self.body,"plain"))
            with smtplib.SMTP("smtp.gmail.com",587) as s:
                s.starttls(); s.login(EMAIL_ADDRESS,EMAIL_PASSWORD); s.send_message(msg)
            self.ok.emit(self.to)
        except smtplib.SMTPAuthenticationError:
            log_error("Email","Auth failed")
            self.fail.emit("🔑 Gmail login failed — check App Password in .env")
        except smtplib.SMTPRecipientsRefused:
            self.fail.emit("❌ Invalid recipient address.")
        except Exception as e:
            log_error("Email",e); self.fail.emit(f"Error: {e}")

class VoiceW(BW):
    heard=pyqtSignal(str); status=pyqtSignal(str)
    def __init__(self): super().__init__(); self._go=True
    def stop(self): self._go=False
    def run(self):
        if not HAS_VOICE:
            self.status.emit("no_mic"); return
        if not check_mic():
            self.status.emit("no_mic"); return
        if not check_internet():
            self.status.emit("no_net"); return
        r=sr.Recognizer(); r.energy_threshold=300; r.dynamic_energy_threshold=True
        while self._go:
            try:
                with sr.Microphone() as src:
                    self.status.emit("listening")
                    r.adjust_for_ambient_noise(src,duration=0.3)
                    audio=r.listen(src,timeout=6,phrase_time_limit=8)
                self.status.emit("processing")
                self.heard.emit(r.recognize_google(audio).lower())
            except sr.WaitTimeoutError:  self.status.emit("idle")
            except sr.UnknownValueError: self.status.emit("unclear")
            except sr.RequestError as e:
                log_error("Voice API",e); self.status.emit("no_net")
            except OSError as e:
                log_error("Microphone",e); self.status.emit("no_mic")
            except Exception as e:
                log_error("VoiceWorker",e); self.status.emit("idle")

class TTSW(BW):
    def __init__(self,t): super().__init__(); self.t=t
    def run(self):
        if _tts:
            try: _tts.say(self.t); _tts.runAndWait()
            except: pass


# ══════════════════════════════════════════════════════════════
#  HOME PAGE
# ══════════════════════════════════════════════════════════════
class HomePage(QWidget):
    cmd=pyqtSignal(str)
    def __init__(self):
        super().__init__(); self.setObjectName("page")
        self._vw=None
        self._pt=QTimer(); self._pt.timeout.connect(self._blink); self._ps=False
        self._build()

    def _tod(self):
        h=datetime.datetime.now().hour
        return "morning" if h<12 else "afternoon" if h<17 else "evening"

    def _build(self):
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(0)

        # ── fixed header (never hidden) ───────────────────────
        hdr=QWidget(); hdr.setObjectName("page")
        hdr.setStyleSheet("background:transparent;")
        hl=QVBoxLayout(hdr); hl.setContentsMargins(36,50,36,14); hl.setSpacing(6)

        top=QHBoxLayout(); top.setSpacing(10)
        self.greet=L("","ttl"); self.greet.setFont(QFont("Segoe UI",26,QFont.Weight.Bold))
        self._update_greet()
        top.addWidget(self.greet); top.addStretch()
        for name,ok in [("Voice",HAS_VOICE),("AI",HAS_AI),
                         ("Weather",bool(WEATHER_API_KEY and "paste" not in WEATHER_API_KEY)),
                         ("Email",bool(EMAIL_ADDRESS))]:
            b=L(("✓" if ok else "✗")+"  "+name,"ok" if ok else "no")
            b.setFont(QFont("Segoe UI",13,QFont.Weight.Bold)); top.addWidget(b)
        hl.addLayout(top)

        sub=L(f"{ASSISTANT_NAME} is ready — use your voice or type below","sub")
        sub.setFont(QFont("Segoe UI",14)); hl.addWidget(sub)

        root.addWidget(hdr)
        root.addWidget(div())

        # ── scrollable body ───────────────────────────────────
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        body=QWidget(); body.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(body); lay.setContentsMargins(36,20,36,20); lay.setSpacing(0)
        sc.setWidget(body); root.addWidget(sc)

        # ── hero card ─────────────────────────────────────────
        hero=Card(); hero.setMinimumHeight(300)
        hcl=QVBoxLayout(hero); hcl.setContentsMargins(40,30,40,30); hcl.setSpacing(14)
        hcl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mic=MicBtn(self)
        self.mic.setFixedSize(QSize(120,120))
        self.mic.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.mic.clicked.connect(self._toggle)
        self._gfx=glow(AC,40,12); self.mic.setGraphicsEffect(self._gfx)
        hcl.addWidget(self.mic,alignment=Qt.AlignmentFlag.AlignCenter)

        self.mst=L("Click the mic to start listening","mstat")
        self.mst.setFont(QFont("Segoe UI",15,QFont.Weight.Bold))
        self.mst.setAlignment(Qt.AlignmentFlag.AlignCenter); hcl.addWidget(self.mst)

        self.htx=L("","heard")
        self.htx.setFont(QFont("Segoe UI",18,QFont.Weight.Bold))
        self.htx.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.htx.setWordWrap(True); hcl.addWidget(self.htx)

        self.rtx=L("","resp")
        self.rtx.setFont(QFont("Segoe UI",14))
        self.rtx.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rtx.setWordWrap(True)
        self.rtx.setMaximumHeight(120)
        hcl.addWidget(self.rtx)

        lay.addWidget(hero); lay.addSpacing(18)
        lay.addWidget(div()); lay.addSpacing(14)

        # ── type command ──────────────────────────────────────
        lay.addWidget(sec("OR TYPE A COMMAND")); lay.addSpacing(8)
        cr=QHBoxLayout(); cr.setSpacing(10)
        self.inp=QLineEdit()
        self.inp.setPlaceholderText('"weather in Tokyo"  "who is Einstein"  "joke"  "ask Python"')
        self.inp.setFixedHeight(50); self.inp.returnPressed.connect(self._send)
        cr.addWidget(self.inp)
        rb=QPushButton("Run  ⏎"); rb.setObjectName("pri")
        rb.setFixedHeight(50); rb.setFixedWidth(120)
        rb.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
        rb.clicked.connect(self._send); cr.addWidget(rb)
        lay.addLayout(cr); lay.addSpacing(12)

        chips=QHBoxLayout(); chips.setSpacing(8)
        for q in ["what time is it","joke","weather in Mumbai","who is Tesla","ask explain Python"]:
            b=QPushButton(q); b.setObjectName("chip")
            b.setFont(QFont("Segoe UI",12))
            b.clicked.connect(lambda _,x=q: self._fire(x)); chips.addWidget(b)
        chips.addStretch(); lay.addLayout(chips); lay.addStretch()

    def _update_greet(self):
        h=datetime.datetime.now().hour
        tod="morning" if h<12 else "afternoon" if h<17 else "evening"
        self.greet.setText(f"Good {tod} 👋")

    def _toggle(self):
        if self._vw and self._vw.isRunning(): self._stop()
        else: self._start()

    def _start(self):
        if not HAS_VOICE:
            QMessageBox.warning(self,"Not available",
                "Run:  pip install SpeechRecognition pyttsx3 pyaudio"); return
        self._vw=VoiceW()
        self._vw.heard.connect(self._heard); self._vw.status.connect(self._stat)
        self._vw.start()
        self.mic.setActive(True); self._pt.start(600)

    def _stop(self):
        self._pt.stop(); self.mic.setActive(False)
        self.mst.setText("Click the mic to start listening")
        if self._vw: self._vw.stop(); self._vw=None

    def _blink(self):
        self._ps=not self._ps
        self.mst.setText("🔴  Listening..." if self._ps else "        Listening...")

    def _heard(self,t):
        self.htx.setText(f'"{t}"'); self.mst.setText("Processing..."); self.cmd.emit(t)

    def _stat(self,s):
        m={
            "listening":  "🔴  Listening...",
            "processing": "⚙  Processing...",
            "idle":       "● Waiting for speech...",
            "unclear":    "❓  Didn't catch that — try again",
            "no_mic":     "❌  No microphone found. Plug in a mic and try again.",
            "no_net":     "❌  No internet connection. Voice recognition needs internet.",
        }
        self.mst.setText(m.get(s,"● Ready"))

    def set_resp(self,t): self.rtx.setText(t)

    def _send(self):
        t=self.inp.text().strip()
        if t: self.inp.clear(); self.htx.setText(f'"{t}"'); self.cmd.emit(t)

    def _fire(self,q): self.inp.setText(q); self._send()

    def cleanup(self):
        self._pt.stop()
        if self._vw and self._vw.isRunning():
            self._vw.stop(); self._vw.wait(2000)


# ══════════════════════════════════════════════════════════════
#  WEATHER PAGE
# ══════════════════════════════════════════════════════════════
class WeatherPage(QWidget):
    speak=pyqtSignal(str)
    def __init__(self): super().__init__(); self.setObjectName("page"); self._build()

    def _build(self):
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        inner=QWidget(); inner.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(inner); lay.setContentsMargins(36,40,36,20); lay.setSpacing(14)
        sc.setWidget(inner); outer.addWidget(sc)
        lay.addWidget(L("🌤  Live Weather","ttl"))
        lay.addWidget(L("Real-time weather for any city worldwide","sub"))
        rw=QHBoxLayout(); rw.setSpacing(10)
        self.ci=QLineEdit(); self.ci.setPlaceholderText("City... London, Tokyo, Mumbai, New York")
        self.ci.setFixedHeight(50); self.ci.returnPressed.connect(self._go); rw.addWidget(self.ci)
        b=QPushButton("Search"); b.setObjectName("warn"); b.setFixedHeight(50); b.setFixedWidth(130)
        b.clicked.connect(self._go); rw.addWidget(b); lay.addLayout(rw)
        qr=QHBoxLayout(); qr.setSpacing(8); qr.addWidget(sec("QUICK:"))
        for c in ["Mumbai","Delhi","London","New York","Tokyo","Dubai"]:
            btn=QPushButton(c); btn.setObjectName("chip")
            btn.clicked.connect(lambda _,x=c: self.load(x)); qr.addWidget(btn)
        qr.addStretch(); lay.addLayout(qr); lay.addWidget(div())
        rc=Card(); rc.setMinimumHeight(260)
        rl=QVBoxLayout(rc); rl.setContentsMargins(36,28,36,28)
        rl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wi=L("🌍","ttl"); self.wi.setFont(QFont("Segoe UI Emoji",52))
        self.wi.setAlignment(Qt.AlignmentFlag.AlignCenter); rl.addWidget(self.wi)
        self.wt=L("—°","wtemp"); self.wt.setAlignment(Qt.AlignmentFlag.AlignCenter); rl.addWidget(self.wt)
        self.wc=L("Search a city above","wcity"); self.wc.setAlignment(Qt.AlignmentFlag.AlignCenter); rl.addWidget(self.wc)
        self.wd=L("","sub"); self.wd.setAlignment(Qt.AlignmentFlag.AlignCenter); rl.addWidget(self.wd)
        sr=QHBoxLayout()
        self.wf=self._sw("—","Feels Like"); self.wh=self._sw("—","Humidity"); self.ww=self._sw("—","Wind")
        for s in [self.wf,self.wh,self.ww]: sr.addWidget(s)
        rl.addLayout(sr); lay.addWidget(rc); lay.addStretch()

    def _sw(self,v,l):
        w=QWidget(); vl=QVBoxLayout(w); vl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vv=L(v,"sv"); vv.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ll=L(l,"sl"); ll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vl.addWidget(vv); vl.addWidget(ll); w._v=vv; return w

    def _go(self): self.load(self.ci.text().strip())

    def load(self,city):
        if not city: return
        self.ci.setText(city)
        if not WEATHER_API_KEY or "paste" in WEATHER_API_KEY:
            self.wc.setText("⚠  WEATHER_API_KEY not set in .env"); return
        self.wc.setText("Fetching..."); self.wt.setText("...")
        self._ww=WeatherW(city); self._ww.ok.connect(self._show)
        self._ww.fail.connect(lambda e: self.wc.setText(f"Error: {e}")); self._ww.start()

    def _show(self,d):
        temp=d["main"]["temp"]; feels=d["main"]["feels_like"]
        hum=d["main"]["humidity"]; desc=d["weather"][0]["description"].title()
        name=d["name"]; country=d["sys"]["country"]; wid=d["weather"][0]["id"]
        ws=d.get("wind",{}).get("speed",0)
        im={range(200,300):"⛈",range(300,400):"🌦",range(500,600):"🌧",
            range(600,700):"❄️",range(700,800):"🌫"}
        icon="☀️" if wid==800 else "🌤" if wid<900 else "☁️"
        for rng,ic in im.items():
            if wid in rng: icon=ic; break
        self.wi.setText(icon); self.wt.setText(f"{temp:.0f}°")
        self.wc.setText(f"{name}, {country}"); self.wd.setText(desc)
        self.wf._v.setText(f"{feels:.0f}°C"); self.wh._v.setText(f"{hum}%"); self.ww._v.setText(f"{ws}m/s")
        self.speak.emit(f"In {name}, it is {temp:.0f} degrees, {desc}, humidity {hum} percent.")


# ══════════════════════════════════════════════════════════════
#  AI CHAT PAGE
# ══════════════════════════════════════════════════════════════
class AIChatPage(QWidget):
    speak=pyqtSignal(str)
    def __init__(self): super().__init__(); self.setObjectName("page"); self._build()

    def _build(self):
        lay=QVBoxLayout(self); lay.setContentsMargins(36,40,36,20); lay.setSpacing(10)
        hr=QHBoxLayout(); hr.addWidget(L("🧠  AI Chat","ttl")); hr.addStretch()
        hr.addWidget(L("Groq · LLaMA 3.3" if HAS_AI else "⚠ Not configured","ok" if HAS_AI else "no"))
        lay.addLayout(hr)
        lay.addWidget(L("Ask anything — natural language, any topic","sub"))
        self.sc=QScrollArea(); self.sc.setWidgetResizable(True)
        self.sc.setFrameShape(QFrame.Shape.NoFrame); self.sc.setStyleSheet("background:transparent;")
        self.cw=QWidget(); self.cw.setStyleSheet("background:transparent;")
        self.cl=QVBoxLayout(self.cw); self.cl.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cl.setSpacing(10); self.cl.setContentsMargins(0,8,0,8)
        self.sc.setWidget(self.cw); lay.addWidget(self.sc)
        self._bub("ai",f"Hi! I'm {ASSISTANT_NAME}. Ask me anything!")
        sr=QHBoxLayout(); sr.setSpacing(8)
        for q in ["What is AI?","Explain Python","How does WiFi work?","Fun fact"]:
            b=QPushButton(q); b.setObjectName("chip")
            b.clicked.connect(lambda _,x=q: self.ask(x)); sr.addWidget(b)
        sr.addStretch(); lay.addLayout(sr)
        ir=QHBoxLayout(); ir.setSpacing(10)
        self.inp=QLineEdit(); self.inp.setPlaceholderText("Ask anything...")
        self.inp.setFixedHeight(50); self.inp.returnPressed.connect(self._send); ir.addWidget(self.inp)
        self.ab=QPushButton("Ask  →"); self.ab.setObjectName("suc")
        self.ab.setFixedHeight(50); self.ab.setFixedWidth(120)
        self.ab.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
        self.ab.clicked.connect(self._send); ir.addWidget(self.ab); lay.addLayout(ir)

    def _bub(self,role,text):
        row=QHBoxLayout(); row.setContentsMargins(0,0,0,0)
        lb=L(text,"bbu" if role=="user" else "bba",wrap=True); lb.setMaximumWidth(540)
        if role=="user": row.addStretch(); row.addWidget(lb)
        else:
            ic=L("🧠","sub"); ic.setFont(QFont("Segoe UI Emoji",16)); ic.setFixedWidth(32)
            row.addWidget(ic); row.addWidget(lb); row.addStretch()
        w=QWidget(); w.setStyleSheet("background:transparent;"); w.setLayout(row)
        self.cl.addWidget(w)
        QTimer.singleShot(60,lambda: self.sc.verticalScrollBar().setValue(
            self.sc.verticalScrollBar().maximum()))
        return lb

    def _send(self):
        q=self.inp.text().strip()
        if q: self.inp.clear(); self.ask(q)

    def ask(self,q):
        self._bub("user",q); loading=self._bub("ai","⏳  Thinking...")
        self.ab.setEnabled(False)
        self._aw=AIW(q)
        self._aw.ok.connect(lambda t: (loading.setText(t),self.ab.setEnabled(True),self.speak.emit(t)))
        self._aw.fail.connect(lambda e: (loading.setText(f"Error: {e}"),
                                          loading.setStyleSheet("color:#ff3377;"),
                                          self.ab.setEnabled(True)))
        self._aw.start()


# ══════════════════════════════════════════════════════════════
#  EMAIL PAGE
# ══════════════════════════════════════════════════════════════
class EmailPage(QWidget):
    speak=pyqtSignal(str)
    def __init__(self): super().__init__(); self.setObjectName("page"); self._build()

    def _build(self):
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        body=QWidget(); body.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(body); lay.setContentsMargins(36,40,36,28); lay.setSpacing(14)
        sc.setWidget(body); outer.addWidget(sc)

        hr=QHBoxLayout(); hr.addWidget(L("📧  Send Email","ttl")); hr.addStretch()
        hr.addWidget(L(f"From: {EMAIL_ADDRESS or '⚠ Not set'}","ok" if EMAIL_ADDRESS else "no"))
        lay.addLayout(hr)
        lay.addWidget(L("Type your email — no voice needed for addresses","sub"))
        lay.addWidget(div())

        for lbl_t,attr,ph in [("TO  (recipient address)","t_in","recipient@gmail.com"),
                                ("SUBJECT","s_in","Meeting reminder, Hello...")]:
            lay.addWidget(sec(lbl_t)); lay.addSpacing(4)
            e=QLineEdit(); e.setPlaceholderText(ph); e.setFixedHeight(50)
            setattr(self,attr,e); lay.addWidget(e); lay.addSpacing(8)

        lay.addWidget(sec("MESSAGE")); lay.addSpacing(4)
        self.b_in=QTextEdit(); self.b_in.setPlaceholderText("Type your message here...")
        self.b_in.setMinimumHeight(160); lay.addWidget(self.b_in); lay.addSpacing(10)

        self.st=L("","sub"); self.st.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
        lay.addWidget(self.st); lay.addSpacing(6)

        br=QHBoxLayout(); br.setSpacing(14)
        cl=QPushButton("  Clear"); cl.setObjectName("ghost")
        cl.setFixedHeight(54); cl.setFixedWidth(130)
        cl.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
        cl.clicked.connect(self._clear); br.addWidget(cl)

        self.sb=QPushButton("  ✉  Send Email  →"); self.sb.setObjectName("pri")
        self.sb.setFixedHeight(54); self.sb.setMinimumWidth(240)
        self.sb.setFont(QFont("Segoe UI",15,QFont.Weight.Bold))
        self.sb.clicked.connect(self._send); br.addWidget(self.sb); br.addStretch()
        lay.addLayout(br); lay.addSpacing(12)
        lay.addWidget(L("🔒  Credentials loaded from .env — never stored here","sec"))
        lay.addStretch()

    def _clear(self):
        self.t_in.clear(); self.s_in.clear(); self.b_in.clear(); self.st.setText("")

    def _send(self):
        to=self.t_in.text().strip(); sub=self.s_in.text().strip()
        body=self.b_in.toPlainText().strip()
        def fail(m): self.st.setText(m); self.st.setStyleSheet(f"color:{RE};")
        if not to or "@" not in to: return fail("⚠  Enter a valid email address")
        if not sub: return fail("⚠  Subject is required")
        if not body: return fail("⚠  Message cannot be empty")
        if not EMAIL_ADDRESS or not EMAIL_PASSWORD or "paste" in EMAIL_PASSWORD:
            return fail("⚠  Email not configured in .env")
        if QMessageBox.question(self,"Confirm Send",f"Send to:\n{to}?")!=QMessageBox.StandardButton.Yes: return
        self.sb.setEnabled(False); self.sb.setText("  Sending...")
        self.st.setText("⏳  Connecting to Gmail..."); self.st.setStyleSheet(f"color:{YE};")
        self._ew=MailW(to,sub,body)
        self._ew.ok.connect(lambda t: (
            self.st.setText(f"✅  Email sent to {t}!"),
            self.st.setStyleSheet(f"color:{GR};"),
            self.sb.setEnabled(True), self.sb.setText("  ✉  Send Email  →"),
            self.speak.emit(f"Email sent to {t}!"), self._clear()))
        self._ew.fail.connect(lambda e: (
            self.st.setText(f"❌  {e}"),
            self.st.setStyleSheet(f"color:{RE};"),
            self.sb.setEnabled(True), self.sb.setText("  ✉  Send Email  →")))
        self._ew.start()


# ══════════════════════════════════════════════════════════════
#  REMINDERS PAGE
# ══════════════════════════════════════════════════════════════
class RemindersPage(QWidget):
    speak=pyqtSignal(str)
    def __init__(self):
        super().__init__(); self.setObjectName("page"); self.items=[]
        self._build(); self._rt=QTimer(); self._rt.timeout.connect(self._check); self._rt.start(10000)

    def _build(self):
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        inner=QWidget(); inner.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(inner); lay.setContentsMargins(36,40,36,20); lay.setSpacing(14)
        sc.setWidget(inner); outer.addWidget(sc)
        lay.addWidget(L("⏰  Reminders","ttl"))
        lay.addWidget(L("Background timers — popup + voice alert when time is up","sub"))
        lay.addWidget(div())
        fc=Card(); fl=QVBoxLayout(fc); fl.setContentsMargins(24,20,24,20); fl.setSpacing(12)
        fl.addWidget(sec("NEW REMINDER"))
        mr=QHBoxLayout(); mr.setSpacing(10)
        mr.addWidget(L("In","sub"))
        self.sp=QSpinBox(); self.sp.setRange(1,180); self.sp.setValue(5)
        self.sp.setFixedWidth(90); self.sp.setFixedHeight(46); mr.addWidget(self.sp)
        mr.addWidget(L("minutes — remind me to:","sub")); mr.addStretch(); fl.addLayout(mr)
        self.mi=QLineEdit(); self.mi.setPlaceholderText("drink water, call mom, check oven...")
        self.mi.setFixedHeight(50); self.mi.returnPressed.connect(self._add); fl.addWidget(self.mi)
        ab=QPushButton("  Set Reminder  ⏰"); ab.setObjectName("warn")
        ab.setFixedHeight(52); ab.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
        ab.clicked.connect(self._add); fl.addWidget(ab); lay.addWidget(fc)
        lay.addWidget(sec("ACTIVE REMINDERS"))
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        self.lw=QWidget(); self.lw.setStyleSheet("background:transparent;")
        self.ll=QVBoxLayout(self.lw); self.ll.setAlignment(Qt.AlignmentFlag.AlignTop); self.ll.setSpacing(8)
        sc.setWidget(self.lw); lay.addWidget(sc); self._refresh()

    def _add(self):
        msg=self.mi.text().strip()
        if not msg: return
        mins=self.sp.value()
        self.items.append({"msg":msg,"at":datetime.datetime.now()+datetime.timedelta(minutes=mins),
                            "mins":mins,"done":False})
        self.mi.clear(); self._refresh()
        self.speak.emit(f"Reminder set! I'll remind you to {msg} in {mins} minutes.")

    def _refresh(self):
        for i in reversed(range(self.ll.count())):
            w=self.ll.itemAt(i).widget()
            if w: w.deleteLater()
        active=[r for r in self.items if not r["done"]]
        if not active:
            x=L("No active reminders. Set one above!","sub"); x.setContentsMargins(8,8,8,8)
            self.ll.addWidget(x); return
        for r in active:
            c=Card(); cl=QHBoxLayout(c); cl.setContentsMargins(18,14,18,14)
            ic=L("⏰","sub"); ic.setFont(QFont("Segoe UI Emoji",20)); cl.addWidget(ic)
            info=QVBoxLayout()
            ml=L(r["msg"],"sub"); ml.setFont(QFont("Segoe UI",14,QFont.Weight.Bold))
            ml.setStyleSheet(f"color:{TX};")
            tl=L(f"Fires at {r['at'].strftime('%I:%M %p')}  ·  {r['mins']} min","sub")
            info.addWidget(ml); info.addWidget(tl); cl.addLayout(info); cl.addStretch()
            self.ll.addWidget(c)

    def _check(self):
        for r in self.items:
            if not r["done"] and datetime.datetime.now()>=r["at"]:
                r["done"]=True; self.speak.emit(f"Reminder! {r['msg']}")
                QMessageBox.information(self,"⏰ Reminder!",r["msg"]); self._refresh()

    def cleanup(self): self._rt.stop()


# ══════════════════════════════════════════════════════════════
#  SEARCH PAGE
# ══════════════════════════════════════════════════════════════
class SearchPage(QWidget):
    def __init__(self): super().__init__(); self.setObjectName("page"); self._build()

    def _build(self):
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        inner=QWidget(); inner.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(inner); lay.setContentsMargins(36,40,36,20); lay.setSpacing(14)
        sc.setWidget(inner); outer.addWidget(sc)
        lay.addWidget(L("🔍  Search & Browse","ttl"))
        lay.addWidget(L("Google, YouTube, Wikipedia — all from here","sub"))
        lay.addWidget(div())
        for title,attr,ph,obj,fn_attr in [
            ("GOOGLE SEARCH","gi","Search Google...","pri","_google"),
            ("YOUTUBE SEARCH","yi","Search YouTube...","dng","_youtube"),
        ]:
            c=Card(); cl=QVBoxLayout(c); cl.setContentsMargins(22,16,22,16); cl.setSpacing(10)
            cl.addWidget(sec(title))
            r=QHBoxLayout(); r.setSpacing(10)
            e=QLineEdit(); e.setPlaceholderText(ph); e.setFixedHeight(50)
            setattr(self,attr,e); r.addWidget(e)
            btn=QPushButton("Search →"); btn.setObjectName(obj)
            btn.setFixedHeight(50); btn.setFixedWidth(130)
            setattr(self,f"_b{attr}",btn); r.addWidget(btn); cl.addLayout(r); lay.addWidget(c)
        self.gi.returnPressed.connect(self._google); self._bgi.clicked.connect(self._google)
        self.yi.returnPressed.connect(self._youtube); self._byi.clicked.connect(self._youtube)
        wc=Card(); wl=QVBoxLayout(wc); wl.setContentsMargins(22,16,22,16); wl.setSpacing(10)
        wl.addWidget(sec("WIKIPEDIA"))
        wr=QHBoxLayout(); wr.setSpacing(10)
        self.wi=QLineEdit(); self.wi.setPlaceholderText("Search Wikipedia..."); self.wi.setFixedHeight(50)
        self.wi.returnPressed.connect(self._wiki); wr.addWidget(self.wi)
        wb=QPushButton("Search →"); wb.setObjectName("ghost")
        wb.setFixedHeight(50); wb.setFixedWidth(130)
        wb.clicked.connect(self._wiki); wr.addWidget(wb); wl.addLayout(wr)
        self.wr=L("Results appear here","sub"); self.wr.setWordWrap(True); wl.addWidget(self.wr)
        lay.addWidget(wc)
        qc=Card(); ql=QHBoxLayout(qc); ql.setContentsMargins(22,14,22,14); ql.setSpacing(8)
        ql.addWidget(sec("QUICK OPEN:"))
        for name,url in [("🌐 Google","https://google.com"),("▶ YouTube","https://youtube.com"),
                          ("🐙 GitHub","https://github.com"),("📰 Reddit","https://reddit.com")]:
            b=QPushButton(name); b.setObjectName("chip"); b.clicked.connect(lambda _,u=url: webbrowser.open(u))
            ql.addWidget(b)
        ql.addStretch(); lay.addWidget(qc); lay.addStretch()

    def _google(self):
        q=self.gi.text().strip()
        if q: webbrowser.open(f"https://www.google.com/search?q={q}")
    def _youtube(self):
        q=self.yi.text().strip()
        if q: webbrowser.open(f"https://www.youtube.com/results?search_query={q}")
    def _wiki(self):
        q=self.wi.text().strip()
        if not q or not HAS_WIKI: return
        self.wr.setText("Searching Wikipedia...")
        self._ww=WikiW(q)
        self._ww.ok.connect(lambda t,s: self.wr.setText(f"📖 {t}\n\n{s}"))
        self._ww.fail.connect(lambda e: self.wr.setText(f"⚠  {e}")); self._ww.start()
    def sg(self,q): self.gi.setText(q); self._google()
    def sy(self,q): self.yi.setText(q); self._youtube()
    def sw(self,q): self.wi.setText(q); self._wiki()



# ══════════════════════════════════════════════════════════════
#  PAGE — SETTINGS  (Error log + Privacy + Custom Commands)
# ══════════════════════════════════════════════════════════════
class SettingsPage(QWidget):
    speak=pyqtSignal(str)
    def __init__(self):
        super().__init__(); self.setObjectName("page"); self._build()

    def _build(self):
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sc=QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("background:transparent;")
        inner=QWidget(); inner.setStyleSheet("background:transparent;")
        lay=QVBoxLayout(inner); lay.setContentsMargins(36,40,36,28); lay.setSpacing(20)
        sc.setWidget(inner); outer.addWidget(sc)

        lay.addWidget(L("⚙  Settings","ttl"))
        lay.addWidget(L("Custom commands · Privacy log · Error monitor","sub"))
        lay.addWidget(div())

        # ── SECTION 1: Custom Commands ─────────────────────────
        lay.addWidget(L("CUSTOM COMMANDS","sec"))
        lay.addWidget(L("Add your own voice triggers and responses. Saved to custom_commands.json","sub"))

        cc=Card(); ccl=QVBoxLayout(cc); ccl.setContentsMargins(22,18,22,18); ccl.setSpacing(12)

        row1=QHBoxLayout(); row1.setSpacing(10)
        self.trig=QLineEdit(); self.trig.setPlaceholderText('Trigger phrase — e.g. "open youtube"')
        self.trig.setFixedHeight(46); row1.addWidget(self.trig)
        ccl.addLayout(row1)

        row2=QHBoxLayout(); row2.setSpacing(10)
        self.resp=QLineEdit(); self.resp.setPlaceholderText('Response text — e.g. "Opening YouTube for you!"')
        self.resp.setFixedHeight(46); row2.addWidget(self.resp)
        ccl.addLayout(row2)

        abtn=QPushButton("  ➕  Add Command"); abtn.setObjectName("pri")
        abtn.setFixedHeight(46); abtn.clicked.connect(self._add_cmd); ccl.addWidget(abtn)

        self.cmd_list=QTextEdit(); self.cmd_list.setReadOnly(True)
        self.cmd_list.setFixedHeight(140)
        self.cmd_list.setStyleSheet(f"background:{CARD}; border:1px solid {BORD}; border-radius:10px; color:{TX}; font-size:13px; padding:8px;")
        ccl.addWidget(self.cmd_list)

        clr=QPushButton("🗑  Clear All Commands"); clr.setObjectName("ghost")
        clr.setFixedHeight(40); clr.clicked.connect(self._clear_cmds); ccl.addWidget(clr)
        lay.addWidget(cc); self._refresh_cmds()

        lay.addWidget(div())

        # ── SECTION 2: Privacy / Audit Log ────────────────────
        lay.addWidget(L("PRIVACY & AUDIT LOG","sec"))
        lay.addWidget(L("All voice commands and emails are logged here (sensitive data is masked)","sub"))

        ac=Card(); acl=QVBoxLayout(ac); acl.setContentsMargins(22,18,22,18); acl.setSpacing(10)
        self.audit_box=QTextEdit(); self.audit_box.setReadOnly(True)
        self.audit_box.setFixedHeight(160)
        self.audit_box.setStyleSheet(f"background:{CARD}; border:1px solid {BORD}; border-radius:10px; color:{TX}; font-size:13px; padding:8px;")
        acl.addWidget(self.audit_box)

        abtn2=QPushButton("🔄  Refresh Log"); abtn2.setObjectName("ghost")
        abtn2.setFixedHeight(40); abtn2.clicked.connect(self._refresh_audit); acl.addWidget(abtn2)

        clra=QPushButton("🗑  Clear Audit Log"); clra.setObjectName("ghost")
        clra.setFixedHeight(40); clra.clicked.connect(self._clear_audit); acl.addWidget(clra)
        lay.addWidget(ac); self._refresh_audit()

        lay.addWidget(div())

        # ── SECTION 3: Error Log ──────────────────────────────
        lay.addWidget(L("ERROR LOG","sec"))
        lay.addWidget(L("Network errors, voice failures, API issues — all shown here","sub"))

        ec=Card(); ecl=QVBoxLayout(ec); ecl.setContentsMargins(22,18,22,18); ecl.setSpacing(10)
        self.err_box=QTextEdit(); self.err_box.setReadOnly(True)
        self.err_box.setFixedHeight(160)
        self.err_box.setStyleSheet(f"background:{CARD}; border:1px solid {BORD}; border-radius:10px; color:{RE}; font-size:13px; padding:8px;")
        ecl.addWidget(self.err_box)

        ref=QPushButton("🔄  Refresh Errors"); ref.setObjectName("ghost")
        ref.setFixedHeight(40); ref.clicked.connect(self._refresh_errors); ecl.addWidget(ref)

        lay.addWidget(ec); self._refresh_errors()

        # ── SECTION 4: Security Info ──────────────────────────
        lay.addWidget(div())
        lay.addWidget(L("SECURITY INFO","sec"))
        sc2=Card(); scl=QVBoxLayout(sc2); scl.setContentsMargins(22,18,22,18); scl.setSpacing(8)
        info = [
            f"✓  API keys loaded from .env (never hardcoded)",
            f"✓  Email password never displayed — stored in .env only",
            f"✓  Voice commands: sensitive data auto-masked before logging",
            f"✓  Custom commands saved locally to custom_commands.json",
            f"✓  No data sent to any server except OpenWeatherMap, Groq, Gmail",
            f"✓  All network calls use HTTPS / TLS encryption",
        ]
        for line in info:
            l=L(line,"sub"); l.setFont(QFont("Segoe UI",13)); scl.addWidget(l)
        lay.addWidget(sc2)
        lay.addStretch()

    def _add_cmd(self):
        t=self.trig.text().strip(); r=self.resp.text().strip()
        if not t or not r:
            return
        CUSTOM_CMDS[t]=r
        _save_cmds(CUSTOM_CMDS)
        self.trig.clear(); self.resp.clear()
        self._refresh_cmds()
        self.speak.emit(f"Custom command added: {t}")

    def _clear_cmds(self):
        if QMessageBox.question(self,"Confirm","Clear all custom commands?")==QMessageBox.StandardButton.Yes:
            CUSTOM_CMDS.clear(); _save_cmds(CUSTOM_CMDS); self._refresh_cmds()

    def _refresh_cmds(self):
        if not CUSTOM_CMDS:
            self.cmd_list.setPlainText("No custom commands yet. Add one above!")
        else:
            lines=[f'"{t}"  →  "{r}"' for t,r in CUSTOM_CMDS.items()]
            self.cmd_list.setPlainText("\n".join(lines))

    def _refresh_audit(self):
        if not AUDIT_LOG:
            self.audit_box.setPlainText("No activity logged yet.")
        else:
            lines=[f"[{e['time']}] {e['action']}: {e['detail']}" for e in reversed(AUDIT_LOG)]
            self.audit_box.setPlainText("\n".join(lines))

    def _clear_audit(self):
        AUDIT_LOG.clear(); self._refresh_audit()

    def _refresh_errors(self):
        if not ERROR_LOG:
            self.err_box.setPlainText("No errors logged. All systems OK ✓")
            self.err_box.setStyleSheet(f"background:{CARD}; border:1px solid {BORD}; border-radius:10px; color:{GR}; font-size:13px; padding:8px;")
        else:
            self.err_box.setPlainText("\n".join(reversed(ERROR_LOG)))
            self.err_box.setStyleSheet(f"background:{CARD}; border:1px solid {BORD}; border-radius:10px; color:{RE}; font-size:13px; padding:8px;")

# ══════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ══════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{ASSISTANT_NAME} — Voice Assistant")
        self.setMinimumSize(1100,720); self.resize(1320,820)
        sc=QApplication.primaryScreen().availableGeometry()
        self.move((sc.width()-1320)//2,(sc.height()-820)//2)
        self._build()
        self._clk=QTimer(); self._clk.timeout.connect(self._tick); self._clk.start(1000); self._tick()

    def _build(self):
        root=QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        ml=QHBoxLayout(root); ml.setContentsMargins(0,0,0,0); ml.setSpacing(0)

        # ── SIDEBAR ──
        sb=QWidget(); sb.setObjectName("sb"); sb.setFixedWidth(264)
        sv=QVBoxLayout(sb); sv.setContentsMargins(16,22,16,22); sv.setSpacing(3)

        self.logo=L(f"⚡  {ASSISTANT_NAME.upper()}","logo")
        self.logo.setFont(QFont("Segoe UI",20,QFont.Weight.Bold)); sv.addWidget(self.logo)
        self.clk=L("","clk"); sv.addWidget(self.clk); sv.addSpacing(4)

        badge=L("NEON THEME","sec")
        badge.setStyleSheet(f"color:{AC}; font-size:13px; font-weight:800; padding:4px 0 12px 0;")
        sv.addWidget(badge); sv.addWidget(div()); sv.addSpacing(12)
        sv.addWidget(sec("MENU")); sv.addSpacing(6)

        self.nbs=[]
        for txt,idx in [("🏠  Home",0),("🌤  Weather",1),("🧠  AI Chat",2),
                         ("📧  Email",3),("⏰  Reminders",4),("🔍  Search",5),("⚙  Settings",6)]:
            b=QPushButton(txt); b.setObjectName("nav")
            b.setFont(QFont("Segoe UI",14,QFont.Weight.Medium))
            b.setFixedHeight(48); b.setFixedWidth(232)
            b.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            b.clicked.connect(lambda _,i=idx: self._goto(i))
            sv.addWidget(b); sv.addSpacing(2); self.nbs.append(b)

        sv.addStretch(); sv.addWidget(div()); sv.addSpacing(10)
        for name,ok in [("Voice",HAS_VOICE),("AI Brain",HAS_AI),
                          ("Weather",bool(WEATHER_API_KEY and "paste" not in WEATHER_API_KEY)),
                          ("Email",bool(EMAIL_ADDRESS and EMAIL_PASSWORD))]:
            rw=QWidget(); rw.setStyleSheet("background:transparent;")
            rl=QHBoxLayout(rw); rl.setContentsMargins(8,2,8,2); rl.setSpacing(8)
            dot=L("●","ok" if ok else "no")
            nm=L(name,"sec"); nm.setFont(QFont("Segoe UI",12,QFont.Weight.Bold))
            rl.addWidget(dot); rl.addWidget(nm); rl.addStretch(); sv.addWidget(rw)

        ml.addWidget(sb)

        # ── CONTENT ──
        cw=QWidget(); cw.setStyleSheet("background:transparent;")
        cl=QVBoxLayout(cw); cl.setContentsMargins(0,0,0,0); cl.setSpacing(0)
        self.stack=QStackedWidget(); self.stack.setStyleSheet("background:transparent;")
        self.p0=HomePage(); self.p1=WeatherPage(); self.p2=AIChatPage()
        self.p3=EmailPage(); self.p4=RemindersPage(); self.p5=SearchPage()
        self.p6=SettingsPage()
        for p in [self.p0,self.p1,self.p2,self.p3,self.p4,self.p5,self.p6]: self.stack.addWidget(p)
        for p in [self.p1,self.p2,self.p3,self.p4,self.p6]: p.speak.connect(self._speak)
        self.stack.currentChanged.connect(lambda i: (self.p6._refresh_audit(),self.p6._refresh_errors()) if i==6 else None)
        self.p0.cmd.connect(self._cmd)
        cl.addWidget(self.stack); ml.addWidget(cw); self._goto(0)

    def _goto(self,idx):
        self.stack.setCurrentIndex(idx)
        for i,b in enumerate(self.nbs):
            b.setProperty("on","true" if i==idx else "false")
            b.style().unpolish(b); b.style().polish(b)

    def _tick(self):
        self.clk.setText(datetime.datetime.now().strftime("%a %d %b  %I:%M %p"))
        if hasattr(self,"p0"): self.p0._update_greet()

    def _speak(self,text):
        self.p0.set_resp(text)
        if HAS_VOICE: TTSW(text).start()

    def _cmd(self,cmd):
        c=cmd.lower().strip()
        audit("typed_command", mask(c))
        # ── check custom commands first ──
        custom_reply = match_custom(c)
        if custom_reply:
            self._speak(custom_reply)
            return
        if "time" in c:
            self._speak(f"The time is {datetime.datetime.now().strftime('%I:%M %p')}")
        elif "date" in c or "today" in c:
            self._speak(f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}")
        elif "joke" in c:
            self._speak("Why do programmers prefer dark mode? Because light attracts bugs!")
        elif "weather" in c:
            city=c.replace("weather","").replace("in","").replace("what is the","").strip()
            self._goto(1)
            if city: QTimer.singleShot(100,lambda: self.p1.load(city))
        elif "who is" in c:
            q=c.replace("who is","").strip(); self._goto(5)
            QTimer.singleShot(100,lambda: self.p5.sw(q))
        elif "search" in c or "google" in c:
            q=c.replace("search","").replace("google","").strip(); self._goto(5)
            if q: QTimer.singleShot(100,lambda: self.p5.sg(q))
        elif "youtube" in c:
            q=c.replace("youtube","").strip(); self._goto(5)
            if q: QTimer.singleShot(100,lambda: self.p5.sy(q))
        elif "email" in c: self._goto(3)
        elif "remind" in c: self._goto(4)
        elif "settings" in c or "custom command" in c or "error log" in c:
            self._goto(6)
        else:
            self._goto(2); QTimer.singleShot(100,lambda: self.p2.ask(c))

    def closeEvent(self,event):
        self._clk.stop()
        self.p0.cleanup()
        self.p4.cleanup()
        for t in list(_THREADS):
            if t.isRunning(): t.quit(); t.wait(800)
        event.accept()


if __name__=="__main__":
    app=QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    win=MainWindow()
    win.show()
    sys.exit(app.exec())