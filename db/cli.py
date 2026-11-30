"""CLI pour interagir directement avec la base SQLite db/data.db.

Exemples :
    python db/cli.py tables
    python db/cli.py schema ventes
    python db/cli.py sql "SELECT date, montant FROM ventes ORDER BY montant DESC LIMIT 5"
    python db/cli.py exec "UPDATE ventes SET montant = montant * 1.1 WHERE date LIKE '2026-06%'"
    python db/cli.py shell
"""

import argparse
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data.db"

MAX_ROWS = 200
WIDTH = 12  # largeur max d'une cellule affichée


def connect(readonly: bool = True) -> sqlite3.Connection:
    """Ouvre la DB. En lecture seule si readonly, sinon en écriture."""
    if readonly:
        uri = f"file:{DB_PATH}?mode=ro"
    else:
        uri = f"file:{DB_PATH}"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def render(rows: list[sqlite3.Row]) -> str:
    """Affiche les lignes sous forme de tableau texte simple."""
    if not rows:
        return "(aucune ligne)"
    cols = list(rows[0].keys())

    def cell(v) -> str:
        s = "" if v is None else str(v)
        return s if len(s) <= WIDTH else s[: WIDTH - 1] + "…"

    widths = [
        max(len(c), max((len(cell(r[c])) for r in rows), default=0)) for c in cols
    ]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    head = "|" + "|".join(f" {c:<{w}} " for c, w in zip(cols, widths)) + "|"
    lines = [sep, head, sep]
    for r in rows:
        lines.append(
            "|" + "|".join(f" {cell(r[c]):<{w}} " for c, w in zip(cols, widths)) + "|"
        )
    lines.append(sep)
    return "\n".join(lines)


def cmd_tables(_args) -> None:
    con = connect()
    rows = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    for r in rows:
        n = con.execute(f"SELECT COUNT(*) FROM {r['name']}").fetchone()[0]
        print(f"{r['name']} ({n} lignes)")


def cmd_schema(args) -> None:
    con = connect()
    tables = (
        [args.table]
        if args.table
        else [
            r["name"]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
    )
    for t in tables:
        ddl = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name = ?", (t,)
        ).fetchone()
        print(f"-- {t}" + (f"\n{ddl['sql']};" if ddl else " (introuvable)"))


def cmd_sql(args) -> None:
    """Exécute du SQL en lecture seule : SELECT / WITH / PRAGMA / EXPLAIN."""
    stripped = args.query.strip().rstrip(";")
    first = stripped.split(None, 1)[0].upper() if stripped else ""
    if first not in ("SELECT", "WITH", "PRAGMA", "EXPLAIN"):
        print(
            f"Refusé : '{first or '(vide)'}' n'est pas en lecture seule. "
            "Utilise 'exec' pour écrire.",
            file=sys.stderr,
        )
        sys.exit(1)
    con = connect(readonly=True)
    rows = con.execute(stripped).fetchmany(MAX_ROWS)
    print(render(rows))
    if len(rows) == MAX_ROWS:
        print(f"... limité à {MAX_ROWS} lignes")


def cmd_exec(args) -> None:
    """Exécute du SQL en écriture (INSERT / UPDATE / DELETE / DDL) et commit."""
    con = connect(readonly=False)
    try:
        cur = con.execute(args.statement.strip().rstrip(";"))
        con.commit()
        print(f"OK — {cur.rowcount} ligne(s) affectée(s)")
    except sqlite3.Error as e:
        con.rollback()
        print(f"Erreur SQL : {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        con.close()


def cmd_shell(_args) -> None:
    """REPL interactif : lecture seule par défaut, '!' en préfixe pour écrire."""
    print(f"SQLite shell — {DB_PATH}")
    print("  SELECT/WITH/PRAGMA/EXPLAIN : lecture seule")
    print("  !<sql> : exécution en écriture (commit automatique)")
    print("  .tables / .schema <t> / .quit")
    con_ro = connect(readonly=True)
    while True:
        try:
            line = input("sql> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in (".quit", ".exit"):
            break
        if line == ".tables":
            cmd_tables(type("A", (), {})())
            continue
        if line.startswith(".schema"):
            t = line.split()[1] if len(line.split()) > 1 else ""
            cmd_schema(type("A", (), {"table": t})())
            continue
        try:
            if line.startswith("!"):
                con_wr = connect(readonly=False)
                cur = con_wr.execute(line[1:].strip().rstrip(";"))
                con_wr.commit()
                con_wr.close()
                print(f"OK — {cur.rowcount} ligne(s) affectée(s)")
            else:
                rows = con_ro.execute(line.rstrip(";")).fetchmany(MAX_ROWS)
                print(render(rows))
        except sqlite3.Error as e:
            print(f"Erreur SQL : {e}")


def main() -> None:
    p = argparse.ArgumentParser(description="CLI SQL pour db/data.db")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("tables", help="liste les tables et leur nombre de lignes")
    s = sub.add_parser("schema", help="affiche le DDL d'une table (ou de toutes)")
    s.add_argument("table", nargs="?", default=None)
    s = sub.add_parser("sql", help="exécute une requête en lecture seule")
    s.add_argument("query")
    s = sub.add_parser("exec", help="exécute une écriture (INSERT/UPDATE/DELETE/DDL)")
    s.add_argument("statement")
    sub.add_parser("shell", help="REPL interactif")

    args = p.parse_args()
    {
        "tables": cmd_tables,
        "schema": cmd_schema,
        "sql": cmd_sql,
        "exec": cmd_exec,
        "shell": cmd_shell,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
