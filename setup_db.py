import sqlite3
import random
from datetime import datetime, timedelta

conn = sqlite3.connect('tennis_data.db')
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    date TEXT,
    tournament TEXT,
    surface TEXT,
    player_1 TEXT,
    player_2 TEXT,
    odd_p1 REAL,
    odd_p2 REAL,
    winner TEXT,
    sets_score TEXT,
    total_games INTEGER
)
''')

players = [
    "Sinner J.", "Alcaraz C.", "Djokovic N.", "Medvedev D.",
    "Zverev A.", "Rublev A.", "Ruud C.", "Tsitsipas S.",
    "De Minaur A.", "Fritz T.", "Hurkacz H.", "Dimitrov G."
]
surfaces = ["Hard", "Clay", "Grass"]
tournaments = {
    "Hard": ["ATP Cincinnati", "US Open", "ATP Shanghai", "ATP Paris"],
    "Clay": ["Roland Garros", "ATP Madrid", "ATP Roma", "ATP Monte Carlo"],
    "Grass": ["Wimbledon", "ATP Halle", "ATP Queens"]
}

c.execute("DELETE FROM matches")

base_date = datetime.now() - timedelta(days=30)

for i in range(1, 151):
    p1, p2 = random.sample(players, 2)
    surface = random.choice(surfaces)
    tourney = random.choice(tournaments[surface])
    match_date = (base_date + timedelta(hours=i*4)).strftime("%Y-%m-%d %H:%M")
    
    # Simular odds realistas (margem ~5%)
    prob_p1 = random.uniform(0.25, 0.80)
    odd_p1 = round((1 / prob_p1) * 0.95, 2)
    odd_p2 = round((1 / (1 - prob_p1)) * 0.95, 2)
    
    # Simular resultado com ligeira tendência para o favorito + fator superfície
    p1_wins = random.random() < prob_p1
    winner = p1 if p1_wins else p2
    
    is_three_sets = random.random() < 0.38
    if is_three_sets:
        sets_score = "2-1" if p1_wins else "1-2"
        total_games = random.randint(27, 36)
    else:
        sets_score = "2-0" if p1_wins else "0-2"
        total_games = random.randint(18, 25)
        
    c.execute('''
    INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (f"FS_{1000+i}", match_date, tourney, surface, p1, p2, odd_p1, odd_p2, winner, sets_score, total_games))

conn.commit()
conn.close()
print("✅ Base de dados 'tennis_data.db' criada com 150 jogos!")
