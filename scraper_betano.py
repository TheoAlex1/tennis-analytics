import asyncio
import sqlite3
from datetime import datetime
from playwright.async_api import async_playwright
from rapidfuzz import fuzz

async def scrape_betano_tennis():
    print("🟠 A tentar aceder à Betano Portugal (Ténis)...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            locale="pt-PT",
            timezone_id="Europe/Lisbon",
            viewport={"width": 1366, "height": 900}
        )
        page = await context.new_page()

        url_betano = "https://betano.pt" + "/sport/tenis/"
        
        try:
            response = await page.goto(url_betano, wait_until="domcontentloaded", timeout=45000)
            status = response.status if response else 0
            print(f"📡 Estado HTTP recebido da Betano: {status}")

            await asyncio.sleep(4)
            title = await page.title()
            print(f"📄 Título da página: {title}")

            if status == 403 or "cloudflare" in title.lower() or "attention required" in title.lower() or "access denied" in title.lower():
                print("🛡️ A Betano bloqueou o IP do servidor na nuvem (Cloudflare/Geo-bloqueio).")
                await browser.close()
                return []

            odds_data = await page.evaluate('''() => {
                const items = [];
                const eventBlocks = document.querySelectorAll('[data-qa="event-card"], .events-list__grid__event, [class*="event-row"]');
                
                eventBlocks.forEach(block => {
                    const textLines = block.innerText.split('\\n').map(t => t.trim()).filter(t => t.length > 0);
                    const odds = textLines.filter(t => /^[1-9]\\d*\\.\\d{2}$/.test(t)).map(Number);
                    const names = textLines.filter(t => /[a-zA-Z]{3,}/.test(t) && !/\\d/.test(t) && t.length > 3 && !t.includes('Set') && !t.includes('Ao Vivo'));

                    if (names.length >= 2 && odds.length >= 2) {
                        items.push({
                            player_1: names[0],
                            player_2: names[1],
                            odd_p1: odds[0],
                            odd_p2: odds[1]
                        });
                    }
                });
                return items;
            }''')

            await browser.close()
            return odds_data

        except Exception as e:
            print(f"⚠️ Erro ao aceder à Betano: {e}")
            await browser.close()
            return []

def match_and_update_db(betano_matches):
    if not betano_matches:
        print("ℹ️ Nenhuma odd extraída diretamente neste teste.")
        return

    conn = sqlite3.connect('tennis_data.db')
    c = conn.cursor()
    
    c.execute('''
    CREATE TABLE IF NOT EXISTS upcoming_odds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        captured_at TEXT,
        player_1 TEXT,
        player_2 TEXT,
        odd_p1 REAL,
        odd_p2 REAL
    )
    ''')

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("SELECT match_id, player_1, player_2 FROM matches")
    db_matches = c.fetchall()

    matched_count = 0
    for bm in betano_matches:
        print(f"   🟠 Betano: {bm['player_1']} ({bm['odd_p1']}) vs {bm['player_2']} ({bm['odd_p2']})")
        c.execute("INSERT INTO upcoming_odds (captured_at, player_1, player_2, odd_p1, odd_p2) VALUES (?, ?, ?, ?, ?)",
                  (now_str, bm['player_1'], bm['player_2'], bm['odd_p1'], bm['odd_p2']))

        for m_id, fs_p1, fs_p2 in db_matches:
            score1 = fuzz.token_set_ratio(bm['player_1'].lower(), fs_p1.lower())
            score2 = fuzz.token_set_ratio(bm['player_2'].lower(), fs_p2.lower())
            if score1 >= 75 and score2 >= 75:
                c.execute("UPDATE matches SET odd_p1 = ?, odd_p2 = ? WHERE match_id = ?", (bm['odd_p1'], bm['odd_p2'], m_id))
                matched_count += 1

    conn.commit()
    conn.close()
    print(f"✅ {len(betano_matches)} jogos com odds guardados! ({matched_count} cruzados diretamente com o Flashscore).")

if __name__ == "__main__":
    odds = asyncio.run(scrape_betano_tennis())
    match_and_update_db(odds)
