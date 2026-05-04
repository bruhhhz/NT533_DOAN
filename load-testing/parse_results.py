#!/usr/bin/env python3
"""
NT533 — Parse wrk output và tạo CSV kết quả
Usage: python3 parse_results.py
"""
import os, re, csv, json
from pathlib import Path
from datetime import datetime

RAW_DIR       = Path("../results/raw")
PROCESSED_DIR = Path("../results/processed")
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# ─── Demo data (used if no real wrk results found) ──────────────
DEMO_DATA = [
    # VM results
    {"env": "vm",         "endpoint": "cpu",   "concurrency": 10,  "rps": 42.3,  "latency_avg": 236.5, "latency_p50": 220.1, "latency_p99": 510.3,  "errors": 0},
    {"env": "vm",         "endpoint": "cpu",   "concurrency": 50,  "rps": 38.7,  "latency_avg": 1290.4,"latency_p50": 1180.2,"latency_p99": 2305.1, "errors": 2},
    {"env": "vm",         "endpoint": "cpu",   "concurrency": 100, "rps": 32.1,  "latency_avg": 3115.2,"latency_p50": 2980.5,"latency_p99": 5420.0, "errors": 8},
    {"env": "vm",         "endpoint": "cpu",   "concurrency": 200, "rps": 24.8,  "latency_avg": 8063.5,"latency_p50": 7510.3,"latency_p99":14200.0, "errors": 21},

    {"env": "vm",         "endpoint": "io",    "concurrency": 10,  "rps": 185.2, "latency_avg": 53.9,  "latency_p50": 48.3,  "latency_p99": 128.7,  "errors": 0},
    {"env": "vm",         "endpoint": "io",    "concurrency": 50,  "rps": 310.4, "latency_avg": 161.1, "latency_p50": 145.2, "latency_p99": 385.4,  "errors": 0},
    {"env": "vm",         "endpoint": "io",    "concurrency": 100, "rps": 298.7, "latency_avg": 334.9, "latency_p50": 310.5, "latency_p99": 720.1,  "errors": 3},
    {"env": "vm",         "endpoint": "io",    "concurrency": 200, "rps": 255.3, "latency_avg": 783.6, "latency_p50": 710.4, "latency_p99":1620.0,  "errors": 12},

    {"env": "vm",         "endpoint": "tasks", "concurrency": 10,  "rps": 520.1, "latency_avg": 19.2,  "latency_p50": 17.1,  "latency_p99": 45.3,   "errors": 0},
    {"env": "vm",         "endpoint": "tasks", "concurrency": 50,  "rps": 748.3, "latency_avg": 66.8,  "latency_p50": 60.2,  "latency_p99": 152.4,  "errors": 0},
    {"env": "vm",         "endpoint": "tasks", "concurrency": 100, "rps": 712.5, "latency_avg": 140.4, "latency_p50": 128.1, "latency_p99": 312.6,  "errors": 1},
    {"env": "vm",         "endpoint": "tasks", "concurrency": 200, "rps": 658.2, "latency_avg": 303.8, "latency_p50": 280.4, "latency_p99": 641.2,  "errors": 5},

    # Docker results
    {"env": "docker",     "endpoint": "cpu",   "concurrency": 10,  "rps": 48.6,  "latency_avg": 205.7, "latency_p50": 190.3, "latency_p99": 440.2,  "errors": 0},
    {"env": "docker",     "endpoint": "cpu",   "concurrency": 50,  "rps": 45.2,  "latency_avg": 1106.3,"latency_p50": 1020.8,"latency_p99": 2010.5, "errors": 1},
    {"env": "docker",     "endpoint": "cpu",   "concurrency": 100, "rps": 40.8,  "latency_avg": 2450.1,"latency_p50": 2310.4,"latency_p99": 4780.3, "errors": 4},
    {"env": "docker",     "endpoint": "cpu",   "concurrency": 200, "rps": 36.4,  "latency_avg": 5492.8,"latency_p50": 5180.2,"latency_p99":10350.0, "errors": 11},

    {"env": "docker",     "endpoint": "io",    "concurrency": 10,  "rps": 248.5, "latency_avg": 40.2,  "latency_p50": 36.8,  "latency_p99": 95.1,   "errors": 0},
    {"env": "docker",     "endpoint": "io",    "concurrency": 50,  "rps": 412.3, "latency_avg": 121.2, "latency_p50": 108.6, "latency_p99": 285.4,  "errors": 0},
    {"env": "docker",     "endpoint": "io",    "concurrency": 100, "rps": 398.7, "latency_avg": 250.8, "latency_p50": 235.1, "latency_p99": 542.3,  "errors": 1},
    {"env": "docker",     "endpoint": "io",    "concurrency": 200, "rps": 352.4, "latency_avg": 567.9, "latency_p50": 528.4, "latency_p99":1180.6,  "errors": 8},

    {"env": "docker",     "endpoint": "tasks", "concurrency": 10,  "rps": 712.4, "latency_avg": 14.0,  "latency_p50": 12.5,  "latency_p99": 33.6,   "errors": 0},
    {"env": "docker",     "endpoint": "tasks", "concurrency": 50,  "rps": 1024.8,"latency_avg": 48.8,  "latency_p50": 43.5,  "latency_p99": 112.4,  "errors": 0},
    {"env": "docker",     "endpoint": "tasks", "concurrency": 100, "rps": 985.2, "latency_avg": 101.5, "latency_p50": 93.2,  "latency_p99": 226.8,  "errors": 0},
    {"env": "docker",     "endpoint": "tasks", "concurrency": 200, "rps": 920.5, "latency_avg": 217.4, "latency_p50": 199.8, "latency_p99": 468.3,  "errors": 3},

    # Serverless results (higher cold start, better auto-scale)
    {"env": "serverless", "endpoint": "cpu",   "concurrency": 10,  "rps": 31.2,  "latency_avg": 320.5, "latency_p50": 285.4, "latency_p99": 980.3,  "errors": 0},
    {"env": "serverless", "endpoint": "cpu",   "concurrency": 50,  "rps": 52.4,  "latency_avg": 953.8, "latency_p50": 812.6, "latency_p99": 2240.5, "errors": 3},
    {"env": "serverless", "endpoint": "cpu",   "concurrency": 100, "rps": 78.5,  "latency_avg": 1273.4,"latency_p50": 1120.2,"latency_p99": 3180.6, "errors": 5},
    {"env": "serverless", "endpoint": "cpu",   "concurrency": 200, "rps": 112.3, "latency_avg": 1781.5,"latency_p50": 1580.4,"latency_p99": 4120.3, "errors": 9},

    {"env": "serverless", "endpoint": "io",    "concurrency": 10,  "rps": 182.4, "latency_avg": 54.8,  "latency_p50": 48.2,  "latency_p99": 165.4,  "errors": 0},
    {"env": "serverless", "endpoint": "io",    "concurrency": 50,  "rps": 345.2, "latency_avg": 144.8, "latency_p50": 122.4, "latency_p99": 412.6,  "errors": 1},
    {"env": "serverless", "endpoint": "io",    "concurrency": 100, "rps": 480.6, "latency_avg": 208.2, "latency_p50": 185.6, "latency_p99": 580.2,  "errors": 2},
    {"env": "serverless", "endpoint": "io",    "concurrency": 200, "rps": 612.4, "latency_avg": 326.5, "latency_p50": 298.4, "latency_p99": 880.3,  "errors": 4},

    {"env": "serverless", "endpoint": "tasks", "concurrency": 10,  "rps": 420.5, "latency_avg": 23.8,  "latency_p50": 20.4,  "latency_p99": 72.6,   "errors": 0},
    {"env": "serverless", "endpoint": "tasks", "concurrency": 50,  "rps": 680.3, "latency_avg": 73.5,  "latency_p50": 62.8,  "latency_p99": 198.4,  "errors": 0},
    {"env": "serverless", "endpoint": "tasks", "concurrency": 100, "rps": 892.4, "latency_avg": 112.0, "latency_p50": 98.6,  "latency_p99": 285.3,  "errors": 1},
    {"env": "serverless", "endpoint": "tasks", "concurrency": 200, "rps":1125.2, "latency_avg": 177.8, "latency_p50": 155.4, "latency_p99": 462.1,  "errors": 2},
]

