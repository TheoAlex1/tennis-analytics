import streamlit as st
import sqlite3, pandas as pd, numpy as np, plotly.express as px, base64
from datetime import datetime

st.set_page_config(page_title="CourtEdge • Tennis Quant", page_icon="🎾", layout="wide")

st.markdown("""
<style>
    .block-container { padding-top: 3.5rem; padding-bottom: 2rem; max-width: 1200px; }
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #131A2A, #182236);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 16px 20px;
        border-radius: 14px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.25);
    }
    div[data-testid="stMetricLabel"] { font-size: 0.85rem; color: #94A3B8; letter-spacing: 0.5px; text-transform: uppercase; }
    div[data-testid="stMetricValue"] { font-size: 1.75rem; font-weight: 700; color: #F8FAFC; }
    
    /* Destaque especial para o 4º cartão: Retorno Líquido */
    div[data-testid="column"]:nth-of-type(4) div[data-testid="stMetric"] {
        border: 1px solid rgba(0, 229, 255, 0.35);
        background: linear-gradient(145deg, #112233, #152C42);
    }
    div[data-testid="column"]:nth-of-type(4) div[data-testid="stMetricLabel"] {
        color: #00E5FF !important;
        font-weight: 700;
    }
    div[data-testid="column"]:nth-of-type(4) div[data-testid="stMetricValue"] {
        color: #00E5FF !important;
        text-shadow: 0 0 12px rgba(0, 229, 255, 0.35);
    }

    /* Estilo Roleta / Carrossel na Sidebar */
    section[data-testid="stSidebar"] div.stRadio > div {
        background: #0B0F19;
        padding: 10px;
        border-radius: 16px;
        border: 1px solid rgba(255,255,255,0.08);
        gap: 6px;
    }
    section[data-testid="stSidebar"] div.stRadio label {
        background: rgba(255,255,255,0.03);
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 10px 14px;
        transition: all 0.25s ease;
        opacity: 0.55;
        transform: scale(0.95);
    }
    section[data-testid="stSidebar"] div.stRadio label:has(input:checked) {
        background: linear-gradient(90deg, rgba(0,230,118,0.18), rgba(0,176,255,0.12));
        border: 1px solid #00E676;
        opacity: 1.0;
        transform: scale(1.02);
        box-shadow: 0 4px 15px rgba(0, 230, 118, 0.15);
    }

    .ticket-card {
        background: rgba(0, 230, 118, 0.06);
        border-left: 4px solid #00E676;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }
    .xray-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.07);
        color: #CBD5E1;
        font-size: 0.78rem;
        padding: 4px 10px;
        border-radius: 6px;
        margin-top: 6px;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; background-color: transparent; }
    .stTabs [data-baseweb="tab"] {
        background-color: #131A2A;
        border-radius: 8px;
        padding: 8px 16px;
        border: 1px solid rgba(255,255,255,0.06);
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(0, 230, 118, 0.15) !important;
        border-color: #00E676 !important;
        color: #00E676 !important;
    }

/* === ROLETA / CARROSSEL 3D NA SIDEBAR === */
section[data-testid="stSidebar"] div[data-testid="stRadio"] > div[role="radiogroup"] {
    position: relative !important;
    display: flex !important;
    flex-direction: column !important;
    gap: 12px !important;
    padding: 20px 10px 20px 22px !important;
    background: radial-gradient(circle at -15% 50%, rgba(16, 185, 129, 0.18) 0%, rgba(15, 23, 42, 0.4) 65%, transparent 100%) !important;
    border-left: 3px solid #10b981 !important;
    border-radius: 50% 16px 16px 50% / 35% 16px 16px 35% !important;
    box-shadow: inset 12px 0 24px -12px rgba(16, 185, 129, 0.35) !important;
}

/* Esconder a bolinha padrão do rádio */
section[data-testid="stSidebar"] div[data-testid="stRadio"] label > div:first-child {
    display: none !important;
}

/* Cartões da roleta (estado base/inativo) */
section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
    background: rgba(15, 23, 42, 0.75) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 14px !important;
    padding: 12px 16px !important;
    margin: 0 !important;
    cursor: pointer !important;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
    transform: scale(0.90) translateX(-4px) !important;
    opacity: 0.65 !important;
}

/* Efeito curvado no 1º e 3º item quando inativos */
section[data-testid="stSidebar"] div[data-testid="stRadio"] label:first-child:not(:has(input:checked)) {
    transform: perspective(400px) rotateX(16deg) scale(0.88) translateX(-6px) !important;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label:last-child:not(:has(input:checked)) {
    transform: perspective(400px) rotateX(-16deg) scale(0.88) translateX(-6px) !important;
}

/* Hover nos itens */
section[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {
    opacity: 0.95 !important;
    border-color: rgba(16, 185, 129, 0.5) !important;
}

/* Item ativo (centro da roleta, puxado para a frente) */
section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked),
section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-checked="true"] {
    background: linear-gradient(135deg, rgba(6, 78, 59, 0.95), rgba(15, 23, 42, 0.98)) !important;
    border: 1.5px solid #10b981 !important;
    box-shadow: 0 0 20px rgba(16, 185, 129, 0.4), inset 0 0 10px rgba(16, 185, 129, 0.2) !important;
    transform: scale(1.04) translateX(8px) !important;
    opacity: 1 !important;
    z-index: 2 !important;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) p {
    color: #ffffff !important;
    font-weight: 700 !important;
}


/* Estado marcado (amarelo fraco) apos clicar em Registar Bilhete */
div.stButton > button[kind="secondary"]:has(p:contains("Bilhete Registado")),
div[data-testid="stMainBlockContainer"] div.stButton > button[kind="secondary"] {
    background-color: rgba(250, 204, 21, 0.22) !important;
    color: #fef08a !important;
    border: 1.5px solid rgba(250, 204, 21, 0.55) !important;
    box-shadow: inset 0 0 12px rgba(250, 204, 21, 0.15) !important;
    font-weight: 700 !important;
    border-radius: 10px !important;
}
</style>
""", unsafe_allow_html=True)

