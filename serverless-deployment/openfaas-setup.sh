#!/bin/bash
# ═══════════════════════════════════════════════════════
#  NT533 — OpenFaaS Setup Script
#  Yêu cầu: Docker Desktop đang chạy
#  Cài: k3d, kubectl, arkade, faas-cli
# ═══════════════════════════════════════════════════════
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
log()  { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[✗]${NC} $1"; exit 1; }

echo "=================================================="
echo "  NT533 — OpenFaaS Serverless Setup"
echo "=================================================="

# ── 1. Check dependencies ──────────────────────────────
log "Checking dependencies..."
command -v docker   &>/dev/null || err "Docker not found. Install Docker Desktop first."
command -v kubectl  &>/dev/null || warn "kubectl not found — will install via arkade"
command -v k3d      &>/dev/null || warn "k3d not found — will install"
command -v faas-cli &>/dev/null || warn "faas-cli not found — will install"

# ── 2. Install tools (Linux/macOS) ────────────────────
if ! command -v arkade &>/dev/null; then
  log "Installing arkade..."
  curl -sLS https://get.arkade.dev | sh
  export PATH=$PATH:$HOME/.arkade/bin
fi

if ! command -v k3d &>/dev/null; then
  log "Installing k3d..."
  arkade get k3d
  export PATH=$PATH:$HOME/.arkade/bin
fi

if ! command -v kubectl &>/dev/null; then
  log "Installing kubectl..."
  arkade get kubectl
  export PATH=$PATH:$HOME/.arkade/bin
fi

if ! command -v faas-cli &>/dev/null; then
  log "Installing faas-cli..."
  arkade get faas-cli
  export PATH=$PATH:$HOME/.arkade/bin
fi

if ! command -v helm &>/dev/null; then
  log "Installing helm..."
  arkade get helm
  export PATH=$PATH:$HOME/.arkade/bin
fi

echo ""
log "All tools ready!"

# ── 3. Create k3d Cluster ─────────────────────────────
CLUSTER_NAME="nt533-openfaas"

if k3d cluster list | grep -q "$CLUSTER_NAME"; then
  warn "Cluster '$CLUSTER_NAME' already exists, using existing."
else
  log "Creating k3d cluster '$CLUSTER_NAME'..."
  k3d cluster create $CLUSTER_NAME \
    --port "8081:80@loadbalancer" \
    --port "31112:31112@loadbalancer" \
    --agents 1 \
    --wait
fi

log "Setting kubectl context..."
k3d kubeconfig merge $CLUSTER_NAME --kubeconfig-merge-default
kubectl config use-context k3d-$CLUSTER_NAME

# ── 4. Install OpenFaaS via Helm ──────────────────────
log "Adding OpenFaaS Helm repo..."
helm repo add openfaas https://openfaas.github.io/faas-netes/ 2>/dev/null || true
helm repo update

log "Creating namespaces..."
kubectl apply -f https://raw.githubusercontent.com/openfaas/faas-netes/master/namespaces.yml

OPENFAAS_PASSWORD="admin123"
log "Creating basic-auth secret..."
kubectl -n openfaas create secret generic basic-auth \
  --from-literal=basic-auth-user=admin \
  --from-literal=basic-auth-password=$OPENFAAS_PASSWORD \
  2>/dev/null || warn "Secret already exists"

log "Installing OpenFaaS..."
helm upgrade --install openfaas openfaas/openfaas \
  --namespace openfaas \
  --set functionNamespace=openfaas-fn \
  --set generateBasicAuth=false \
  --set basic_auth=true \
  --set serviceType=NodePort \
  --set gateway.nodePort=31112 \
  --wait --timeout 15m

log "Waiting for OpenFaaS gateway..."
kubectl rollout status deploy/gateway -n openfaas --timeout=15m

# ── 5. Deploy PostgreSQL in cluster ───────────────────
log "Deploying PostgreSQL in cluster..."
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: openfaas-fn
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        env:
        - name: POSTGRES_PASSWORD
          value: "postgres123"
        - name: POSTGRES_DB
          value: "benchmark_db"
        ports:
        - containerPort: 5432
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: openfaas-fn
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
EOF

log "Waiting for PostgreSQL..."
kubectl rollout status deploy/postgres -n openfaas-fn --timeout=3m

# ── 6. Login faas-cli & Deploy function ───────────────
GATEWAY="http://127.0.0.1:31112"
log "Logging into faas-cli..."
echo $OPENFAAS_PASSWORD | faas-cli login --gateway $GATEWAY --username admin --password-stdin

log "Building & deploying benchmark function..."
cd "$(dirname "$0")"
export PATH=$PATH:$HOME/.arkade/bin
faas-cli build -f stack.yml
k3d image import benchmark-fn:latest -c nt533-openfaas
kubectl apply -f manual-deploy.yaml

# ── Done ──────────────────────────────────────────────
echo ""
echo "=================================================="
log "OpenFaaS setup COMPLETE!"
echo ""
echo "  Gateway UI:      http://127.0.0.1:31112/ui/"
echo "  Function URL:    http://127.0.0.1:31112/function/benchmark"
echo "  Admin password:  $OPENFAAS_PASSWORD"
echo ""
echo "  Test: curl http://127.0.0.1:31112/function/benchmark/health"
echo "=================================================="
