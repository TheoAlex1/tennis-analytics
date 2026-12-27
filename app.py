import streamlit as st
import sqlite3, pandas as pd, numpy as np, plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Tennis Strategy & Bankroll Pro", layout="wide")
st.title("🎾 Tennis Strategy Builder & Gestão de Banca")

def init_and_load():
    conn = sqlite3.connect('tennis_data.db')
    conn.execute('''
    CREATE TABLE IF NOT EXISTS bet_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        selections TEXT,
        odd REAL,
        stake REAL,
        status TEXT,
        profit REAL
    )
    ''')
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

st.sidebar.header("💰 Gestão de Banca")
initial_bankroll = st.sidebar.number_input("Banca Inicial (€):", min_value=10.0, value=100.0, step=10.0)
realized_profit = df_bets["profit"].sum() if not df_bets.empty else 0.0
current_bankroll = round(initial_bankroll + realized_profit, 2)
st.sidebar.metric("Banca Atual Real (€)", f"{current_bankroll:.2f} €", f"{realized_profit:+.2f} €")

stake_mode = st.sidebar.radio("Método de Stake:", ["Kelly Fracionado (25%)", "Stake Fixa (1.5%)"])
max_stake_pct = st.sidebar.slider("Limite Máximo por Bilhete (%):", 1.0, 5.0, 3.0, 0.5)

st.sidebar.header("⚙️ Parâmetros do Padrão")
min_prob = st.sidebar.slider("Probabilidade Mínima (%):", 55, 90, 68, 1)
max_legs = st.sidebar.selectbox("Máximo de Jogos por Bilhete:", [1, 2, 3, 4], index=1)

tab1, tab2, tab3 = st.tabs(["🤖 Montador de Bilhetes", "📒 Diário & Evolução da Banca", "📊 Histórico & Padrões"])

df["fav_player"] = df.apply(lambda r: r["player_1"] if r["odd_p1"] < r["odd_p2"] else r["player_2"], axis=1)
df["fav_odd"] = df[["odd_p1", "odd_p2"]].min(axis=1)
df["fav_won"] = df["winner"] == df["fav_player"]
df["over_21"] = df["total_games"] > 21.5

with tab1:
    st.subheader("🎯 Bilhete Sugerido & Gestão de Risco")
    use_demo = st.checkbox("Simular jogos do dia caso o calendário ATP/WTA esteja em pausa", value=df_upcoming.empty)
    
    if use_demo:
        candidates = pd.DataFrame([
            {"tournament": "ATP Brisbane", "surface": "Hard", "player_1": "Sinner J.", "player_2": "De Minaur A.", "odd_p1": 1.28, "odd_p2": 3.60},
            {"tournament": "ATP Brisbane", "surface": "Hard", "player_1": "Fritz T.", "player_2": "Hurkacz H.", "odd_p1": 1.82, "odd_p2": 1.98},
            {"tournament": "WTA Auckland", "surface": "Hard", "player_1": "Alcaraz C.", "player_2": "Ruud C.", "odd_p1": 1.32, "odd_p2": 3.30},
            {"tournament": "United Cup", "surface": "Hard", "player_1": "Zverev A.", "player_2": "Tsitsipas S.", "odd_p1": 1.68, "odd_p2": 2.15}
        ])
    else:
        candidates = df_upcoming.copy()
        if "surface" not in candidates.columns:
            candidates["surface"] = "Hard"

    picks = []
    for _, row in candidates.iterrows():
        f_odd = min(row["odd_p1"], row["odd_p2"])
        fav = row["player_1"] if row["odd_p1"] < row["odd_p2"] else row["player_2"]
        hist_sim = df[(df["surface"] == row["surface"]) & (df["fav_odd"].between(f_odd - 0.25, f_odd + 0.25))]
        if len(hist_sim) < 3:
            hist_sim = df

        prob_fav = (hist_sim["fav_won"].mean() * 100) if len(hist_sim) > 0 else (1 / f_odd * 100)
        prob_over = (hist_sim["over_21"].mean() * 100) if len(hist_sim) > 0 else 50.0
        
        if f_odd <= 1.50 and prob_fav >= min_prob:
            picks.append({"Jogo": f"{row['player_1']} vs {row['player_2']}", "Mercado": f"Vencedor: {fav}", "Odd": f_odd, "Prob (%)": round(prob_fav, 1)})
        elif f_odd > 1.55 and prob_over >= min_prob:
            picks.append({"Jogo": f"{row['player_1']} vs {row['player_2']}", "Mercado": "Over 21.5 Games", "Odd": 1.85, "Prob (%)": round(prob_over, 1)})

    if picks:
        picks_df = pd.DataFrame(picks).sort_values(by="Prob (%)", ascending=False)
        ticket = picks_df.head(max_legs)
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

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Odd Combinada", f"{total_odd:.2f}")
        k2.metric("Prob. Estimada", f"{comb_prob*100:.1f}%")
        k3.metric("Stake Sugerida", f"{stake_eur:.2f} € ({stake_pct:.2f}%)")
        k4.metric("Lucro Potencial", f"+{potential_profit:.2f} €")

        summary_list = []
        for _, t in ticket.iterrows():
            line = f"{t['Jogo']} ({t['Mercado']} @ {t['Odd']})"
            summary_list.append(line)
            st.write(f"✅ **{line}** — Prob: {t['Prob (%)']}%")

        if stake_eur > 0:
            if st.button("💾 Registar Este Bilhete no Diário da Banca"):
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("INSERT INTO bet_log (date, selections, odd, stake, status, profit) VALUES (?, ?, ?, ?, ?, ?)",
                             (datetime.now().strftime("%Y-%m-%d %H:%M"), " + ".join(summary_list), total_odd, stake_eur, "Pendente", 0.0))
                conn.commit()
                conn.close()
                st.success("✅ Bilhete registado no Diário! Vai ao separador 'Diário & Evolução da Banca' para gerir o resultado.")
                st.rerun()
        else:
            st.error("⚠️ Kelly = 0.00 € (Sem vantagem estatística suficiente para esta odd combinada).")

