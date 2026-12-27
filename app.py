import streamlit as st
import sqlite3, pandas as pd, numpy as np, plotly.express as px

st.set_page_config(page_title="Tennis Strategy Builder", layout="wide")
st.title("🎾 Tennis Analytics & Strategy Builder")

conn = sqlite3.connect('tennis_data.db')
df = pd.read_sql_query("SELECT * FROM matches", conn)
try:
    df_upcoming = pd.read_sql_query("SELECT * FROM upcoming_odds", conn)
except:
    df_upcoming = pd.DataFrame()
conn.close()

st.sidebar.header("⚙️ Parâmetros do Sistema")
min_prob = st.sidebar.slider("Probabilidade Mínima do Padrão (%):", 55, 90, 68, 1)
max_legs = st.sidebar.selectbox("Máximo de Jogos por Bilhete:", [1, 2, 3, 4], index=1)
surface_filter = st.sidebar.multiselect("Superfícies Ativas:", options=df["surface"].unique(), default=df["surface"].unique())

tab1, tab2 = st.tabs(["🤖 Montador de Estratégias (Bilhetes)", "📊 Backtesting Histórico"])

# Calcular probabilidades históricas por Piso e Faixa de Odd
df["fav_player"] = df.apply(lambda r: r["player_1"] if r["odd_p1"] < r["odd_p2"] else r["player_2"], axis=1)
df["fav_odd"] = df[["odd_p1", "odd_p2"]].min(axis=1)
df["fav_won"] = df["winner"] == df["fav_player"]
df["over_21"] = df["total_games"] > 21.5
df["three_sets"] = df["sets_score"].isin(["2-1", "1-2"])

with tab1:
    st.subheader("🎯 Sugestões Automáticas Baseadas nos Padrões Mais Prováveis")
    
    # Se não houver jogos futuros hoje, cria simulação de demonstração com jogos reais da BD para testares o montador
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
        
        # Filtrar histórico semelhante (mesmo piso e faixa de odd +- 0.25)
        hist_sim = df[(df["surface"] == row["surface"]) & (df["fav_odd"].between(f_odd - 0.25, f_odd + 0.25))]
        if len(hist_sim) < 3:
            hist_sim = df  # fallback para amostra global se poucos jogos no piso

        prob_fav = (hist_sim["fav_won"].mean() * 100) if len(hist_sim) > 0 else (1 / f_odd * 100)
        prob_over = (hist_sim["over_21"].mean() * 100) if len(hist_sim) > 0 else 50.0
        
        # Regra 1: Favorito Sólido
        if f_odd <= 1.50 and prob_fav >= min_prob:
            ev = (prob_fav / 100 * f_odd) - 1
            picks.append({
                "Jogo": f"{row['player_1']} vs {row['player_2']}",
                "Torneio": row["tournament"],
                "Mercado Sugerido": f"Vencedor: {fav}",
                "Odd": f_odd,
                "Prob. Padrão (%)": round(prob_fav, 1),
                "Valor (+EV)": f"{ev*100:+.1f}%"
            })
        # Regra 2: Jogo Equilibrado -> Over 21.5 Games
        elif f_odd > 1.55 and prob_over >= min_prob:
            picks.append({
                "Jogo": f"{row['player_1']} vs {row['player_2']}",
                "Torneio": row["tournament"],
                "Mercado Sugerido": "Over 21.5 Games",
                "Odd": 1.85,
                "Prob. Padrão (%)": round(prob_over, 1),
                "Valor (+EV)": f"{((prob_over/100*1.85)-1)*100:+.1f}%"
            })

    if picks:
        picks_df = pd.DataFrame(picks).sort_values(by="Prob. Padrão (%)", ascending=False)
        st.markdown("### 📋 Seleções Individuais Qualificadas")
        st.dataframe(picks_df, use_container_width=True)

        # Montar o Bilhete Combinado com os melhores N jogos
        ticket = picks_df.head(max_legs)
        total_odd = np.prod(ticket["Odd"])
        comb_prob = np.prod(ticket["Prob. Padrão (%)"] / 100) * 100

        st.success(f"🎫 **Bilhete Sugerido ({len(ticket)} Jogo(s)) — Odd Combinada: {total_odd:.2f} | Probabilidade Estimada: {comb_prob:.1f}%**")
        for _, t in ticket.iterrows():
            st.write(f"✅ **{t['Jogo']}** ➔ {t['Mercado Sugerido']} (@ **{t['Odd']}** | Padrão: {t['Prob. Padrão (%)']}%)")
    else:
        st.warning("Nenhum jogo atingiu a probabilidade mínima definida. Experimenta baixar ligeiramente a barra 'Probabilidade Mínima' à esquerda.")

with tab2:
    f = df[df["surface"].isin(surface_filter)].copy()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total de Jogos Reais na BD", len(f))
    c2.metric("Taxa Vitória Favorito", f"{(f['fav_won'].mean()*100 if len(f) else 0):.1f}%")
    c3.metric("Taxa Over 21.5 Games", f"{(f['over_21'].mean()*100 if len(f) else 0):.1f}%")
    st.dataframe(f.sort_values(by="date", ascending=False), use_container_width=True)
