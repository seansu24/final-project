import os

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.from_object("project.config.Config")
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
db = SQLAlchemy(app)


PAGE_SIZE = 20


def _page():
    page = request.args.get("page", 1, type=int)
    return page if page and page > 0 else 1


@app.route("/")
def index():
    page = _page()
    tweets = db.session.execute(
        text(
            """
            SELECT t.id_tweets, t.created_at, t.text, u.screen_name
            FROM tweets t
            JOIN users u ON u.id_users = t.id_users
            ORDER BY t.created_at DESC
            LIMIT 20 OFFSET :offset
            """
        ),
        {"offset": (page - 1) * PAGE_SIZE},
    ).fetchall()
    return render_template("index.html", tweets=tweets, page=page, session=session)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        row = db.session.execute(
            text(
                """
                SELECT id_users, password_hash
                FROM credentials
                WHERE username = :username
                """
            ),
            {"username": username},
        ).fetchone()
        if row is not None and check_password_hash(row.password_hash, password):
            session["id_users"] = row.id_users
            session["username"] = username
            return redirect(url_for("index"))
        error = "Invalid username or password."
    return render_template("login.html", error=error, session=session)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/create_account", methods=["GET", "POST"])
def create_account():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password2 = request.form.get("password2", "")
        if not username or not password:
            error = "Username and password are required."
        elif password != password2:
            error = "Passwords do not match."
        else:
            existing = db.session.execute(
                text("SELECT 1 FROM credentials WHERE username = :username"),
                {"username": username},
            ).fetchone()
            if existing is not None:
                error = "Username already exists."
            else:
                new_id = db.session.execute(
                    text("SELECT COALESCE(MAX(id_users), 0) + 1 FROM users")
                ).scalar()
                db.session.execute(
                    text(
                        """
                        INSERT INTO users (id_users, screen_name)
                        VALUES (:id_users, :screen_name)
                        """
                    ),
                    {"id_users": new_id, "screen_name": username},
                )
                db.session.execute(
                    text(
                        """
                        INSERT INTO credentials (id_users, username, password_hash)
                        VALUES (:id_users, :username, :password_hash)
                        """
                    ),
                    {
                        "id_users": new_id,
                        "username": username,
                        "password_hash": generate_password_hash(password),
                    },
                )
                db.session.commit()
                session["id_users"] = new_id
                session["username"] = username
                return redirect(url_for("index"))
    return render_template("create_account.html", error=error, session=session)


@app.route("/create_message", methods=["GET", "POST"])
def create_message():
    if "id_users" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        body = request.form.get("text", "")
        new_id = db.session.execute(
            text("SELECT COALESCE(MAX(id_tweets), 0) + 1 FROM tweets")
        ).scalar()
        db.session.execute(
            text(
                """
                INSERT INTO tweets (id_tweets, id_users, created_at, text)
                VALUES (:id_tweets, :id_users, now(), :text)
                """
            ),
            {
                "id_tweets": new_id,
                "id_users": session["id_users"],
                "text": body,
            },
        )
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("create_message.html", session=session)


@app.route("/search")
def search():
    q = request.args.get("q", "")
    page = _page()
    tweets = []
    if q:
        tweets = db.session.execute(
            text(
                """
                SELECT t.id_tweets,
                       t.created_at,
                       t.text,
                       u.screen_name,
                       ts_headline('english', t.text,
                                   plainto_tsquery('english', :q)) AS headline
                FROM tweets t
                JOIN users u ON u.id_users = t.id_users
                WHERE to_tsvector('english', t.text)
                      @@ plainto_tsquery('english', :q)
                ORDER BY to_tsvector('english', t.text) <=> plainto_tsquery('english', :q)
                LIMIT 20 OFFSET :offset
                """
            ),
            {"q": q, "offset": (page - 1) * PAGE_SIZE},
        ).fetchall()
    suggestion = None
    if q and not tweets:
        row = db.session.execute(
            text("SELECT word FROM search_words WHERE word % :q "
                 "ORDER BY similarity(word, :q) DESC LIMIT 1"),
            {"q": q},
        ).fetchone()
        if row:
            suggestion = row[0]
    return render_template(
        "search.html", tweets=tweets, q=q, page=page,
        suggestion=suggestion, session=session
    )
