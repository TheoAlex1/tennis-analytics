import asyncio
import sqlite3
from datetime import datetime
from playwright.async_api import async_playwright

async def scrape_flashscore_tennis():
    print("🎾 A abrir o Flashscore e a navegar para Ténis...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 1000}
        )
        page = await context.new_page()

        # 1. Abrir a página principal (que já provou carregar rápido)
        await page.goto("https://flashscore.pt", wait_until="domcontentloaded", timeout=60000)
        
        try:
            await page.click("#onetrust-accept-btn-handler", timeout=4000)
        except:
            pass

        # 2. Clicar no menu "Ténis"
        try:
            await page.locator("a[href*='tenis']").first.click(timeout=5000)
            await asyncio.sleep(3)
            print("📂 Secção de Ténis aberta.")
        except Exception as e:
            print("⚠️ Erro ao clicar em Ténis:", e)

        # 3. Se não houver jogos hoje (pausa de fim de ano), recuar dias até encontrar jogos
        for tentativa in range(5):
            count = await page.locator(".event__match").count()
            if count > 0:
                print(f"🔎 Encontrados {count} jogos na página!")
                break
            print("📅 Sem jogos nesta data (pausa de Natal), a recuar 1 dia...")
            try:
                await page.locator("button[aria-label*='anterior'], button[class*='yesterday']").first.click(timeout=4000)
                await asyncio.sleep(2)
            except:
                break

        # 4. Extrair resultados
        result_pkg = await page.evaluate('''() => {
            const results = [];
            let currentTournament = "Torneio Ténis";
            let currentSurface = "Hard";

            const elements = document.querySelectorAll('.event__header, .event__match');
            
            elements.forEach(el => {
                if (el.classList.contains('event__header')) {
                    currentTournament = el.innerText.replace(/\\n/g, ' - ').trim();
                    const lower = currentTournament.toLowerCase();
                    if (lower.includes('terra') || lower.includes('clay')) currentSurface = 'Clay';
                    else if (lower.includes('relva') || lower.includes('grass')) currentSurface = 'Grass';
                    else currentSurface = 'Hard';
                } 
                else if (el.classList.contains('event__match')) {
                    const p1El = el.querySelector('[class*="homeParticipant"], [class*="participant--home"]');
                    const p2El = el.querySelector('[class*="awayParticipant"], [class*="participant--away"]');
                    const s1El = el.querySelector('[class*="score--home"]');
                    const s2El = el.querySelector('[class*="score--away"]');

                    if (p1El && p2El && s1El && s2El) {
                        const s1Text = s1El.innerText.trim();
                        const s2Text = s2El.innerText.trim();

                        if (s1Text !== "-" && s2Text !== "" && !isNaN(parseInt(s1Text))) {
                            const matchId = el.id ? el.id.replace('g_2_', 'FS_') : 'FS_' + Math.random().toString(36).substr(2, 9);
                            const p1 = p1El.innerText.split('\\n')[0].trim();
                            const p2 = p2El.innerText.split('\\n')[0].trim();
                            const s1 = parseInt(s1Text);
                            const s2 = parseInt(s2Text);

                            let totalGames = 0;
                            const partScores = el.querySelectorAll('[class*="event__part"]');
                            partScores.forEach(part => {
                                const clone = part.cloneNode(true);
                                const sup = clone.querySelector('sup');
                                if (sup) sup.remove();
                                const g = parseInt(clone.innerText.trim());
                                if (!isNaN(g)) totalGames += g;
                            });

                            results.push({
                                match_id: matchId,
                                tournament: currentTournament,
                                surface: currentSurface,
                                player_1: p1,
                                player_2: p2,
                                sets_score: `${s1}-${s2}`,
                                winner: s1 > s2 ? p1 : p2,
                                total_games: totalGames > 0 ? totalGames : (s1 + s2) * 9
                            });
                        }
                    }
                }
            });
            return results;
        }''')

        await browser.close()
        return result_pkg

def save_to_db(matches):
    if not matches:
        print("⚠️ Nenhum resultado de ténis encontrado nos últimos dias.")
        return

    conn = sqlite3.connect('tennis_data.db')
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    inserted = 0

    for m in matches:
        c.execute('''
        INSERT OR IGNORE INTO matches 
        (match_id, date, tournament, surface, player_1, player_2, odd_p1, odd_p2, winner, sets_score, total_games)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            m['match_id'], now_str, m['tournament'], m['surface'],
            m['player_1'], m['player_2'], 1.85, 1.85,
            m['winner'], m['sets_score'], m['total_games']
        ))
        if c.rowcount > 0:
            inserted += 1
        print(f"   • [{m['surface']}] {m['player_1']} vs {m['player_2']} -> {m['sets_score']} ({m['total_games']} games)")

    conn.commit()
    conn.close()
    print(f"✅ Sucesso! {len(matches)} jogos reais de ténis extraídos ({inserted} novos guardados na BD).")

if __name__ == "__main__":
    data = asyncio.run(scrape_flashscore_tennis())
    save_to_db(data)
