#!/bin/bash

echo "🚀 AI Observability Platform - Complete System Runner"
echo "====================================================="
echo ""

# Check if we're in the right directory
if [ ! -f "ai/remediation_agent.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    echo "   Current directory: $(pwd)"
    echo "   Expected files: ai/remediation_agent.py"
    exit 1
fi

echo "📋 Step 1: System Prerequisites Check"
echo "-------------------------------------"

# Check if Kubernetes is running
if ! kubectl cluster-info >/dev/null 2>&1; then
    echo "❌ Kubernetes cluster is not running"
    echo "   Please start your Kubernetes cluster first"
    exit 1
fi
echo "✅ Kubernetes cluster is running"

# Check if shop namespace exists
if ! kubectl get namespace shop >/dev/null 2>&1; then
    echo "❌ Shop namespace not found"
    echo "   Please deploy the Online Boutique first"
    exit 1
fi
echo "✅ Shop namespace exists"

# Check if website is accessible
if ! curl -s http://localhost:8080 >/dev/null 2>&1; then
    echo "⚠️  Website not accessible, fixing port forwarding..."
    ./fix_issues.sh
fi
echo "✅ Website is accessible"

echo ""
echo "🤖 Step 2: AI System Check"
echo "--------------------------"

# Check if AI models exist
if [ ! -f "ai/models/ensemble.pkl" ]; then
    echo "⚠️  AI models not found, training them..."
    source .venv/bin/activate
    python ai/train_models.py
fi
echo "✅ AI models are ready"

# Check if Python environment is ready
if [ ! -d ".venv" ]; then
    echo "⚠️  Python virtual environment not found, creating it..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
fi
echo "✅ Python environment is ready"

echo ""
echo "🎯 Step 3: Choose Operation Mode"
echo "-------------------------------"
echo "1) Collect Training Data (30 minutes)"
echo "2) Start AI Monitoring (continuous)"
echo "3) Run Fault Injection Demo"
echo "4) Complete System Test"
echo "5) Exit"
echo ""

read -p "Select option (1-5): " choice

case $choice in
    1)
        echo ""
        echo "📊 Starting Data Collection..."
        echo "This will collect metrics for 30 minutes to train AI models"
        echo "Press Ctrl+C to stop early"
        echo ""
        source .venv/bin/activate
        python collectors/collect_both.py
        ;;
    2)
        echo ""
        echo "🤖 Starting AI Monitoring..."
        echo "The AI will monitor the system and detect faults"
        echo "Press Ctrl+C to stop"
        echo ""
        source .venv/bin/activate
        python ai/remediation_agent.py
        ;;
    3)
        echo ""
        echo "🎭 Starting Fault Injection Demo..."
        echo "Available fault types:"
        echo "  - cpu-stress"
        echo "  - memory-stress"
        echo "  - network-delay"
        echo "  - pod-failure"
        echo "  - restore"
        echo ""
        read -p "Enter fault type: " fault_type
        python chaos/fault_injection.py $fault_type
        ;;
    4)
        echo ""
        echo "🧪 Running Complete System Test..."
        source .venv/bin/activate
        python test_complete_system.py
        ;;
    5)
        echo "Exiting..."
        exit 0
        ;;
    *)
        echo "Invalid option. Exiting..."
        exit 1
        ;;
esac

echo ""
echo "✅ Operation completed!"
echo "======================"



