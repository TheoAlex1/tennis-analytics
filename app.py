import streamlit as st
import sqlite3, pandas as pd, numpy as np, plotly.express as px
from datetime import datetime

st.set_page_config(page_title="CourtEdge • Tennis Quant", page_icon="logo.svg", layout="wide")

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
    .stTabs [data-baseweb="tab-list"] { gap: 12px; background-color: transparent; }
    .stTabs [data-baseweb="tab"] {
        background-color: #131A2A;
        border-radius: 8px;
        padding: 8px 18px;
        border: 1px solid rgba(255,255,255,0.06);
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(0, 230, 118, 0.15) !important;
        border-color: #00E676 !important;
        color: #00E676 !important;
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

st.markdown('<div style="display:flex;align-items:center;gap:14px;margin-bottom:6px;"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2NCA2NCIgd2lkdGg9IjU0IiBoZWlnaHQ9IjU0Ij48cmVjdCB4PSIyIiB5PSIyIiB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHJ4PSIxNiIgZmlsbD0iIzBGMTcyQSIgc3Ryb2tlPSIjRDRBRjM3IiBzdHJva2Utd2lkdGg9IjIiLz48cmVjdCB4PSI1IiB5PSI1IiB3aWR0aD0iNTQiIGhlaWdodD0iNTQiIHJ4PSIxMyIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjMDBFNjc2IiBzdHJva2Utd2lkdGg9IjEuOCIvPjxwb2x5Z29uIHBvaW50cz0iMzIsMTQgNTIsMjYgMzIsNTAgMTIsMzgiIGZpbGw9Im5vbmUiIHN0cm9rZT0iI0ZGRkZGRiIgc3Ryb2tlLW9wYWNpdHk9IjAuNDUiIHN0cm9rZS13aWR0aD0iMS41Ii8+PGxpbmUgeDE9IjIyIiB5MT0iMjYiIHgyPSI0MiIgeTI9IjM4IiBzdHJva2U9IiNGRkZGRkYiIHN0cm9rZS1vcGFjaXR5PSIwLjc1IiBzdHJva2Utd2lkdGg9IjIiLz48cGF0aCBkPSJNIDE5IDM3IFEgMzIgMzQgNDUgMjIiIGZpbGw9Im5vbmUiIHN0cm9rZT0iIzAwRTY3NiIgc3Ryb2tlLXdpZHRoPSIzLjUiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIvPjxjaXJjbGUgY3g9IjQ2IiBjeT0iMjEiIHI9IjQiIGZpbGw9IiMwMEU2NzYiLz48L3N2Zz4=" width="54" height="54" style="flex-shrink:0;"/><div><div style="font-size:1.65rem;font-weight:800;color:#F8FAFC;line-height:1.1;">Court<span style="color:#00E676;">Edge</span></div><div style="font-size:0.72rem;font-weight:600;letter-spacing:1.6px;color:#94A3B8;margin-top:3px;">QUANT TENNIS ANALYTICS</div></div></div>', unsafe_allow_html=True)
st.caption("Inteligência Estatística • Raio-X de Padrões • Montador Interativo")

with st.sidebar:
    st.markdown("### 💳 Banca & Risco")
    initial_bankroll = st.number_input("Banca Inicial (€)", min_value=10.0, value=100.0, step=10.0)
    realized_profit = df_bets["profit"].sum() if not df_bets.empty else 0.0
    current_bankroll = round(initial_bankroll + realized_profit, 2)
    st.metric("Saldo Atual", f"{current_bankroll:.2f} €", f"{realized_profit:+.2f} €")
    st.divider()
    stake_mode = st.radio("Modelo de Stake", ["Kelly Fracionado (25%)", "Stake Fixa (1.5%)"])
    max_stake_pct = st.slider("Teto Máximo (%)", 1.0, 5.0, 3.0, 0.5)
    st.divider()
    st.markdown("### 🎛️ Filtros do Modelo")
    min_prob = st.slider("Probabilidade Mínima (%)", 50, 90, 60, 1)
    max_legs = st.selectbox("Pré-selecionar Melhores Jogos", [1, 2, 3, 4], index=1)
    market_pref = st.selectbox("Foco do Bilhete", ["Todos os Mercados", "Só 3 Sets / Ambas 1 Set", "Só Vencedor Direto"])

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
                stake_pct = min(1.5, max_stake_pct)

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
                if st.button("💾 Registar Este Bilhete no Diário", type="primary", use_container_width=True):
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

