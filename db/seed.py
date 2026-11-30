"""Seed la base SQLite data.db avec une table ventes et des données de démo."""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

# La DB vit à côté de ce script, quel que soit le répertoire courant
DB_PATH = Path(__file__).resolve().parent / "data.db"


def main() -> None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ventes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            montant REAL NOT NULL
        )
        """)

    # Données de démo : ~6 mois de ventes
    today = date.today()
    rows = []
    for back in range(180, -1, -1):
        d = today - timedelta(days=back)
        # variation simple : plus de ventes le week-end
        base = 100 + (d.day % 10) * 12
        if d.weekday() >= 5:
            base += 60
        rows.append((d.isoformat(), base))

    cur.execute("DELETE FROM ventes")
    cur.executemany("INSERT INTO ventes (date, montant) VALUES (?, ?)", rows)
    con.commit()

    n = cur.execute("SELECT COUNT(*) FROM ventes").fetchone()[0]
    total = cur.execute("SELECT SUM(montant) FROM ventes").fetchone()[0]
    print(f"data.db initialisée : {n} ventes, total {total:.2f}")
    con.close()


if __name__ == "__main__":
    main()
