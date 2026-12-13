# Twitter Clone
[![CI](https://github.com/seansu24/final-project/actions/workflows/ci.yml/badge.svg)](https://github.com/seansu24/final-project/actions/workflows/ci.yml)

A small social-media website, like a stripped-down Twitter. You can make an
account, log in, post short messages, read everyone's messages newest-first,
and search through them. It's built with Python (Flask) and a PostgreSQL
database, and the whole thing runs in Docker, so you can start it with a single
command.

Under the hood it runs against a real dataset of about **31 million tweets**,
which is what makes the search and speed interesting to work with.

## Pages

| Page | What it does |
| --- | --- |
| `/` | Home feed: the most recent messages, newest first, each showing who posted, when, and the text. |
| `/login` | Log in with your username and password (the password box is hidden as you type). |
| `/logout` | Log out and clear your session. |
| `/create_account` | Make a new account (unique username, and you confirm the password twice). |
| `/create_message` | Post a message (you must be logged in); it appears at the top of the feed. |
| `/search` | Search messages, ranked by relevance with your terms highlighted, and get a "did you mean…?" suggestion if you misspell something. |

Menu links change based on whether you're logged in — e.g. "Log in" and "Create
account" show only when logged out, "Post" and "Log out" only when logged in.

## How it's built

- **Flask** (Python) handles the web pages and talks to the database.
- **PostgreSQL** stores the users and messages. Fast search and sorting come from
  database indexes (including a full-text search index).
- **Docker** packages everything — the web app, the database, and (in production)
  an Nginx web server — so it all starts together.

There are two ways to run it: a **development** setup for working on the code,
and a **production** setup that serves the site through Nginx the way a real
deployment would. Both run on port `1146`.

## Running it

You need Docker (with Compose) and a free port `1146`.

**1. Create the settings file** (it's not included in the repo):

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
```

**2. Start everything:**

```bash
docker compose up -d --build
```

**3. Open the site:** <http://localhost:1146>

To stop it:

```bash
docker compose down
```

## Project layout

- `services/web` — the Flask application (pages and logic).
- `services/pg_normalized_batch` — the PostgreSQL database and its schema.
- `services/nginx` — the web server used in the production setup.
- `tests.sh` — a quick script that checks every page loads without errors.
- `.github/workflows/ci.yml` — automatically builds and tests the project on
  every push (that's the green badge at the top).