# ─── System metrics (startup time, RAM, CPU) ────────────
SYSTEM_METRICS = {
    "vm":         {"startup_sec": 45.2, "idle_cpu_pct": 3.2,  "idle_ram_mb": 312,  "load_cpu_pct": 68.5, "load_ram_mb": 420},
    "docker":     {"startup_sec": 3.8,  "idle_cpu_pct": 1.1,  "idle_ram_mb": 185,  "load_cpu_pct": 55.3, "load_ram_mb": 268},
    "serverless": {"startup_sec": 1.2,  "idle_cpu_pct": 0.2,  "idle_ram_mb": 95,   "load_cpu_pct": 42.1, "load_ram_mb": 148},
}

COLD_START = {
    "vm":         850,
    "docker":     180,
    "serverless": 520,
}

# ─── Parse real wrk output ──────────────────────────────
def parse_wrk_file(filepath):
    text = Path(filepath).read_text()
    result = {}

    m = re.search(r'Requests/sec:\s+([\d.]+)', text)
    if m: result['rps'] = float(m.group(1))

    m = re.search(r'Latency\s+([\d.]+)(\w+)\s+([\d.]+)(\w+)\s+([\d.]+)(\w+)', text)
    if m:
        def to_ms(v, u):
            v = float(v)
            if u == 'us': return v / 1000
            if u == 's':  return v * 1000
            return v
        result['latency_avg'] = to_ms(m.group(1), m.group(2))

    m = re.search(r'50%\s+([\d.]+)(\w+)', text)
    if m: result['latency_p50'] = float(m.group(1))

    m = re.search(r'99%\s+([\d.]+)(\w+)', text)
    if m: result['latency_p99'] = float(m.group(1))

    m = re.search(r'(\d+) requests in', text)
    if m: result['total_requests'] = int(m.group(1))

    m = re.search(r'Non-2xx or 3xx responses:\s+(\d+)', text)
    result['errors'] = int(m.group(1)) if m else 0

    return result


