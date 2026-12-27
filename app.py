import streamlit as st
import sqlite3, pandas as pd, numpy as np, plotly.express as px

st.set_page_config(page_title="Tennis Strategy & Bankroll Pro", layout="wide")
st.title("🎾 Tennis Strategy Builder & Gestão de Banca")

conn = sqlite3.connect('tennis_data.db')
df = pd.read_sql_query("SELECT * FROM matches", conn)
try:
    df_upcoming = pd.read_sql_query("SELECT * FROM upcoming_odds", conn)
except:
    df_upcoming = pd.DataFrame()
conn.close()

st.sidebar.header("💰 Gestão de Banca")
bankroll = st.sidebar.number_input("Banca Total (€):", min_value=10.0, value=100.0, step=10.0)
stake_mode = st.sidebar.radio("Método de Stake:", ["Kelly Fracionado (25%)", "Stake Fixa (1.5%)"])
max_stake_pct = st.sidebar.slider("Limite Máximo por Bilhete (%):", 1.0, 5.0, 3.0, 0.5)

st.sidebar.header("⚙️ Parâmetros do Padrão")
min_prob = st.sidebar.slider("Probabilidade Mínima (%):", 55, 90, 68, 1)
max_legs = st.sidebar.selectbox("Máximo de Jogos por Bilhete:", [1, 2, 3, 4], index=1)
surface_filter = st.sidebar.multiselect("Superfícies Ativas:", options=df["surface"].unique(), default=df["surface"].unique())

tab1, tab2 = st.tabs(["🤖 Montador de Bilhetes & Stake", "📊 Backtesting Histórico"])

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
            ev = (prob_fav / 100 * f_odd) - 1
            picks.append({"Jogo": f"{row['player_1']} vs {row['player_2']}", "Torneio": row["tournament"], "Mercado": f"Vencedor: {fav}", "Odd": f_odd, "Prob (%)": round(prob_fav, 1), "EV": f"{ev*100:+.1f}%"})
        elif f_odd > 1.55 and prob_over >= min_prob:
            picks.append({"Jogo": f"{row['player_1']} vs {row['player_2']}", "Torneio": row["tournament"], "Mercado": "Over 21.5 Games", "Odd": 1.85, "Prob (%)": round(prob_over, 1), "EV": f"{((prob_over/100*1.85)-1)*100:+.1f}%"})

    if picks:
        picks_df = pd.DataFrame(picks).sort_values(by="Prob (%)", ascending=False)
        ticket = picks_df.head(max_legs)
        total_odd = float(np.prod(ticket["Odd"]))
        comb_prob = float(np.prod(ticket["Prob (%)"] / 100))

        # Cálculo de Stake (Critério de Kelly Fracionado 25% ou Fixa)
        if stake_mode == "Kelly Fracionado (25%)":
            b = total_odd - 1
            q = 1 - comb_prob
            kelly_full = ((b * comb_prob) - q) / b if b > 0 else 0
            stake_pct = max(0.0, min(kelly_full * 0.25 * 100, max_stake_pct))
        else:
            stake_pct = min(1.5, max_stake_pct)

        stake_eur = round(bankroll * (stake_pct / 100), 2)
        potential_profit = round(stake_eur * (total_odd - 1), 2)

        # Painel Resumo do Bilhete e Gestão de Banca
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Odd Combinada", f"{total_odd:.2f}")
        k2.metric("Prob. Estimada", f"{comb_prob*100:.1f}%")
        k3.metric("Stake Sugerida", f"{stake_eur:.2f} € ({stake_pct:.2f}%)")
        k4.metric("Lucro Potencial", f"+{potential_profit:.2f} €")

        st.markdown("### 🎫 Detalhe do Bilhete Montado")
        for _, t in ticket.iterrows():
            st.write(f"✅ **{t['Jogo']}** ({t['Torneio']}) ➔ {t['Mercado']} @ **{t['Odd']}** *(Prob: {t['Prob (%)']}%)*")

        if stake_eur == 0:
            st.error("⚠️ O Critério de Kelly indica **0.00 €** porque a odd combinada não compensa o risco estatístico deste bilhete. Reduz o nº de jogos ou ajusta a probabilidade mínima.")

        st.divider()
        st.markdown("### 📋 Todas as Seleções Qualificadas Hoje")
        st.dataframe(picks_df, use_container_width=True)
    else:
        st.warning("Nenhum jogo atingiu a probabilidade mínima definida.")

with tab2:
    f = df[df["surface"].isin(surface_filter)].copy()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total de Jogos Reais", len(f))
    c2.metric("Vitória Favorito", f"{(f['fav_won'].mean()*100 if len(f) else 0):.1f}%")
    c3.metric("Over 21.5 Games", f"{(f['over_21'].mean()*100 if len(f) else 0):.1f}%")
    st.dataframe(f.sort_values(by="date", ascending=False), use_container_width=True)
