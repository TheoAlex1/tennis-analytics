import requests, sqlite3
from rapidfuzz import fuzz

API_KEY = "eb2c6b0ac6677b71baa4d44892a378b8"

def fetch_and_match_odds():
    base_url = "https://api.the-odds-api.com" + "/v4/sports/tennis/odds/"
    url = f"{base_url}?apiKey={API_KEY}&regions=eu&markets=h2h"
    res = requests.get(url)
    if res.status_code != 200:
        print(f"Erro {res.status_code}: {res.text}")
        return
    events = res.json()
    print(f"Encontrados {len(events)} jogos com odds.")
    conn = sqlite3.connect('tennis_data.db')
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS upcoming_odds (event_id TEXT PRIMARY KEY, commence_time TEXT, tournament TEXT, player_1 TEXT, player_2 TEXT, odd_p1 REAL, odd_p2 REAL)")
    c.execute("SELECT match_id, player_1, player_2 FROM matches")
    db_matches = c.fetchall()
    matched = 0
    for ev in events:
        p1, p2 = ev.get("home_team", ""), ev.get("away_team", "")
        o1, o2 = [], []
        for b in ev.get("bookmakers", []):
            for m in b.get("markets", []):
                if m.get("key") == "h2h":
                    out = {o["name"]: o["price"] for o in m.get("outcomes", [])}
                    if p1 in out and p2 in out:
                        o1.append(out[p1]); o2.append(out[p2])
        if o1 and o2:
            avg1, avg2 = round(sum(o1)/len(o1), 2), round(sum(o2)/len(o2), 2)
            c.execute("INSERT OR REPLACE INTO upcoming_odds VALUES (?,?,?,?,?,?,?)", (ev["id"], ev.get("commence_time",""), ev.get("sport_title","Tenis"), p1, p2, avg1, avg2))
            for mid, fp1, fp2 in db_matches:
                if fuzz.token_set_ratio(p1.lower(), fp1.lower()) >= 75 and fuzz.token_set_ratio(p2.lower(), fp2.lower()) >= 75:
                    c.execute("UPDATE matches SET odd_p1=?, odd_p2=? WHERE match_id=?", (avg1, avg2, mid))
                    matched += 1
    conn.commit(); conn.close()
    print(f"Guardado! {matched} jogos cruzados. Restantes: {res.headers.get('x-requests-remaining')}")

fetch_and_match_odds()
