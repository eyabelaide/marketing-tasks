import os
import psycopg2 # type: ignore
from flask import Flask, render_template, request, redirect, url_for # type: ignore

app = Flask(__name__)
_db_ready = False


def run(sql, params=(), fetch=False):
    """Open a DB connection, run one SQL statement, commit, close."""
    conn = psycopg2.connect(os.environ["DATABASE_URL"])  # secret comes from environment
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)  # %s placeholders prevent SQL injection
            return cur.fetchall() if fetch else None
    finally:
        conn.close()


def init_db():
    run("""CREATE TABLE IF NOT EXISTS campaigns (
             id SERIAL PRIMARY KEY,
             name TEXT NOT NULL)""")
    run("""CREATE TABLE IF NOT EXISTS tasks (
             id SERIAL PRIMARY KEY,
             campaign_id INTEGER NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
             title TEXT NOT NULL,
             done BOOLEAN NOT NULL DEFAULT FALSE)""")


@app.before_request
def ensure_db():
    global _db_ready
    if not _db_ready:
        init_db()
        _db_ready = True


@app.get("/")
def index():
    campaigns = run("SELECT id, name FROM campaigns ORDER BY id", fetch=True)
    tasks = run("SELECT id, campaign_id, title, done FROM tasks ORDER BY id", fetch=True)
    data = [
        {"id": c[0], "name": c[1],
         "tasks": [{"id": t[0], "title": t[2], "done": t[3]} for t in tasks if t[1] == c[0]]}
        for c in campaigns
    ]
    return render_template("index.html", campaigns=data)


@app.post("/campaigns")
def add_campaign():
    name = request.form["name"].strip()
    if name:
        run("INSERT INTO campaigns (name) VALUES (%s)", (name,))
    return redirect(url_for("index"))


@app.post("/campaigns/<int:cid>/delete")
def delete_campaign(cid):
    run("DELETE FROM campaigns WHERE id = %s", (cid,))
    return redirect(url_for("index"))


@app.post("/campaigns/<int:cid>/tasks")
def add_task(cid):
    title = request.form["title"].strip()
    if title:
        run("INSERT INTO tasks (campaign_id, title) VALUES (%s, %s)", (cid, title))
    return redirect(url_for("index"))


@app.post("/tasks/<int:tid>/toggle")
def toggle_task(tid):
    run("UPDATE tasks SET done = NOT done WHERE id = %s", (tid,))
    return redirect(url_for("index"))


@app.post("/tasks/<int:tid>/delete")
def delete_task(tid):
    run("DELETE FROM tasks WHERE id = %s", (tid,))
    return redirect(url_for("index"))


@app.get("/health")
def health():
    run("SELECT 1", fetch=True)  # fails (HTTP 500) if the database is unreachable
    return {"status": "ok", "version": os.environ.get("GIT_SHA", "dev")}