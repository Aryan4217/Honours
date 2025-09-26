#!/usr/bin/env bash
# Cleanup Demo Environment - Remove Unnecessary Files
# This script removes files not needed for the demo
# I added this because manually cleaning up was getting tedious
# The port forwarding cleanup was the most important part.

set -e

echo "� Cleaning up AI Observability Demo Environment"
echo "=============================================="

echo "Removing unnecessary files..."

# Remove old data collection scripts (not needed for demo)
echo "Removing old data collection scripts..."
rm -f collectors/collect_prometheus.py 2>/dev/null || true
rm -f collectors/collect_both.py 2>/dev/null || true
rm -f scripts/run_data_collection.sh 2>/dev/null || true
rm -f scripts/run_comprehensive_data_collection.sh 2>/dev/null || true
rm -f scripts/run_all_with_locust.sh 2>/dev/null || true

# Remove old AI files (renamed)
echo "Removing old AI files..."
rm -f ai/predict_api.py 2>/dev/null || true
rm -f ai/remediation_agent.py 2>/dev/null || true
rm -f ai/real_world_remediation_agent.py 2>/dev/null || true
rm -f scripts/run_ai_stack.sh 2>/dev/null || true

# Remove old demo files
echo "Removing old demo files..."
rm -f DEMO_GUIDE.md 2>/dev/null || true
rm -f DEMO_EXPLANATION.md 2>/dev/null || true
rm -f test_fault_detection.py 2>/dev/null || true
rm -f test_ai_detection.py 2>/dev/null || true

# Remove old chaos files
echo "Removing old chaos files..."
rm -f chaos/pod-stress.yaml 2>/dev/null || true

# Remove old artifacts (keep latest)
echo "Removing old artifacts..."
rm -f artifacts/observability/observability_20250901_191105.csv 2>/dev/null || true

# Remove backup files
echo "Removing backup files..."
rm -f ai/collect_current_metrics.py.backup 2>/dev/null || true

# Remove Python cache files
echo "Removing Python cache files..."
find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

echo " Cleanup completed!"
echo ""
echo "� Remaining files for demo:"
echo "  - ai/ (AI models and scripts)"
echo "  - chaos/ (fault simulation)"
echo "  - scripts/ (demo scripts)"
echo "  - MANUAL_DEMO_STEPS.md (demo guide)"
echo "  - setup_demo.sh (setup script)"
echo "  - artifacts/observability/observability_comprehensive.csv (training data)"
echo ""
echo " Demo environment is clean and ready!"

