# Twitter Clone
[![CI](https://github.com/seansu24/final-project/actions/workflows/ci.yml/badge.svg)](https://github.com/seansu24/final-project/actions/workflows/ci.yml)

A database-backed Twitter-clone web application built on the flask-on-docker
(Instagram tech stack) architecture: **Flask + PostgreSQL + Docker**, with a
development stack and a production stack built from the same application code.
It runs against a normalized PostgreSQL database of ~31 million tweets, with
full-text search ranked by relevance (RUM index) and spelling suggestions
(`pg_trgm`).

## Features

| Route | Description |
| --- | --- |
| `/` | Home feed: the 20 most recent messages, newest first, each with its author and timestamp; paginated (previous/next). |
| `/login` / `/logout` | Session-based login and logout. Passwords are hashed (werkzeug), never stored in plaintext. |
| `/create_account` | Register a new account; enforces a unique username and matching password confirmation. |
| `/create_message` | Post a message (login required); it appears at the top of the home feed. |
| `/search` | Full-text search over messages using a **RUM** index, ranked by relevance with matched terms highlighted, and paginated. Misspellings get a "did you mean…?" suggestion via `pg_trgm` trigram similarity. |

All database access uses parameterized queries (no string interpolation), so
the routes are not vulnerable to SQL injection.

## Architecture

```
browser → nginx (prod only) → gunicorn / Flask → PostgreSQL
```

- `services/web` — the Flask application.
- `services/pg_normalized_batch` — PostgreSQL (PostGIS base) with the schema in `schema.sql`, loaded automatically on first initialization.
- `services/nginx` — reverse proxy, used in the production stack.
- **Development** (`docker-compose.yaml`): Flask's dev server with the source bind-mounted for live reload, on port `1146`.
- **Production** (`docker-compose.prod.yaml`): Gunicorn behind an Nginx reverse proxy, on port `1146`.

## Database

The app reuses a normalized Twitter dataset (~31M tweets) stored on disk and
bind-mounted into the `db` container, so bringing the containers down never
deletes the data. Key tables:

- `users`, `tweets` — the bulk dataset (both well over 1M rows).
- `credentials` — application logins (`id_users`, unique `username`, `password_hash`).

Indexes (all defined in `services/pg_normalized_batch/schema.sql`):

- btree on `tweets(created_at)` — fast home feed.
- btree on `tweets(id_users)` — fast author joins.
- RUM index on `to_tsvector('english', text)` — relevance-ranked full-text search.
- GIN trigram index on the `search_words` materialized view — spelling suggestions.

## Prerequisites

- Docker with Compose v2
- A free port `1146`
- For the full dataset: the bind-mounted data directory at `~/bigdata/pg_normalized_batch`. (On a machine without it, the database initializes empty from `schema.sql` and the app still runs — just with no tweets.)

## Environment files

These hold configuration and are not committed. Create `.env.dev` (and
`.env.prod` for the production stack):

```bash
cat > .env.dev <<'EOF'
FLASK_APP=project/__init__.py
FLASK_DEBUG=1
DATABASE_URL=postgresql://postgres:pass@db:5432/postgres
SQL_HOST=db
SQL_PORT=5432
DATABASE=postgres
APP_FOLDER=/usr/src/app
EOF

cat > .env.prod <<'EOF'
FLASK_APP=project/__init__.py
FLASK_DEBUG=0
DATABASE_URL=postgresql://postgres:pass@db:5432/postgres
SQL_HOST=db
SQL_PORT=5432
DATABASE=postgres
APP_FOLDER=/home/app/web
EOF
```

## Run (development)

```bash
docker compose up -d --build
```

Then open <http://localhost:1146>.

## Run (production)

Stop the dev stack first (both use port `1146`):

```bash
docker compose down
docker compose -f docker-compose.prod.yaml up -d --build
```

The site is again at <http://localhost:1146>, served through Nginx and Gunicorn.

## Tests and CI

`tests.sh` lints the app with `flake8` and curls every route, failing on any
HTTP error:

```bash
./tests.sh
```

`.github/workflows/ci.yml` runs on every push: it builds the containers, brings
the stack up, waits for the site to respond, and runs `tests.sh`.