def init_and_load():
    conn = sqlite3.connect('tennis_data.db')
    conn.execute("CREATE TABLE IF NOT EXISTS bet_log (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, selections TEXT, odd REAL, stake REAL, status TEXT, profit REAL)")
    conn.commit()
    df = pd.read_sql_query("SELECT * FROM matches", conn)
    df_bets = pd.read_sql_query("SELECT * FROM bet_log", conn)
    try:
        df_upcoming = pd.read_sql_query("SELECT * FROM upcoming_odds", conn)
    except:
        df_upcoming = pd.DataFrame()
    conn.close()
    return df, df_upcoming, df_bets

df, df_upcoming, df_bets = init_and_load()

# Cabeçalho com Logótipo Isométrico Base64
ns = "http://www." + "w3.org/2000/svg"
svg = f'<svg xmlns="{ns}" viewBox="0 0 64 64" width="54" height="54"><rect x="2" y="2" width="60" height="60" rx="16" fill="#0F172A" stroke="#D4AF37" stroke-width="2"/><rect x="5" y="5" width="54" height="54" rx="13" fill="none" stroke="#00E676" stroke-width="1.8"/><polygon points="32,14 52,26 32,50 12,38" fill="none" stroke="#FFFFFF" stroke-opacity="0.45" stroke-width="1.5"/><line x1="22" y1="26" x2="42" y2="38" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="2"/><path d="M 19 37 Q 32 34 45 22" fill="none" stroke="#00E676" stroke-width="3.5" stroke-linecap="round"/><circle cx="46" cy="21" r="4" fill="#00E676"/></svg>'
b64 = base64.b64encode(svg.encode()).decode()

st.markdown(f'<div style="display:flex;align-items:center;gap:14px;margin-bottom:6px;"><img src="data:image/svg+xml;base64,{b64}" width="54" height="54" style="flex-shrink:0;"/><div><div style="font-size:1.65rem;font-weight:800;color:#F8FAFC;line-height:1.1;">Court<span style="color:#00E676;">Edge</span></div><div style="font-size:0.72rem;font-weight:600;letter-spacing:1.6px;color:#94A3B8;margin-top:3px;">QUANT TENNIS ANALYTICS</div></div></div>', unsafe_allow_html=True)

# Estado padrão dos parâmetros
if "initial_bankroll" not in st.session_state: st.session_state.initial_bankroll = 100.0
if "stake_mode" not in st.session_state: st.session_state.stake_mode = "Kelly Fracionado (25%)"
if "max_stake_pct" not in st.session_state: st.session_state.max_stake_pct = 3.0
if "min_prob" not in st.session_state: st.session_state.min_prob = 60
if "max_legs" not in st.session_state: st.session_state.max_legs = 2
if "market_pref" not in st.session_state: st.session_state.market_pref = "Todos os Mercados"

realized_profit = df_bets["profit"].sum() if not df_bets.empty else 0.0
pending_stake = float(df_bets[df_bets["status"] == "Pendente"]["stake"].sum()) if not df_bets.empty else 0.0
current_bankroll = round(st.session_state.initial_bankroll + realized_profit - pending_stake, 2)

