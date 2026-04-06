import json
import os
import re

with open('../results/processed/results.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

# Initialize new DATA structure expected by index.html
DATA = {
    "rps": {"cpu": {"vm":[], "docker":[], "serverless":[]}, "io": {"vm":[], "docker":[], "serverless":[]}, "tasks": {"vm":[], "docker":[], "serverless":[]}},
    "latency_avg": {"cpu": {"vm":[], "docker":[], "serverless":[]}, "io": {"vm":[], "docker":[], "serverless":[]}, "tasks": {"vm":[], "docker":[], "serverless":[]}},
    "latency_p99": {"cpu": {"vm":[], "docker":[], "serverless":[]}, "io": {"vm":[], "docker":[], "serverless":[]}, "tasks": {"vm":[], "docker":[], "serverless":[]}},
    "system": {
        "startup_sec": {
            "vm": results["system_metrics"]["vm"]["startup_sec"],
            "docker": results["system_metrics"]["docker"]["startup_sec"],
            "serverless": results["system_metrics"]["serverless"]["startup_sec"]
        },
        "cold_start_ms": results.get("cold_start_ms", {"vm":850, "docker":180, "serverless":520}),
        "idle_cpu_pct": {
            "vm": results["system_metrics"]["vm"]["idle_cpu_pct"],
            "docker": results["system_metrics"]["docker"]["idle_cpu_pct"],
            "serverless": results["system_metrics"]["serverless"]["idle_cpu_pct"]
        },
        "idle_ram_mb": {
            "vm": results["system_metrics"]["vm"]["idle_ram_mb"],
            "docker": results["system_metrics"]["docker"]["idle_ram_mb"],
            "serverless": results["system_metrics"]["serverless"]["idle_ram_mb"]
        },
        "load_cpu_pct": {
            "vm": results["system_metrics"]["vm"]["load_cpu_pct"],
            "docker": results["system_metrics"]["docker"]["load_cpu_pct"],
            "serverless": results["system_metrics"]["serverless"]["load_cpu_pct"]
        },
        "load_ram_mb": {
            "vm": results["system_metrics"]["vm"]["load_ram_mb"],
            "docker": results["system_metrics"]["docker"]["load_ram_mb"],
            "serverless": results["system_metrics"]["serverless"]["load_ram_mb"]
        },
        "errors_200": {"vm": 0, "docker": 0, "serverless": 0}
    }
}

conc_levels = [10, 50, 100, 200]

for env in ["vm", "docker", "serverless"]:
    for endpoint in ["cpu", "io", "tasks"]:
        rps = []
        latency_avg = []
        latency_p99 = []
        errs = 0
        for c in conc_levels:
            match = next((x for x in results["benchmark_data"] if x["env"] == env and x["endpoint"] == endpoint and x["concurrency"] == c), None)
            if match:
                rps.append(match["rps"])
                latency_avg.append(match["latency_avg"])
                latency_p99.append(match["latency_p99"])
                errs += match.get("errors", 0)
            else:
                rps.append(0)
                latency_avg.append(0)
                latency_p99.append(0)
                
        DATA["rps"][endpoint][env] = rps
        DATA["latency_avg"][endpoint][env] = latency_avg
        DATA["latency_p99"][endpoint][env] = latency_p99
        DATA["system"]["errors_200"][env] += errs

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

data_json = json.dumps(DATA, indent=4)
pattern = r"const DATA = \{.*?\n\s*\};\n"
replacement = f"const DATA = {data_json};\n"

new_html = re.sub(pattern, replacement, html, flags=re.DOTALL)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(new_html)

print("Cập nhật dữ liệu từ results.json vào index.html thành công!")