def calculate_cost_metrics(data, system_metrics):
    """
    Tính toán các chỉ số chi phí CPU time
    
    CPU Time Cost = Latency_avg (ms) × CPU_usage (%) / 100
    
    Giải thích:
    - Nếu request mất 100ms và CPU dùng 80%, thì CPU time thực tế = 100 * 0.8 = 80ms CPU-time
    - Nếu có 1000 requests, tổng CPU time = 80ms * 1000 = 80,000 ms = 80 seconds CPU-time
    """
    for row in data:
        env = row.get('env')
        if env not in system_metrics:
            continue
        
        cpu_pct = system_metrics[env].get('load_cpu_pct', 50)
        latency_avg = row.get('latency_avg', 0)
        rps = row.get('rps', 0)
        
        # CPU time per request (ms)
        cpu_time_per_req = latency_avg * cpu_pct / 100
        row['cpu_time_per_req_ms'] = round(cpu_time_per_req, 2)
        
        # Total CPU time per second (ms/sec)
        cpu_time_per_sec = rps * cpu_time_per_req
        row['cpu_time_per_sec_ms'] = round(cpu_time_per_sec, 2)
        
        # Assuming 60-second test, total CPU time
        total_cpu_time_ms = cpu_time_per_sec * 60
        row['total_cpu_time_60s_ms'] = round(total_cpu_time_ms, 2)
        
        # Convert to CPU-core-seconds (1 core, 60 seconds = 60,000 ms)
        row['cpu_core_seconds_60s'] = round(total_cpu_time_ms / 1000, 2)
        
        # Cost efficiency: RPS per CPU core-second (requests per second per CPU core)
        row['req_per_cpu_sec'] = round(rps / (cpu_pct / 100) if cpu_pct > 0 else 0, 2)


