import streamlit as st
import sqlite3, pandas as pd, plotly.express as px

st.set_page_config(page_title="Tennis Pattern Finder Pro", layout="wide")
st.title("🎾 Tennis Analytics & Pattern Finder Pro")

conn = sqlite3.connect('tennis_data.db')
df = pd.read_sql_query("SELECT * FROM matches", conn)
try:
    df_upcoming = pd.read_sql_query("SELECT * FROM upcoming_odds", conn)
except:
    df_upcoming = pd.DataFrame()
conn.close()

st.sidebar.header("🔍 Configurar Padrão")
player_search = st.sidebar.text_input("Pesquisar Jogador (ex: Sinner):", "")
surface_filter = st.sidebar.multiselect("Superfície (Piso):", options=df["surface"].unique(), default=df["surface"].unique())
odd_range = st.sidebar.slider("Faixa de Odd do Favorito:", 1.05, 2.00, (1.05, 1.95), 0.05)
games_line = st.sidebar.number_input("Linha Over Games:", value=22.5, step=1.0)
strategy = st.sidebar.radio("Simular Estratégia de ROI:", ["Favorito Vence", "Underdog (Zebra) Vence"])

tab1, tab2 = st.tabs(["📊 Análise & Padrões", "🔥 Próximos Jogos (Sinais)"])

with tab1:
    f = df[df["surface"].isin(surface_filter)].copy()
    if player_search:
        f = f[f["player_1"].str.contains(player_search, case=False, na=False) | f["player_2"].str.contains(player_search, case=False, na=False)]
    f["fav_player"] = f.apply(lambda r: r["player_1"] if r["odd_p1"] < r["odd_p2"] else r["player_2"], axis=1)
    f["fav_odd"] = f[["odd_p1", "odd_p2"]].min(axis=1)
    f["dog_odd"] = f[["odd_p1", "odd_p2"]].max(axis=1)
    f["fav_won"] = f["winner"] == f["fav_player"]
    f["three_sets"] = f["sets_score"].isin(["2-1", "1-2"])
    f["over_hit"] = f["total_games"] > games_line

    p = f[(f["fav_odd"] >= odd_range[0]) & (f["fav_odd"] <= odd_range[1])].copy()
    p["profit"] = p.apply(lambda r: (r["fav_odd"] - 1) if r["fav_won"] else -1.0, axis=1) if strategy == "Favorito Vence" else p.apply(lambda r: (r["dog_odd"] - 1) if not r["fav_won"] else -1.0, axis=1)
    p["cum_profit"] = p["profit"].cumsum()

    c1, c2, c3, c4, c5 = st.columns(5)
    tot = len(p)
    c1.metric("Jogos no Padrão", tot)
    c2.metric("Vitória Favorito", f"{(p['fav_won'].mean()*100 if tot else 0):.1f}%")
    c3.metric("Vitória Underdog", f"{((~p['fav_won']).mean()*100 if tot else 0):.1f}%")
    c4.metric("Jogos de 3 Sets", f"{(p['three_sets'].mean()*100 if tot else 0):.1f}%")
    c5.metric(f"ROI ({strategy})", f"{(p['profit'].sum()/tot*100 if tot else 0):.1f}%")

    if tot > 0:
        st.plotly_chart(px.line(p, x=range(1, tot+1), y="cum_profit", title="Curva de Lucro Acumulado (Unidades)"), use_container_width=True)
        st.download_button("📥 Exportar Dados Filtrados (CSV)", p.to_csv(index=False).encode('utf-8'), "padroes_tenis.csv", "text/csv")
    st.dataframe(p[["date", "surface", "tournament", "player_1", "player_2", "odd_p1", "odd_p2", "sets_score", "total_games"]].sort_values(by="date", ascending=False), use_container_width=True)

with tab2:
    if df_upcoming.empty:
        st.info("Sem jogos futuros com odds neste momento. O sistema atualiza automaticamente às 09:00 e 21:00.")
    else:
        df_upcoming["fav_player"] = df_upcoming.apply(lambda r: r["player_1"] if r["odd_p1"] < r["odd_p2"] else r["player_2"], axis=1)
        df_upcoming["fav_odd"] = df_upcoming[["odd_p1", "odd_p2"]].min(axis=1)
        sig = df_upcoming[(df_upcoming["fav_odd"] >= odd_range[0]) & (df_upcoming["fav_odd"] <= odd_range[1])]
        st.metric("Sinais Encontrados", len(sig))
        st.dataframe(sig, use_container_width=True)
