#!/bin/bash
# Fix common issues with the AI Observability Demo
# This script helps troubleshoot and fix common problems
# I wrote this because things kept breaking and I got tired of fixing them manually
# The pod restart logic took several iterations to get right.

echo " AI Observability Demo - Issue Fixer"
echo "======================================"

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a port is in use
port_in_use() {
    lsof -i :$1 >/dev/null 2>&1
}

# Function to kill processes on a port
kill_port() {
    local port=$1
    echo " Killing processes on port $port..."
    lsof -ti :$port | xargs kill -9 2>/dev/null || true
}

echo ""
echo "Step 1: Checking prerequisites..."

# Check if kubectl is available
if ! command_exists kubectl; then
    echo " kubectl not found. Please install kubectl first."
    exit 1
fi

# Check if minikube is running
if ! minikube status >/dev/null 2>&1; then
    echo " Minikube is not running. Starting minikube..."
    minikube start
fi

echo " Prerequisites check passed"

echo ""
echo "Step 2: Checking Kubernetes cluster status..."

# Check if cluster is accessible
if ! kubectl cluster-info >/dev/null 2>&1; then
    echo " Cannot access Kubernetes cluster"
    echo "   Try: minikube start"
    exit 1
fi

echo " Kubernetes cluster is accessible"

echo ""
echo "Step 3: Checking shop namespace and services..."

# Check if shop namespace exists
if ! kubectl get namespace shop >/dev/null 2>&1; then
    echo " Shop namespace not found"
    echo "   The Online Boutique application needs to be deployed"
    echo "   Please deploy the shop application first"
    exit 1
fi

# Check if frontend service exists
if ! kubectl get svc -n shop frontend >/dev/null 2>&1; then
    echo " Frontend service not found in shop namespace"
    echo "   Please deploy the Online Boutique application"
    exit 1
fi

echo " Shop services are deployed"

echo ""
echo "Step 4: Checking pod status..."

# Check if pods are running
FAILING_PODS=$(kubectl get pods -n shop --field-selector=status.phase!=Running --no-headers 2>/dev/null | wc -l)
if [ "$FAILING_PODS" -gt 0 ]; then
    echo "  Some pods are not running. Checking status..."
    kubectl get pods -n shop | grep -v Running
    echo ""
    echo " Attempting to restart failing pods..."
    kubectl delete pods -n shop --field-selector=status.phase!=Running 2>/dev/null || true
    echo "�� Waiting for pods to restart..."
    sleep 10
fi

echo " Pod status check completed"

echo ""
echo "Step 5: Fixing port forwarding..."

# Kill existing port forwards
echo " Stopping existing port forwards..."
kill_port 8080
kill_port 9090
kill_port 3000
sleep 2

# Start new port forwards
echo " Starting fresh port forwards..."

# Frontend (shop website)
echo "   Setting up frontend port-forward (port 8080)..."
kubectl port-forward -n shop svc/frontend 8080:8080 >/dev/null 2>&1 &
FRONTEND_PID=$!
sleep 3

# Prometheus
echo "   Setting up Prometheus port-forward (port 9090)..."
kubectl port-forward -n obsv svc/kp-kube-prometheus-stack-prometheus 9090:9090 >/dev/null 2>&1 &
PROMETHEUS_PID=$!
sleep 3

# Grafana (optional)
echo "   Setting up Grafana port-forward (port 3000)..."
kubectl port-forward -n obsv svc/kp-grafana 3000:80 >/dev/null 2>&1 &
GRAFANA_PID=$!
sleep 3

echo " Port forwarding setup completed"

echo ""
echo "Step 6: Testing service accessibility..."

# Test frontend
echo " Testing frontend (shop website)..."
if curl -s -f http://localhost:8080 >/dev/null 2>&1; then
    echo "    Frontend is accessible at http://localhost:8080"
else
    echo "    Frontend is not accessible"
    echo "    Trying alternative port-forward..."
    kill_port 8080
    kubectl port-forward -n shop svc/frontend-external 8080:80 >/dev/null 2>&1 &
    sleep 3
    if curl -s -f http://localhost:8080 >/dev/null 2>&1; then
        echo "    Frontend is now accessible via frontend-external service"
    else
        echo "    Frontend still not accessible. Check pod logs:"
        echo "      kubectl logs -n shop deployment/frontend"
    fi
fi

# Test Prometheus
echo " Testing Prometheus..."
if curl -s -f http://localhost:9090/-/healthy >/dev/null 2>&1; then
    echo "    Prometheus is accessible at http://localhost:9090"
else
    echo "    Prometheus is not accessible"
    echo "    Trying alternative Prometheus service..."
    kill_port 9090
    kubectl port-forward -n obsv svc/prometheus-operated 9090:9090 >/dev/null 2>&1 &
    sleep 3
    if curl -s -f http://localhost:9090/-/healthy >/dev/null 2>&1; then
        echo "    Prometheus is now accessible via prometheus-operated service"
    else
        echo "    Prometheus still not accessible. Check pod logs:"
        echo "      kubectl logs -n obsv statefulset/prometheus-kp-kube-prometheus-stack-prometheus"
    fi
fi

# Test Grafana
echo " Testing Grafana..."
if curl -s -f http://localhost:3000 >/dev/null 2>&1; then
    echo "    Grafana is accessible at http://localhost:3000"
else
    echo "     Grafana is not accessible (optional for demo)"
fi

echo ""
echo "Step 7: Final status check..."

# Check if all essential services are working
FRONTEND_OK=false
PROMETHEUS_OK=false

if curl -s -f http://localhost:8080 >/dev/null 2>&1; then
    FRONTEND_OK=true
fi

if curl -s -f http://localhost:9090/-/healthy >/dev/null 2>&1; then
    PROMETHEUS_OK=true
fi

echo ""
echo " FINAL STATUS:"
echo "================="

if [ "$FRONTEND_OK" = true ] && [ "$PROMETHEUS_OK" = true ]; then
    echo " ALL ESSENTIAL SERVICES ARE WORKING!"
    echo ""
    echo " Shop Website: http://localhost:8080"
    echo " Prometheus: http://localhost:9090"
    echo " Grafana: http://localhost:3000 (optional)"
    echo ""
    echo " Demo environment is ready!"
    echo ""
    echo "Next steps:"
    echo "1. Open http://localhost:8080 to see the shop website"
    echo "2. Run: ./start_ai_system.sh to start the AI system"
    echo "3. Run: python ai/demo_remediation_agent.py to test fault detection"
else
    echo " SOME SERVICES ARE NOT WORKING"
    echo ""
    if [ "$FRONTEND_OK" = false ]; then
        echo "    Shop website is not accessible"
    fi
    if [ "$PROMETHEUS_OK" = false ]; then
        echo "    Prometheus is not accessible"
    fi
    echo ""
    echo " Troubleshooting steps:"
    echo "1. Check if minikube is running: minikube status"
    echo "2. Check pod status: kubectl get pods -n shop"
    echo "3. Check service status: kubectl get svc -n shop"
    echo "4. Restart minikube: minikube stop && minikube start"
fi

echo ""
echo " Fix script completed!"