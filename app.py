from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path
from functools import wraps

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "lab.db"

app = Flask(__name__)
app.secret_key = "local-lab-only-change-this"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)
        db.execute("""
            INSERT OR IGNORE INTO users (username, password, display_name, role)
            VALUES ('admin', 'Admin123', 'Administrador do Lab', 'ADMIN')
        """)
        db.execute("""
            INSERT OR IGNORE INTO users (username, password, display_name, role)
            VALUES ('aluno', 'Aluno123', 'Usuário de Demonstração', 'USER')
        """)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    mode = request.form.get("mode", "protected")
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    if request.method == "POST":
        if mode not in ("vulnerable", "protected"):
            mode = "protected"

        try:
            with get_db() as db:
                if mode == "vulnerable":
                    # INTENCIONALMENTE INSEGURO: somente para este laboratório local.
                    sql = (
                        "SELECT id, username, display_name, role FROM users "
                        f"WHERE username = '{username}' AND password = '{password}'"
                    )
                    result = db.execute(sql).fetchone()
                else:
                    # SEGURO: parâmetros separados dos comandos SQL.
                    sql = (
                        "SELECT id, username, display_name, role FROM users "
                        "WHERE username = ? AND password = ?"
                    )
                    result = db.execute(sql, (username, password)).fetchone()

            if result:
                session["user_id"] = result["id"]
                session["username"] = result["username"]
                session["display_name"] = result["display_name"]
                session["role"] = result["role"]
                session["login_mode"] = mode
                return redirect(url_for("dashboard"))
            flash("Login não realizado. Verifique os dados e tente novamente.", "error")
        except sqlite3.Error:
            flash("A consulta SQL apresentou um erro. Isso faz parte da demonstração.", "error")

    return render_template("index.html", mode=mode, username=username)

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        users = db.execute(
            "SELECT id, username, display_name, role FROM users ORDER BY id"
        ).fetchall()
    return render_template("dashboard.html", users=users)

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/reset", methods=["POST"])
def reset():
    session.clear()
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()
    flash("Banco de dados de demonstração recriado.", "success")
    return redirect(url_for("index"))

@app.route("/health")
def health():
    return {"status": "ok", "environment": "local demonstration"}

if __name__ == "__main__":
    init_db()
    print("SQL Injection Lab iniciado em http://127.0.0.1:5000")
    print("Somente para uso local. Não exponha este servidor à internet.")
    app.run(host="127.0.0.1", port=5000, debug=False)
