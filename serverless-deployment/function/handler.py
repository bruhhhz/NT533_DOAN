import os
import time
import math
import hashlib
import random
import string
import psycopg2
import json
from datetime import datetime

# ─── DB Connection ──────────────────────────────────────
def get_db():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASS", "postgres"),
        database=os.getenv("DB_NAME", "benchmark_db"),
        connect_timeout=5,
    )

ENV_NAME = os.getenv("ENV_NAME", "serverless")

def init_db(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT DEFAULT '',
            priority VARCHAR(20) DEFAULT 'medium',
            status VARCHAR(20) DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS benchmark_logs (
            id SERIAL PRIMARY KEY,
            endpoint VARCHAR(100),
            duration_ms FLOAT,
            environment VARCHAR(50),
            timestamp TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    cur.close()

def log_bm(conn, endpoint, duration_ms):
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO benchmark_logs (endpoint, duration_ms, environment) VALUES (%s, %s, %s)",
            (endpoint, duration_ms, ENV_NAME)
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()

# ─── Router ─────────────────────────────────────────────
def handle(event, context):
    path   = event.path.rstrip("/") or "/"
    method = event.method.upper()
    qs     = event.query or {}

    try:
        conn = get_db()
        init_db(conn)
    except Exception as e:
        return {"statusCode": 503, "body": json.dumps({"error": f"DB connection failed: {str(e)}"})}

    try:
        # ── Health ──────────────────────────────────────
        if path == "/health" or path == "":
            return ok({"status": "ok", "environment": ENV_NAME, "timestamp": now()})

        # ── Info ────────────────────────────────────────
        if path == "/info":
            return ok({"app": "NT533 Benchmark", "version": "1.0.0", "environment": ENV_NAME})

        # ── Tasks List ──────────────────────────────────
        if path == "/api/tasks" and method == "GET":
            t0 = time.perf_counter()
            cur = conn.cursor()
            cur.execute("SELECT id,title,description,priority,status,created_at FROM tasks ORDER BY created_at DESC")
            rows = cur.fetchall()
            cur.close()
            duration = (time.perf_counter() - t0) * 1000
            log_bm(conn, "/api/tasks GET", duration)
            tasks = [{"id": r[0], "title": r[1], "description": r[2], "priority": r[3], "status": r[4], "created_at": str(r[5])} for r in rows]
            return ok({"tasks": tasks, "total": len(tasks), "duration_ms": round(duration, 3), "environment": ENV_NAME})

        # ── Create Task ─────────────────────────────────
        if path == "/api/tasks" and method == "POST":
            t0 = time.perf_counter()
            data = json.loads(event.body or "{}")
            if not data.get("title"):
                return err(400, "Title required")
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO tasks (title, description, priority, status) VALUES (%s,%s,%s,%s) RETURNING id",
                (data["title"], data.get("description",""), data.get("priority","medium"), data.get("status","pending"))
            )
            task_id = cur.fetchone()[0]
            conn.commit(); cur.close()
            duration = (time.perf_counter() - t0) * 1000
            log_bm(conn, "/api/tasks POST", duration)
            return ok({"id": task_id, "environment": ENV_NAME, "duration_ms": round(duration, 3)}, 201)

        # ── CPU Benchmark ───────────────────────────────
        if "/benchmark/cpu" in path:
            t0 = time.perf_counter()
            n = int(qs.get("n", [10000])[0] if isinstance(qs.get("n"), list) else qs.get("n", 10000))
            n = min(n, 50000)
            count = sum(1 for num in range(2, n+1)
                        if all(num % i != 0 for i in range(2, int(math.sqrt(num)) + 1)))
            duration = (time.perf_counter() - t0) * 1000
            log_bm(conn, "/benchmark/cpu", duration)
            return ok({"workload":"cpu","n":n,"prime_count":count,"duration_ms":round(duration,3),"environment":ENV_NAME})

        # ── I/O Benchmark ───────────────────────────────
        if "/benchmark/io" in path:
            t0 = time.perf_counter()
            iters = int(qs.get("iter", [20])[0] if isinstance(qs.get("iter"), list) else qs.get("iter", 20))
            iters = min(iters, 100)
            cur = conn.cursor()
            for i in range(iters):
                title = f"io-test-{i}-{''.join(random.choices(string.ascii_lowercase, k=6))}"
                cur.execute("INSERT INTO tasks (title,description,priority) VALUES (%s,'IO benchmark','low') RETURNING id", (title,))
                tid = cur.fetchone()[0]
                cur.execute("DELETE FROM tasks WHERE id=%s", (tid,))
            conn.commit(); cur.close()
            duration = (time.perf_counter() - t0) * 1000
            log_bm(conn, "/benchmark/io", duration)
            return ok({"workload":"io","iterations":iters,"duration_ms":round(duration,3),"environment":ENV_NAME})

        # ── Mixed Benchmark ─────────────────────────────
        if "/benchmark/mixed" in path:
            t0 = time.perf_counter()
            cpu_r = sum(1 for n in range(2,5000) if all(n%i!=0 for i in range(2,int(math.sqrt(n))+1)))
            cur = conn.cursor()
            cur.execute("INSERT INTO tasks (title,description) VALUES ('mixed-bench','mixed') RETURNING id")
            tid = cur.fetchone()[0]
            cur.execute("DELETE FROM tasks WHERE id=%s", (tid,))
            conn.commit(); cur.close()
            h = hashlib.sha256(''.join(random.choices(string.ascii_letters, k=500)).encode()).hexdigest()
            duration = (time.perf_counter() - t0) * 1000
            log_bm(conn, "/benchmark/mixed", duration)
            return ok({"workload":"mixed","cpu_primes":cpu_r,"hash":h[:16]+"...","duration_ms":round(duration,3),"environment":ENV_NAME})

        # ── Stats ───────────────────────────────────────
        if "/api/stats" in path:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM tasks")
            total = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM tasks WHERE status='done'")
            done = cur.fetchone()[0]
            cur.close()
            return ok({"tasks":{"total":total,"done":done,"pending":total-done},"environment":ENV_NAME,"timestamp":now()})

        return err(404, f"Route not found: {path}")

    except Exception as e:
        return err(500, str(e))
    finally:
        conn.close()

# ─── Helpers ────────────────────────────────────────────
def ok(data, status=200):
    return {"statusCode": status, "body": json.dumps(data), "headers": {"Content-Type": "application/json"}}

def err(status, msg):
    return {"statusCode": status, "body": json.dumps({"error": msg})}

def now():
    return datetime.utcnow().isoformat()
