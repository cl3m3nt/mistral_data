# server.py
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("mistral-data")
import sqlite3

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


@mcp.tool()
def run_certified_query(name: str) -> list[dict]:
    """Exécute une requête certifiée par son nom."""
    if name not in QUERIES:
        raise ValueError(f"Requête inconnue : {name}")
    con = sqlite3.connect("file:data.db?mode=ro", uri=True)  # lecture seule
    con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(QUERIES[name]["sql"])]


if __name__ == "__main__":
    mcp.run()  # stdio par défaut ; plus tard : mcp.run(transport="streamable-http")
