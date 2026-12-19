import os
import time
from contextlib import contextmanager

import psycopg2
from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "tododb"),
    "user": os.getenv("DB_USER", "todouser"),
    "password": os.getenv("DB_PASSWORD", "todopass"),
}

REQUEST_COUNT = Counter(
    "todo_http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "todo_http_request_duration_seconds", "HTTP request latency", ["endpoint"]
)


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


@contextmanager
def db():
    """Open a connection, give a cursor, commit and always close."""
    conn = get_conn()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur
    finally:
        conn.close()


def init_db(retries=30, delay=2):
    """Create the table. Retries because the database may still be starting."""
    for _ in range(retries):
        try:
            with db() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS todos ("
                    "id SERIAL PRIMARY KEY, "
                    "title TEXT NOT NULL, "
                    "created_at TIMESTAMP DEFAULT NOW())"
                )
            return
        except psycopg2.OperationalError:
            time.sleep(delay)
    raise RuntimeError("Database is not reachable")


@app.before_request
def start_timer():
    request.start_time = time.time()


@app.after_request
def record_metrics(response):
    endpoint = request.path
    if endpoint != "/metrics":
        REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
        REQUEST_LATENCY.labels(endpoint).observe(time.time() - request.start_time)
    return response


@app.route("/api/health")
def health():
    try:
        with db() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="ok"), 200
    except Exception:
        return jsonify(status="db unavailable"), 503


@app.route("/api/todos", methods=["GET"])
def list_todos():
    with db() as cur:
        cur.execute("SELECT id, title FROM todos ORDER BY id")
        return jsonify(cur.fetchall())


@app.route("/api/todos", methods=["POST"])
def add_todo():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    with db() as cur:
        cur.execute("INSERT INTO todos (title) VALUES (%s) RETURNING id, title", (title,))
        return jsonify(cur.fetchone()), 201


@app.route("/api/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    with db() as cur:
        cur.execute("DELETE FROM todos WHERE id = %s", (todo_id,))
    return "", 204


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