with tab2:
    st.subheader("📒 Gestão de Apostas Registadas")
    if df_bets.empty:
        st.info("Ainda não registaste nenhum bilhete. Usa o botão no separador 'Montador de Bilhetes' para guardar a tua primeira entrada.")
    else:
        settled = df_bets[df_bets["status"] != "Pendente"]
        won_count = len(settled[settled["status"] == "Ganha"])
        win_rate_real = (won_count / len(settled) * 100) if len(settled) > 0 else 0
        total_staked = settled["stake"].sum()
        roi_real = (realized_profit / total_staked * 100) if total_staked > 0 else 0

        m1, m2, m3 = st.columns(3)
        m1.metric("Apostas Resolvidas", len(settled))
        m2.metric("Taxa de Acerto Real", f"{win_rate_real:.1f}%")
        m3.metric("ROI Real da Banca", f"{roi_real:.1f}%")

        # Atualizar estado de bilhetes pendentes
        pending = df_bets[df_bets["status"] == "Pendente"]
        if not pending.empty:
            st.markdown("#### ⏳ Atualizar Bilhetes Pendentes")
            bet_id = st.selectbox("Selecionar ID do Bilhete:", pending["id"].tolist())
            col_b1, col_b2, col_b3 = st.columns(3)
            row_b = pending[pending["id"] == bet_id].iloc[0]
            if col_b1.button("✅ Marcar como GANHA"):
                prof = round(row_b["stake"] * (row_b["odd"] - 1), 2)
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("UPDATE bet_log SET status='Ganha', profit=? WHERE id=?", (prof, bet_id))
                conn.commit(); conn.close(); st.rerun()
            if col_b2.button("❌ Marcar como PERDIDA"):
                prof = round(-row_b["stake"], 2)
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("UPDATE bet_log SET status='Perdida', profit=? WHERE id=?", (prof, bet_id))
                conn.commit(); conn.close(); st.rerun()
            if col_b3.button("🗑️ Apagar Registo"):
                conn = sqlite3.connect('tennis_data.db')
                conn.execute("DELETE FROM bet_log WHERE id=?", (bet_id,))
                conn.commit(); conn.close(); st.rerun()

        # Gráfico da evolução da banca
        df_bets["banca_acumulada"] = initial_bankroll + df_bets["profit"].cumsum()
        st.plotly_chart(px.line(df_bets, x="id", y="banca_acumulada", markers=True, title="Evolução Real da Banca (€)"), use_container_width=True)
        st.dataframe(df_bets.sort_values(by="id", ascending=False), use_container_width=True)

with tab3:
    c1, c2, c3 = st.columns(3)
    c1.metric("Jogos Reais na Base de Dados", len(df))
    c2.metric("Vitória Favorito", f"{(df['fav_won'].mean()*100 if len(df) else 0):.1f}%")
    c3.metric("Over 21.5 Games", f"{(df['over_21'].mean()*100 if len(df) else 0):.1f}%")
    st.dataframe(df.sort_values(by="date", ascending=False), use_container_width=True)
