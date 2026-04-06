import os
import time
import math
import hashlib
import random
import string
import psutil
import platform
from datetime import datetime
from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__)

# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "postgres")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "benchmark_db")
ENV_NAME = os.getenv("ENV_NAME", "development")  # vm / docker / serverless

app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,
    "pool_recycle": 300,
}

db = SQLAlchemy(app)

# ──────────────────────────────────────────────
# Models
# ──────────────────────────────────────────────
class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    priority = db.Column(db.String(20), default="medium")  # low / medium / high
    status = db.Column(db.String(20), default="pending")   # pending / done
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class BenchmarkLog(db.Model):
    __tablename__ = "benchmark_logs"

    id = db.Column(db.Integer, primary_key=True)
    endpoint = db.Column(db.String(100))
    duration_ms = db.Column(db.Float)
    environment = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "endpoint": self.endpoint,
            "duration_ms": self.duration_ms,
            "environment": self.environment,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


# ──────────────────────────────────────────────
# Init DB
# ──────────────────────────────────────────────
def init_db():
    with app.app_context():
        db.create_all()
        # Seed some demo tasks if empty
        if Task.query.count() == 0:
            seed_tasks = [
                Task(title="Triển khai VM với Vagrant", description="Cài đặt Ubuntu 22.04 trên VirtualBox qua Vagrant", priority="high", status="done"),
                Task(title="Đóng gói ứng dụng bằng Docker", description="Tạo Dockerfile và docker-compose.yml", priority="high", status="done"),
                Task(title="Cài đặt OpenFaaS trên k3d", description="Deploy serverless function bằng faas-cli", priority="high", status="pending"),
                Task(title="Chạy benchmark với wrk", description="Kiểm tra tải với 10/50/100/200 concurrent users", priority="medium", status="pending"),
                Task(title="Phân tích kết quả", description="So sánh throughput, latency, CPU/RAM giữa ba môi trường", priority="medium", status="pending"),
                Task(title="Viết báo cáo", description="Tổng hợp kết quả và viết báo cáo cuối kỳ NT533", priority="low", status="pending"),
            ]
            db.session.add_all(seed_tasks)
            db.session.commit()


# ──────────────────────────────────────────────
# Helper: log benchmark
# ──────────────────────────────────────────────
def log_benchmark(endpoint, duration_ms):
    try:
        log = BenchmarkLog(endpoint=endpoint, duration_ms=duration_ms, environment=ENV_NAME)
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


# ──────────────────────────────────────────────
# Routes – UI
# ──────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html", env_name=ENV_NAME)


# ──────────────────────────────────────────────
# Routes – Health & Info
# ──────────────────────────────────────────────
@app.route("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return jsonify({
        "status": "ok",
        "database": db_status,
        "environment": ENV_NAME,
        "timestamp": datetime.utcnow().isoformat(),
    })


@app.route("/info")
def info():
    return jsonify({
        "app": "NT533 Benchmark App",
        "version": "1.0.0",
        "environment": ENV_NAME,
        "platform": platform.system(),
        "python_version": platform.python_version(),
        "hostname": platform.node(),
    })


# ──────────────────────────────────────────────
# Routes – CRUD Tasks
# ──────────────────────────────────────────────
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    t0 = time.perf_counter()
    status_filter = request.args.get("status")
    priority_filter = request.args.get("priority")

    query = Task.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if priority_filter:
        query = query.filter_by(priority=priority_filter)

    tasks = query.order_by(Task.created_at.desc()).all()
    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/api/tasks GET", duration)

    return jsonify({
        "tasks": [t.to_dict() for t in tasks],
        "total": len(tasks),
        "duration_ms": round(duration, 3),
        "environment": ENV_NAME,
    })


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    t0 = time.perf_counter()
    task = Task.query.get_or_404(task_id)
    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/api/tasks/:id GET", duration)
    return jsonify({"task": task.to_dict(), "duration_ms": round(duration, 3)})


@app.route("/api/tasks", methods=["POST"])
def create_task():
    t0 = time.perf_counter()
    data = request.get_json() or {}

    if not data.get("title"):
        return jsonify({"error": "Title is required"}), 400

    task = Task(
        title=data["title"],
        description=data.get("description", ""),
        priority=data.get("priority", "medium"),
        status=data.get("status", "pending"),
    )
    db.session.add(task)
    db.session.commit()

    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/api/tasks POST", duration)
    return jsonify({"task": task.to_dict(), "duration_ms": round(duration, 3)}), 201


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    t0 = time.perf_counter()
    task = Task.query.get_or_404(task_id)
    data = request.get_json() or {}

    if "title" in data:
        task.title = data["title"]
    if "description" in data:
        task.description = data["description"]
    if "priority" in data:
        task.priority = data["priority"]
    if "status" in data:
        task.status = data["status"]
    task.updated_at = datetime.utcnow()

    db.session.commit()
    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/api/tasks/:id PUT", duration)
    return jsonify({"task": task.to_dict(), "duration_ms": round(duration, 3)})


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    t0 = time.perf_counter()
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/api/tasks/:id DELETE", duration)
    return jsonify({"message": "Task deleted", "duration_ms": round(duration, 3)})