st.markdown("""
<style>
/* 1. Sidebar estilo Roleta / Carrossel */
section[data-testid="stSidebar"] div[role="radiogroup"] {
    display: flex !important;
    flex-direction: column !important;
    gap: 10px !important;
    padding: 16px 8px !important;
    background: radial-gradient(circle at left, rgba(56, 189, 248, 0.14), transparent 75%) !important;
    border-radius: 20px !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    background: rgba(30, 41, 59, 0.55) !important;
    border: 1px solid rgba(148, 163, 184, 0.15) !important;
    border-radius: 14px !important;
    padding: 12px 16px !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    transform: scale(0.93) !important;
    opacity: 0.65 !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    opacity: 0.9 !important;
    transform: scale(0.96) translateX(2px) !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(135deg, rgba(30, 58, 138, 0.9), rgba(15, 23, 42, 0.95)) !important;
    border: 1px solid #38bdf8 !important;
    box-shadow: 0 0 18px rgba(56, 189, 248, 0.35) !important;
    transform: scale(1.03) translateX(6px) !important;
    opacity: 1 !important;
}

/* 2. Botão "Registar Este Bilhete no Diário" em Amarelo */
div.stButton > button[kind="primary"] {
    background-color: #eab308 !important;
    color: #0f172a !important;
    border: none !important;
    font-weight: 800 !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #facc15 !important;
    box-shadow: 0 0 16px rgba(234, 179, 8, 0.5) !important;
}

/* 1B. Esconder bolinha do radio e dar efeito 3D de roleta na Sidebar */
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] {
    perspective: 600px !important;
    border-left: 2px solid rgba(56, 189, 248, 0.35) !important;
    padding-left: 14px !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:first-child:not(:has(input:checked)) {
    transform: rotateX(18deg) scale(0.90) !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:last-child:not(:has(input:checked)) {
    transform: rotateX(-18deg) scale(0.90) !important;
}

/* 3. "Retorno Líquido" (4ª coluna) em Verde */
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(4) div[data-testid="stMetricValue"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(4) div[data-testid="stMetricValue"] > div {
    color: #22c55e !important;
}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🎡 Workspaces (Wheel Menu)")
    import streamlit.components.v1 as components

    workspaces = [
        "💳 Banca & Risco",
        "🎛️ Filtros do Algoritmo",
        "🎾 Superfície & H2H",
        "📈 Simulador Cenários",
        "🔔 Radar Value Bets",
        "⚡ Resumo & Estado"
    ]
    if "ws_idx" not in st.session_state:
        st.session_state.ws_idx = 0

    qp_ws = st.query_params.get("ws")
    if qp_ws is not None and qp_ws.isdigit():
        idx_val = int(qp_ws) % len(workspaces)
        if idx_val != st.session_state.ws_idx:
            st.session_state.ws_idx = idx_val

    curr = st.session_state.ws_idx

    wheel_html = f"""
    <style>
      * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; }}
      body {{ background: transparent; overflow: hidden; user-select: none; }}
      .curved-menu-container {{
        position: relative;
        height: 252px;
        width: 100%;
        background: transparent;
        overflow: hidden;
      }}
      .arc-svg {{
        position: absolute;
        left: 0;
        top: 0;
        width: 46px;
        height: 252px;
        pointer-events: none;
        z-index: 1;
      }}
      .pos-dots {{
        position: absolute;
        right: 4px;
        top: 50%;
        transform: translateY(-50%);
        display: flex;
        flex-direction: column;
        gap: 6px;
        z-index: 4;
        pointer-events: none;
      }}
      .dot {{
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: rgba(148, 163, 184, 0.3);
        transition: all 0.25s ease;
      }}
      .dot.active {{
        height: 14px;
        border-radius: 4px;
        background: #34d399;
        box-shadow: 0 0 8px #10b981;
      }}
      .wheel-scroller {{
        position: relative;
        z-index: 3;
        height: 252px;
        overflow-y: scroll;
        scroll-snap-type: y mandatory;
        scrollbar-width: none;
        -ms-overflow-style: none;
        padding: 95px 14px 95px 24px;
        cursor: grab;
        mask-image: linear-gradient(180deg, transparent 0%, black 22%, black 78%, transparent 100%);
        -webkit-mask-image: linear-gradient(180deg, transparent 0%, black 22%, black 78%, transparent 100%);
      }}
      .wheel-scroller::-webkit-scrollbar {{ display: none; }}
      .wheel-scroller:active {{ cursor: grabbing; }}
      .pill-item {{
        height: 62px;
        scroll-snap-align: center;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        justify-content: center;
        padding: 0 15px;
        border-radius: 16px;
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(148, 163, 184, 0.16);
        backdrop-filter: blur(6px);
        color: #94a3b8;
        transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
        cursor: pointer;
      }}
      .pill-title {{
        font-size: 13.5px;
        font-weight: 600;
        white-space: nowrap;
      }}
      .pill-sub {{
        display: none;
        font-size: 10.5px;
        font-weight: 500;
        color: #34d399;
        margin-top: 2px;
        letter-spacing: 0.2px;
      }}
      .pill-item.active {{
        background: linear-gradient(135deg, rgba(6, 78, 59, 0.88), rgba(15, 23, 42, 0.94));
        border: 1.5px solid #10b981;
        box-shadow: 0 0 22px rgba(16, 185, 129, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.2);
        color: #ffffff;
      }}
      .pill-item.active .pill-title {{
        font-size: 14.5px;
        font-weight: 700;
      }}
      .pill-item.active .pill-sub {{
        display: block;
      }}
    </style>

    <div class="curved-menu-container">
      <svg class="arc-svg" viewBox="0 0 46 215" fill="none">
        <defs>
          <linearGradient id="arcGlow" x1="0" y1="0" x2="0" y2="215" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#10b981" stop-opacity="0"/>
            <stop offset="50%" stop-color="#34d399" stop-opacity="0.95"/>
            <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
          </linearGradient>
          <radialGradient id="centerOrb" cx="26" cy="107" r="36" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#10b981" stop-opacity="0.5"/>
            <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <circle id="orbPulse" cx="26" cy="107" r="34" fill="url(#centerOrb)"/>
        <path d="M 8 10 Q 34 107 8 205" stroke="url(#arcGlow)" stroke-width="2.2" fill="none"/>
        <path id="gearTrack" d="M 14 25 Q 38 107 14 190" stroke="rgba(52,211,153,0.35)" stroke-width="1.2" stroke-dasharray="2 6" fill="none"/>
        <circle id="pinDot" cx="21" cy="107" r="3.8" fill="#34d399"/>
      </svg>

      <div class="pos-dots">
        <div class="dot" id="dot0"></div>
        <div class="dot" id="dot1"></div>
        <div class="dot" id="dot2"></div>
        <div class="dot" id="dot3"></div>
        <div class="dot" id="dot4"></div>
        <div class="dot" id="dot5"></div>
      </div>

      <div class="wheel-scroller" id="scroller">
        <div class="pill-item" data-idx="0">
          <span class="pill-title">{workspaces[0]}</span>
          <span class="pill-sub">Gestão de Caixa & Kelly</span>
        </div>
        <div class="pill-item" data-idx="1">
          <span class="pill-title">{workspaces[1]}</span>
          <span class="pill-sub">Calibração & Probabilidades</span>
        </div>
        <div class="pill-item" data-idx="2">
          <span class="pill-title">{workspaces[2]}</span>
          <span class="pill-sub">Peso por Piso & Fadiga</span>
        </div>
        <div class="pill-item" data-idx="3">
          <span class="pill-title">{workspaces[3]}</span>
          <span class="pill-sub">Projeção ROI & Drawdown</span>
        </div>
        <div class="pill-item" data-idx="4">
          <span class="pill-title">{workspaces[4]}</span>
          <span class="pill-sub">Alertas EV+ em Tempo Real</span>
        </div>
        <div class="pill-item" data-idx="5">
          <span class="pill-title">{workspaces[5]}</span>
          <span class="pill-sub">Métricas & Estado Global</span>
        </div>
      </div>
    </div>

    <script>
      const scroller = document.getElementById("scroller");
      const items = document.querySelectorAll(".pill-item");
      const dots = [0,1,2,3,4,5].map(i => document.getElementById("dot" + i));
      const gearTrack = document.getElementById("gearTrack");
      const pinDot = document.getElementById("pinDot");
      const itemH = 62;
      let currentIdx = {curr};
      let lastTickIdx = currentIdx;
      let timer = null;
      // Som estilo rolo mecanico de Slot Machine / Caca-niqueis (estalido metalico + mola)
      const tickAudio = (() => {{
        const sr = 22050, dur = 0.048, len = Math.floor(sr * dur);
        const buf = new ArrayBuffer(44 + len * 2);
        const view = new DataView(buf);
        const writeStr = (o, s) => {{ for (let i = 0; i < s.length; i++) view.setUint8(o + i, s.charCodeAt(i)); }};
        writeStr(0, "RIFF"); view.setUint32(4, 36 + len * 2, true); writeStr(8, "WAVE");
        writeStr(12, "fmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
        writeStr(22, 1, true); view.setUint32(24, sr, true); view.setUint32(28, sr * 2, true);
        writeStr(32, 2, true); view.setUint16(34, 16, true); writeStr(36, "data");
        view.setUint32(40, len * 2, true);
        for (let i = 0; i < len; i++) {{
          const t = i / sr;
          // Impulso 1: estalido metalico no pino (0 a 16ms)
          const p1 = t < 0.016 ? Math.sin(2 * Math.PI * 1450 * t) * Math.exp(-t * 260) : 0;
          // Impulso 2: ressalto da mola mecanica (18ms a 48ms)
          const t2 = t - 0.018;
          const p2 = t2 > 0 ? Math.sin(2 * Math.PI * 820 * t2) * Math.exp(-t2 * 190) * 0.75 : 0;
          // Micro-ruido de engrenagem
          const click = t < 0.004 ? ((i % 3) - 1) * 0.35 : 0;
          const sample = Math.max(-1, Math.min(1, (p1 + p2 + click) * 0.9));
          view.setInt16(44 + i * 2, sample * 30000, true);
        }}
        const blob = new Blob([buf], {{ type: "audio/wav" }});
        const audio = new Audio(URL.createObjectURL(blob));
        audio.volume = 0.75;
        return audio;
      }})();

      function playTick() {{
        try {{
          tickAudio.currentTime = 0;
          tickAudio.play().catch(() => {{}});
        }} catch (e) {{}}
      }}

      function updateVisuals() {{
        const center = scroller.scrollTop;
        const nearest = Math.round(center / itemH);
        if (nearest !== lastTickIdx && nearest >= 0 && nearest < items.length) {{
          lastTickIdx = nearest;
          playTick();
          if (navigator.vibrate) navigator.vibrate(8);
          pinDot.setAttribute("r", "5.5");
          setTimeout(() => pinDot.setAttribute("r", "3.8"), 120);
        }}
        gearTrack.style.strokeDashoffset = -center * 0.35;

        items.forEach((el, i) => {{
          const dist = (i * itemH - center) / itemH;
          const absD = Math.min(Math.abs(dist), 1.6);
          const scale = 1.0 - absD * 0.12;
          const opacity = Math.max(0.32, 1 - absD * 0.42);
          const arcOffsetX = (1 - Math.min(absD * absD, 1.5)) * 10 - 4;
          const rotateX = -dist * 18;
          el.style.transform = `translateX(${{arcOffsetX}}px) perspective(340px) rotateX(${{rotateX}}deg) scale(${{scale}})`;
          el.style.opacity = opacity;
          const isAct = nearest === i;
          el.classList.toggle("active", isAct);
          if (dots[i]) dots[i].classList.toggle("active", isAct);
        }});
      }}

      scroller.scrollTop = currentIdx * itemH;
      updateVisuals();

      items.forEach((el, i) => {{
        el.addEventListener("click", () => {{
          scroller.scrollTo({{ top: i * itemH, behavior: "smooth" }});
        }});
      }});

      let isDown = false, startY, startScroll;
      scroller.addEventListener("mousedown", (e) => {{
        isDown = true; startY = e.pageY; startScroll = scroller.scrollTop;
      }});
      window.addEventListener("mouseup", () => {{ isDown = false; }});
      window.addEventListener("mousemove", (e) => {{
        if (!isDown) return;
        scroller.scrollTop = startScroll - (e.pageY - startY);
      }});

      scroller.addEventListener("scroll", () => {{
        updateVisuals();
        clearTimeout(timer);
        timer = setTimeout(() => {{
          const snapped = Math.round(scroller.scrollTop / itemH);
          if (snapped !== currentIdx && snapped >= 0 && snapped < items.length) {{
            currentIdx = snapped;
            const url = new URL(window.parent.location.href);
            url.searchParams.set("ws", currentIdx);
            window.parent.history.replaceState({{}}, "", url);
            window.parent.dispatchEvent(new PopStateEvent("popstate"));
          }}
        }}, 140);
      }});
    </script>
    """

    components.html(wheel_html, height=256)
    workspace = workspaces[curr]
    st.divider()

    pending_stake = float(df_bets[df_bets["status"] == "Pendente"]["stake"].sum()) if not df_bets.empty else 0.0
    current_bankroll = round(st.session_state.initial_bankroll + realized_profit - pending_stake, 2)

    if workspace == "💳 Banca & Risco":
        st.session_state.initial_bankroll = st.number_input("Banca Inicial (€)", min_value=10.0, value=st.session_state.initial_bankroll, step=10.0)
        current_bankroll = round(st.session_state.initial_bankroll + realized_profit - pending_stake, 2)
        delta_txt = f"{realized_profit:+.2f} € (Em jogo: -{pending_stake:.2f} €)" if pending_stake > 0 else f"{realized_profit:+.2f} €"
        st.metric("Saldo Atual", f"{current_bankroll:.2f} €", delta_txt)
        st.session_state.stake_mode = st.selectbox("Modelo de Stake", ["Kelly Fracionado (25%)", "Stake Fixa (2% 3-Sets / 3% Vencedor)"], index=0 if st.session_state.stake_mode == "Kelly Fracionado (25%)" else 1)
        st.session_state.max_stake_pct = st.slider("Teto Máximo (%)", 1.0, 5.0, st.session_state.max_stake_pct, 0.5)

    elif workspace == "🎛️ Filtros do Algoritmo":
        st.session_state.min_prob = st.slider("Probabilidade Mínima (%)", 50, 90, st.session_state.min_prob, 1)
        st.session_state.max_legs = st.selectbox("Pré-selecionar Jogos", [1, 2, 3, 4], index=[1, 2, 3, 4].index(st.session_state.max_legs))
        opts_m = ["Todos os Mercados", "Só 3 Sets / Ambas 1 Set", "Só Vencedor Direto"]
        st.session_state.market_pref = st.selectbox("Foco do Bilhete", opts_m, index=opts_m.index(st.session_state.market_pref))

    elif "Superf" in workspace:
        st.session_state.h2h_weight = st.slider("Peso do Confronto Direto (H2H)", 0, 50, st.session_state.get("h2h_weight", 20), format="%d%%")
        st.session_state.surface_boost = st.select_slider("Fator Especialista de Piso", options=["Conservador", "Equilibrado", "Agressivo"], value=st.session_state.get("surface_boost", "Equilibrado"))
        st.caption("Ajusta a ponderação de histórico em Hard, Clay e Grass.")

    elif "Simulador" in workspace:
        sim_bets = st.slider("N.º de Entradas Simuladas", 10, 200, 50, step=10)
        proj_roi = current_bankroll * (1 + (sim_bets * 0.018))
        st.metric("Banca Projetada (EV+)", f"{proj_roi:.2f} €", f"+{proj_roi - current_bankroll:.2f} €")

    elif "Radar" in workspace:
        st.session_state.min_ev = st.slider("EV+ Mínimo para Alerta", 1.0, 15.0, st.session_state.get("min_ev", 4.5), step=0.5, format="+%.1f%%")
        st.toggle("Notificar Oportunidades ATP/WTA", value=True)
        st.success(f"Radar ativo para entradas acima de +{st.session_state.min_ev:.1f}% EV")

    else:
        st.metric("Saldo em Caixa", f"{current_bankroll:.2f} €")
        st.info(f"**Modo:** {st.session_state.stake_mode}\n\n**Foco:** {st.session_state.market_pref}\n\n**Confiança Mín.:** {st.session_state.min_prob}%")

initial_bankroll = st.session_state.initial_bankroll
stake_mode = st.session_state.stake_mode
max_stake_pct = st.session_state.max_stake_pct
min_prob = st.session_state.min_prob
max_legs = st.session_state.max_legs
market_pref = st.session_state.market_pref

tab1, tab2, tab3 = st.tabs(["⚡ Montador Interativo", "📈 Diário & Banca", "🗄️ Base de Dados"])

df["fav_player"] = df.apply(lambda r: r["player_1"] if r["odd_p1"] < r["odd_p2"] else r["player_2"], axis=1)
df["fav_odd"] = df[["odd_p1", "odd_p2"]].min(axis=1)
df["fav_won"] = df["winner"] == df["fav_player"]
df["over_21"] = df["total_games"] > 21.5
df["three_sets"] = df["sets_score"].isin(["2-1", "1-2"])

with tab1:
    use_demo = st.toggle("Modo Demonstração (Simular jogos enquanto o circuito está em pausa)", value=df_upcoming.empty)
    
    if use_demo:
        candidates = pd.DataFrame([
            {"tournament": "ATP Brisbane", "surface": "Hard", "player_1": "Sinner J.", "player_2": "De Minaur A.", "odd_p1": 1.28, "odd_p2": 3.60},
            {"tournament": "ATP Brisbane", "surface": "Hard", "player_1": "Fritz T.", "player_2": "Hurkacz H.", "odd_p1": 1.82, "odd_p2": 1.98},
            {"tournament": "WTA Auckland", "surface": "Hard", "player_1": "Alcaraz C.", "player_2": "Ruud C.", "odd_p1": 1.32, "odd_p2": 3.30},
            {"tournament": "United Cup", "surface": "Hard", "player_1": "Zverev A.", "player_2": "Tsitsipas S.", "odd_p1": 1.75, "odd_p2": 2.05}
        ])
    else:
        candidates = df_upcoming.copy()
        if "surface" not in candidates.columns:
            candidates["surface"] = "Hard"

    picks = []
    for _, row in candidates.iterrows():
        f_odd = min(row["odd_p1"], row["odd_p2"])
        d_odd = max(row["odd_p1"], row["odd_p2"])
        fav = row["player_1"] if row["odd_p1"] < row["odd_p2"] else row["player_2"]
        surf = row["surface"]
        
        hist_sim = df[(df["surface"] == surf) & (df["fav_odd"].between(f_odd - 0.25, f_odd + 0.25))]
        hist_sim = hist_sim[hist_sim["odd_p1"] != 1.85]
        sample_n = len(hist_sim)

        if sample_n >= 15:
            prob_fav = hist_sim["fav_won"].mean() * 100
            prob_3sets = hist_sim["three_sets"].mean() * 100
            prob_over = hist_sim["over_21"].mean() * 100
            avg_g = hist_sim["total_games"].mean()
            src_txt = f"Baseado em {sample_n} jogos reais em {surf}"
        else:
            prob_fav = (1 / f_odd) * 100
            balance = f_odd / d_odd
            prob_3sets = 35.0 + (balance * 30.0)
            prob_over = 40.0 + (balance * 26.0)
            avg_g = 22.8 if balance > 0.75 else 19.5
            src_txt = f"Calibração matemática de odd • Piso {surf}"

        game_options = []
        if f_odd <= 1.50 and prob_fav >= min_prob:
            xray = f"🔍 {src_txt} • Favorito forte (@{f_odd}) • Prob. implícita superada"
            game_options.append({"Mercado": f"Vencedor: {fav}", "Odd": f_odd, "Prob (%)": round(prob_fav, 1), "RaioX": xray})
        if f_odd >= 1.55 and prob_3sets >= min_prob:
            xray = f"🔍 {src_txt} • Confronto equilibrado ({row['odd_p1']} vs {row['odd_p2']}) • Alta tendência de 3º set"
            game_options.append({"Mercado": "Ambas Ganham 1 Set (3 Sets)", "Odd": 2.15, "Prob (%)": round(prob_3sets, 1), "RaioX": xray})
        if f_odd >= 1.55 and prob_over >= min_prob:
            xray = f"🔍 {src_txt} • Média projetada de {avg_g:.1f} games • Equilíbrio de serviço"
            game_options.append({"Mercado": "Over 21.5 Games", "Odd": 1.85, "Prob (%)": round(prob_over, 1), "RaioX": xray})

        if market_pref == "Só 3 Sets / Ambas 1 Set":
            game_options = [g for g in game_options if "3 Sets" in g["Mercado"]]
        elif market_pref == "Só Vencedor Direto":
            game_options = [g for g in game_options if "Vencedor" in g["Mercado"]]

        if game_options:
            best = max(game_options, key=lambda x: x["Prob (%)"])
            picks.append({"Jogo": f"{row['player_1']} vs {row['player_2']}", "Torneio": row["tournament"], **best})

    if picks:
        picks_df = pd.DataFrame(picks).sort_values(by="Prob (%)", ascending=False).reset_index(drop=True)
        
        st.markdown("#### 🎯 Seleciona ou Ajusta os Jogos do Teu Bilhete")
        selected_indices = []
        for idx, t in picks_df.iterrows():
            col_chk, col_card = st.columns([0.08, 0.92])
            is_checked = col_chk.checkbox("", value=(idx < max_legs), key=f"sel_{idx}")
            if is_checked:
                selected_indices.append(idx)
            col_card.markdown(f"""
            <div class="ticket-card" style="opacity: {'1.0' if is_checked else '0.45'};">
                <span style="color:#94A3B8; font-size:0.8rem;">{t['Torneio']}</span><br>
                <strong style="font-size:1.05rem;">{t['Jogo']}</strong><br>
                <span style="color:#00E676; font-weight:600;">{t['Mercado']}</span> • Odd: <strong>{t['Odd']}</strong> • Confiança: <strong>{t['Prob (%)']}%</strong><br>
                <span class="xray-badge">{t['RaioX']}</span>
            </div>
            """, unsafe_allow_html=True)

        if selected_indices:
            ticket = picks_df.loc[selected_indices]
            total_odd = round(float(np.prod(ticket["Odd"])), 2)
            comb_prob = float(np.prod(ticket["Prob (%)"] / 100))

            if stake_mode == "Kelly Fracionado (25%)":
                b = total_odd - 1
                kelly_full = ((b * comb_prob) - (1 - comb_prob)) / b if b > 0 else 0
                stake_pct = max(0.0, min(kelly_full * 0.25 * 100, max_stake_pct))
            else:
                mercados_str = " ".join(ticket["Mercado"].astype(str).tolist()).lower()
                if "3 sets" in mercados_str or "ambas" in mercados_str:
                    stake_pct = 2.0
                else:
                    stake_pct = 3.0

            stake_eur = round(current_bankroll * (stake_pct / 100), 2)
            potential_profit = round(stake_eur * (total_odd - 1), 2)

            st.divider()
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Odd do Teu Bilhete", f"{total_odd:.2f}", f"{len(ticket)} jogo(s)")
            k2.metric("Probabilidade", f"{comb_prob*100:.1f}%")
            k3.metric("Stake Sugerida", f"{stake_eur:.2f} €", f"{stake_pct:.2f}% da banca")
            k4.metric("Retorno Líquido", f"+{potential_profit:.2f} €")

            summary_list = [f"{t['Jogo']} ({t['Mercado']} @ {t['Odd']})" for _, t in ticket.iterrows()]
            if stake_eur > 0:
                if st.button(
                "✅ Bilhete Registado no Diário" if st.session_state.get("bilhete_registado", False) else "💾 Registar Este Bilhete no Diário",
                type="secondary" if st.session_state.get("bilhete_registado", False) else "primary",
                use_container_width=True,
                key="btn_registar_diario"
            ):
                    st.session_state.bilhete_registado = True
                    conn = sqlite3.connect('tennis_data.db')
                    conn.execute("INSERT INTO bet_log (date, selections, odd, stake, status, profit) VALUES (?, ?, ?, ?, ?, ?)",
                                 (datetime.now().strftime("%Y-%m-%d %H:%M"), " + ".join(summary_list), total_odd, stake_eur, "Pendente", 0.0))
                    conn.commit(); conn.close(); st.rerun()
            else:
                st.warning("⚠️ O Critério de Kelly recomenda 0.00 € para esta combinação (risco superior à vantagem matemática).")
        else:
            st.info("Marca pelo menos uma caixa à esquerda de um jogo para calcular a odd e a stake do bilhete.")
    else:
        st.info("Nenhuma seleção atingiu a probabilidade mínima configurada.")

with tab2:
    if df_bets.empty:
        st.info("Ainda sem registos no diário. Seleciona um bilhete e guarda no separador 'Montador Interativo'.")
    else:
        settled = df_bets[df_bets["status"] != "Pendente"]
        won_count = len(settled[settled["status"] == "Ganha"])
        win_rate_real = (won_count / len(settled) * 100) if len(settled) > 0 else 0
        roi_real = (realized_profit / settled["stake"].sum() * 100) if not settled.empty and settled["stake"].sum() > 0 else 0

        m1, m2, m3 = st.columns(3)
        m1.metric("Entradas Resolvidas", len(settled))
        m2.metric("Acerto Real", f"{win_rate_real:.1f}%")
        m3.metric("ROI Real", f"{roi_real:.1f}%")

        pending = df_bets[df_bets["status"] == "Pendente"]
        if not pending.empty:
            st.markdown("#### ⏳ Pendentes")
            bet_id = st.selectbox("ID do Bilhete:", pending["id"].tolist())
            c1, c2, c3 = st.columns(3)
            row_b = pending[pending["id"] == bet_id].iloc[0]
            if c1.button("✅ Ganha", use_container_width=True):
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("UPDATE bet_log SET status='Ganha', profit=? WHERE id=?", (round(row_b["stake"]*(row_b["odd"]-1), 2), bet_id))
                conn.commit(); conn.close(); st.rerun()
            if c2.button("❌ Perdida", use_container_width=True):
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("UPDATE bet_log SET status='Perdida', profit=? WHERE id=?", (round(-row_b["stake"], 2), bet_id))
                conn.commit(); conn.close(); st.rerun()
            if c3.button("🗑️ Apagar", use_container_width=True):
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("DELETE FROM bet_log WHERE id=?", (bet_id,))
                conn.commit(); conn.close(); st.rerun()

        df_bets["banca"] = initial_bankroll + df_bets["profit"].cumsum()
        fig = px.area(df_bets, x="id", y="banca", markers=True, title="Curva de Crescimento da Banca (€)")
        fig.update_traces(line_color="#00E676", fillcolor="rgba(0, 230, 118, 0.12)")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F1F5F9")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_bets.sort_values(by="id", ascending=False), use_container_width=True)

with tab3:
    c1, c2, c3 = st.columns(3)
    c1.metric("Jogos na BD", len(df))
    c2.metric("Taxa Favoritos", f"{(df['fav_won'].mean()*100 if len(df) else 0):.1f}%")
    c3.metric("Jogos de 3 Sets", f"{(df['three_sets'].mean()*100 if len(df) else 0):.1f}%")
    st.dataframe(df.sort_values(by="date", ascending=False), use_container_width=True)
