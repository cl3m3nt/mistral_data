# server.py
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("mistral-data")
import sqlite3
from pathlib import Path

# Racine du projet : src/mcp/server.py -> 2 niveaux au-dessus
ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT / "db" / "data.db"

# Catalogue de requêtes certifiées (plus tard dans une table ou des fichiers)
QUERIES = {
    "ventes_par_mois": {
        "description": "Total des ventes par mois",
        "sql": "SELECT strftime('%Y-%m', date) AS mois, SUM(montant) FROM ventes GROUP BY mois",
    },
}


@mcp.tool()
def list_certified_queries() -> list[dict]:
    """Liste les requêtes certifiées disponibles."""
    return [{"name": k, "description": v["description"]} for k, v in QUERIES.items()]


# Nombre max de lignes renvoyées par run_sql (protection mémoire)
MAX_ROWS = 500


def _connect_ro() -> sqlite3.Connection:
    """Ouvre la DB en lecture seule, avec des lignes sous forme de dict."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)  # lecture seule
    con.row_factory = sqlite3.Row
    return con


@mcp.tool()
def list_tables() -> list[dict]:
    """Liste les tables de la base de données."""
    con = _connect_ro()
    rows = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [dict(r) for r in rows]


@mcp.tool()
def describe_table(table: str) -> list[dict]:
    """Renvoie le schéma d'une table (colonnes, types, contraintes)."""
    if not table.replace("_", "").isalnum():
        raise ValueError(f"Nom de table invalide : {table}")
    con = _connect_ro()
    return [dict(r) for r in con.execute(f"PRAGMA table_info({table})")]


@mcp.tool()
def run_sql(sql: str) -> list[dict]:
    """Exécute une requête SQL en lecture seule (SELECT uniquement)."""
    # Garde-fou : on n'autorise que les SELECT (et les WITH, qui finissent en SELECT)
    stripped = sql.strip().rstrip(";").lstrip("(")
    if not (
        stripped.upper().startswith("SELECT") or stripped.upper().startswith("WITH")
    ):
        raise ValueError("Seules les requêtes SELECT sont autorisées (lecture seule).")
    if ";" in stripped:
        raise ValueError("Une seule requête à la fois.")
    con = _connect_ro()
    cur = con.execute(stripped)
    return [dict(r) for r in cur.fetchmany(MAX_ROWS)]


@mcp.tool()
def run_certified_query(name: str) -> list[dict]:
    """Exécute une requête certifiée par son nom."""
    if name not in QUERIES:
        raise ValueError(f"Requête inconnue : {name}")
    con = _connect_ro()
    return [dict(r) for r in con.execute(QUERIES[name]["sql"])]


if __name__ == "__main__":
    mcp.run()  # stdio par défaut ; plus tard : mcp.run(transport="streamable-http")