# ──────────────────────────────────────────────
# Routes – Benchmark Endpoints
# ──────────────────────────────────────────────
@app.route("/benchmark/cpu")
def benchmark_cpu():
    """CPU-bound: Tính tổng số nguyên tố đến N"""
    t0 = time.perf_counter()
    n = int(request.args.get("n", 10000))
    n = min(n, 100000)  # cap

    count = 0
    for num in range(2, n + 1):
        is_prime = True
        for i in range(2, int(math.sqrt(num)) + 1):
            if num % i == 0:
                is_prime = False
                break
        if is_prime:
            count += 1

    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/benchmark/cpu", duration)

    return jsonify({
        "workload": "cpu",
        "n": n,
        "prime_count": count,
        "duration_ms": round(duration, 3),
        "environment": ENV_NAME,
    })


@app.route("/benchmark/io")
def benchmark_io():
    """I/O-bound: Đọc/ghi dữ liệu vào PostgreSQL"""
    t0 = time.perf_counter()
    iterations = int(request.args.get("iter", 20))
    iterations = min(iterations, 100)

    results = []
    for i in range(iterations):
        dummy = Task(
            title=f"IO-test-{i}-{''.join(random.choices(string.ascii_lowercase, k=8))}",
            description="Temporary IO benchmark task",
            priority=random.choice(["low", "medium", "high"]),
            status="pending",
        )
        db.session.add(dummy)
        db.session.flush()
        task_id = dummy.id
        db.session.query(Task).filter_by(id=task_id).delete()

    db.session.commit()
    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/benchmark/io", duration)

    return jsonify({
        "workload": "io",
        "iterations": iterations,
        "duration_ms": round(duration, 3),
        "environment": ENV_NAME,
    })


@app.route("/benchmark/mixed")
def benchmark_mixed():
    """Mixed: CPU + DB read/write"""
    t0 = time.perf_counter()

    # CPU part
    cpu_result = sum(1 for n in range(2, 5000)
                     if all(n % i != 0 for i in range(2, int(math.sqrt(n)) + 1)))

    # DB part: insert + query + delete
    dummy = Task(title=f"mixed-{time.time()}", description="mixed benchmark", priority="low")
    db.session.add(dummy)
    db.session.flush()
    fetched = Task.query.filter_by(id=dummy.id).first()
    db.session.delete(fetched)
    db.session.commit()

    # Hash part
    data = "".join(random.choices(string.ascii_letters, k=1000))
    h = hashlib.sha256(data.encode()).hexdigest()

    duration = (time.perf_counter() - t0) * 1000
    log_benchmark("/benchmark/mixed", duration)

    return jsonify({
        "workload": "mixed",
        "cpu_primes": cpu_result,
        "hash": h[:16] + "...",
        "duration_ms": round(duration, 3),
        "environment": ENV_NAME,
    })


# ──────────────────────────────────────────────
# Routes – Stats & Metrics
# ──────────────────────────────────────────────
@app.route("/api/stats")
def stats():
    """System metrics + app stats"""
    cpu_pct = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()

    task_total = Task.query.count()
    task_done = Task.query.filter_by(status="done").count()
    task_pending = Task.query.filter_by(status="pending").count()

    recent_logs = (
        BenchmarkLog.query
        .order_by(BenchmarkLog.timestamp.desc())
        .limit(10)
        .all()
    )

    return jsonify({
        "system": {
            "cpu_percent": cpu_pct,
            "memory_total_mb": round(mem.total / 1024 / 1024, 1),
            "memory_used_mb": round(mem.used / 1024 / 1024, 1),
            "memory_percent": mem.percent,
        },
        "tasks": {
            "total": task_total,
            "done": task_done,
            "pending": task_pending,
        },
        "recent_benchmarks": [l.to_dict() for l in recent_logs],
        "environment": ENV_NAME,
        "timestamp": datetime.utcnow().isoformat(),
    })


@app.route("/api/benchmark-history")
def benchmark_history():
    """Lấy lịch sử benchmark logs"""
    endpoint = request.args.get("endpoint")
    query = BenchmarkLog.query
    if endpoint:
        query = query.filter_by(endpoint=endpoint)
    logs = query.order_by(BenchmarkLog.timestamp.desc()).limit(200).all()
    return jsonify({"logs": [l.to_dict() for l in logs], "count": len(logs)})


# ──────────────────────────────────────────────
# Entry
# ──────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
