# Mistral Data

This is a simple MCP server that allows you to run certified queries on a SQLite database.

## Installation

The server needs Python 3.10+ and the MCP Python SDK v2 (`mcp[cli]`).

```bash
pip install -r requirements.txt
```

## Create the database

The server reads `db/data.db` (git-ignored). Create it, with a `ventes` table and
about 6 months of demo sales, by running the seed script:

```bash
python db/seed.py
```

The script can be run from any directory: the database is always written next to it,
in `db/data.db`. Running it again empties the `ventes` table and seeds it again.

### Explore the database

`db/cli.py` is a small command-line tool to inspect or edit the database:

```bash
python db/cli.py tables                 # list tables and their row counts
python db/cli.py schema ventes          # show a table's DDL (all tables if omitted)
python db/cli.py sql "SELECT * FROM ventes ORDER BY montant DESC LIMIT 5"   # read-only
python db/cli.py exec "DELETE FROM ventes WHERE montant < 50"               # write
python db/cli.py shell                  # interactive REPL
```

The MCP server itself always opens the database **read-only**.

## Usage

Open the server in the MCP Inspector to call its tools by hand:

```bash
cd ./mistral_data && mcp dev src/mcp/server.py
```

`mcp dev` needs Node.js (it starts the Inspector with `npx`). Without it,
`python src/mcp/server.py` starts the server in stdio mode: it then waits silently
for an MCP client.

## Tools

- `list_certified_queries`: list the certified queries
- `run_certified_query`: run a certified query by its name
- `list_tables`: list the tables of the database
- `describe_table`: show the columns of a table
- `run_sql`: run a single read-only `SELECT` / `WITH` query (max 500 rows)

## Queries

- `ventes_par_mois`: Total des ventes par mois

## Use it in Mistral Vibe

Vibe reads the MCP servers of a project from `.vibe/config.toml`. That file holds
paths specific to your machine, so it is git-ignored; a template is committed as
`.vibe/config.example.toml`.

1. Copy the template:

   ```bash
   cp .vibe/config.example.toml .vibe/config.toml
   ```

2. In `.vibe/config.toml`, replace the `/path/to/...` values with absolute paths:

   ```toml
   [[mcp_servers]]
   name = "mistral_data"
   transport = "stdio"
   command = "/path/to/env/bin/python"                 # Python where `mcp` is installed
   args = ["/path/to/mistral_data/src/mcp/server.py"]
   cwd = "/path/to/mistral_data"
   ```

   - `command` must be the Python of the environment where you installed
     `requirements.txt` (e.g. `/opt/anaconda3/envs/<env>/bin/python`); a bare
     `python` would use whatever environment is active when Vibe starts.
   - Keep `[[mcp_servers]]` (double brackets): Vibe rejects `[mcp_servers.<name>]`.
   - `name` prefixes the server's tool names in Vibe.

3. Start Vibe from the repo root and accept to trust the folder when asked (Vibe only
   loads a project's `.vibe/config.toml` in a trusted folder):

   ```bash
   cd ./mistral_data && vibe
   ```

   Then ask it, for example, to list the certified queries.

To get the server in every Vibe project instead, add the same `[[mcp_servers]]` block
to `~/.vibe/config.toml`.