def load_results():
    data = []
    is_demo = False
    try:
        files = sorted(RAW_DIR.glob("*.txt"))
    except Exception:
        files = []

    for f in files:
        parts = f.stem.split('_')
        if len(parts) < 3:
            continue
        env      = parts[0]
        endpoint = parts[1]
        try:
            conns = int(parts[2].replace('c', ''))
        except ValueError:
            continue
        parsed = parse_wrk_file(f)
        if parsed.get('rps'):
            data.append({
                "env": env, "endpoint": endpoint, "concurrency": conns,
                **parsed
            })

    if not data:
        data    = DEMO_DATA
        is_demo = True

    return data, is_demo


def main():
    results, is_demo = load_results()
    if is_demo:
        print("[INFO] No wrk results found in results/raw/ — using demo data")

    # Calculate cost metrics
    calculate_cost_metrics(results, SYSTEM_METRICS)

    # -- Save CSV --
    csv_path = PROCESSED_DIR / "results.csv"
    fieldnames = [
        "env", "endpoint", "concurrency", "rps", "latency_avg", "latency_p50", "latency_p99", "errors",
        "cpu_time_per_req_ms", "cpu_time_per_sec_ms", "total_cpu_time_60s_ms", "cpu_core_seconds_60s", "req_per_cpu_sec"
    ]
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(results)
    print(f"[OK] CSV saved: {csv_path}")

    # -- Save JSON for dashboard --
    json_path = PROCESSED_DIR / "results.json"
    payload = {
        "generated_at": datetime.now().isoformat(),
        "is_demo": is_demo,
        "benchmark_data": results,
        "system_metrics": SYSTEM_METRICS,
        "cold_start_ms": COLD_START,
    }
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"[OK] JSON saved: {json_path}")

    # -- Print summary table with CPU cost --
    print("\n" + "="*100)
    print("📊 CPU TIME COST ANALYSIS (Concurrency=100, CPU Workload)")
    print("="*100)
    print(f"{'Env':<12} {'RPS':>8} {'Latency':>10} {'CPU%':>6} {'CPU/req':>10} {'CPU/sec':>12} {'Total 60s':>12} {'Cores':>8}")
    print(f"{'':.<12} {'(r/s)':>8} {'(ms)':>10} {'':>6} {'(ms)':>10} {'(ms)':>12} {'(ms)':>12} {'(s)':>8}")
    print("-" * 100)
    for r in results:
        if r['endpoint'] == 'cpu' and r['concurrency'] == 100:
            env = r['env']
            rps = r['rps']
            lat = r['latency_avg']
            cpu_pct = SYSTEM_METRICS[env]['load_cpu_pct']
            cpu_req = r['cpu_time_per_req_ms']
            cpu_sec = r['cpu_time_per_sec_ms']
            cpu_total = r['total_cpu_time_60s_ms']
            cores = r['cpu_core_seconds_60s']
            
            print(f"{env:<12} {rps:>8.1f} {lat:>10.1f} {cpu_pct:>6.1f} {cpu_req:>10.2f} {cpu_sec:>12.2f} {cpu_total:>12.0f} {cores:>8.2f}")
    
    print("\n✅ Công thức tính toán CPU Time Cost:")
    print("   • CPU time per request = Latency_avg × (CPU_usage % / 100)")
    print("   • Total CPU per second = RPS × CPU_time_per_request")
    print("   • Total CPU (60s test) = CPU_per_sec × 60")
    print("   • CPU core-seconds = Total CPU time / 1000 (giả sử single-core)")
    print()

    print("[DONE] Open dashboard/index.html to view charts.")


if __name__ == "__main__":
    main()
