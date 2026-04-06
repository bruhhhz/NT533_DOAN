#!/bin/bash
# ═══════════════════════════════════════════════════════
#  NT533 — Full Benchmark Suite
#  Chạy wrk cho tất cả 3 môi trường, lưu kết quả vào results/
# ═══════════════════════════════════════════════════════
set -e

RESULTS_DIR="../results/raw"
mkdir -p "$RESULTS_DIR"

# ── Endpoints ─────────────────────────────────────────
VM_URL="http://localhost:5000"
DOCKER_URL="http://localhost:9000"
SERVERLESS_URL="http://127.0.0.1:31112/function/benchmark"

# ── Test configs ──────────────────────────────────────
DURATION="30s"
THREADS=4
CONNECTIONS=(10 50 100 200)
ENDPOINTS=("cpu" "io" "tasks")

# ── Colors ────────────────────────────────────────────
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

run_wrk() {
    local env_name=$1
    local base_url=$2
    local endpoint=$3
    local conns=$4

    local url="${base_url}/benchmark/${endpoint}"
    if [ "$endpoint" = "tasks" ]; then
        url="${base_url}/api/tasks"
    fi

    local out_file="${RESULTS_DIR}/${env_name}_${endpoint}_c${conns}.txt"
    echo -e "${CYAN}  wrk -t${THREADS} -c${conns} -d${DURATION} ${url}${NC}"

    wrk -t$THREADS -c$conns -d$DURATION \
        --latency \
        "$url" \
        2>&1 | tee "$out_file"

    echo "---ENV:${env_name} ENDPOINT:${endpoint} CONNS:${conns}---" >> "$out_file"
    echo ""
}

# Check wrk installed
if ! command -v wrk &>/dev/null; then
    echo "wrk not found. Install with:"
    echo "  Ubuntu: sudo apt install wrk"
    echo "  macOS:  brew install wrk"
    echo "  Windows: Use WSL2 or Docker"
    exit 1
fi

echo "=========================================="
echo "  NT533 Benchmark Suite"
echo "  Duration per test: $DURATION"
echo "  Concurrency levels: ${CONNECTIONS[*]}"
echo "  Start: $(date)"
echo "=========================================="

# ──────────────────────────────────────────────────────
#  ENVIRONMENT SELECTION
# ──────────────────────────────────────────────────────
if [ "$1" = "all" ] || [ -z "$1" ]; then
    ENVS=("vm:$VM_URL" "docker:$DOCKER_URL" "serverless:$SERVERLESS_URL")
elif [ "$1" = "vm" ]; then
    ENVS=("vm:$VM_URL")
elif [ "$1" = "docker" ]; then
    ENVS=("docker:$DOCKER_URL")
elif [ "$1" = "serverless" ]; then
    ENVS=("serverless:$SERVERLESS_URL")
else
    echo "Usage: $0 [vm|docker|serverless|all]"
    exit 1
fi

# ──────────────────────────────────────────────────────
#  RUN BENCHMARKS
# ──────────────────────────────────────────────────────
for env_entry in "${ENVS[@]}"; do
    IFS=':' read -r env_name base_url <<< "$env_entry"
    echo ""
    echo -e "${GREEN}██ Testing: ${env_name^^} (${base_url})${NC}"
    echo "────────────────────────────────────────────"

    # Health check
    if ! curl -sf "${base_url}/health" > /dev/null 2>&1; then
        echo -e "${YELLOW}  ⚠ ${env_name} not reachable at ${base_url}/health — SKIPPING${NC}"
        continue
    fi
    echo -e "  Health check OK"

    # Collect startup info
    curl -s "${base_url}/info" | python3 -m json.tool 2>/dev/null || true

    for endpoint in "${ENDPOINTS[@]}"; do
        echo ""
        echo -e "  ${YELLOW}[${endpoint^^}]${NC}"
        for conns in "${CONNECTIONS[@]}"; do
            echo -e "  Concurrency: ${conns} users"
            run_wrk "$env_name" "$base_url" "$endpoint" "$conns"
            sleep 2  # Rest between tests
        done
    done

    echo ""
    echo -e "${GREEN}   ${env_name^^} benchmark complete!${NC}"
done

echo ""
echo "=========================================="
echo "  All benchmarks complete!"
echo "  Results: $RESULTS_DIR"
echo "  Parse results: python3 parse_results.py"
echo "  End: $(date)"
echo "=========================================="
