#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${ROOT_DIR}/.venv/bin/python"

if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Python venv not found at ${PYTHON_BIN}. Create one and install requirements:"
  echo "  python3 -m venv ${ROOT_DIR}/.venv && source ${ROOT_DIR}/.venv/bin/activate && pip install -r ${ROOT_DIR}/requirements.txt"
  exit 1
fi

echo "AI Observability Stack"
echo "Choose remediation mode:"
echo "1) Demo Mode (chaos engineering simulation)"
echo "2) Real-World Mode (production-ready remediation)"
read -p "Enter choice (1 or 2): " choice

# Train models if missing
if [[ ! -f "${ROOT_DIR}/ai/models/binary_classifier.pkl" ]] || [[ ! -f "${ROOT_DIR}/ai/models/anomaly_detector.pkl" ]]; then
  echo "Training models..."
  "${PYTHON_BIN}" "${ROOT_DIR}/ai/train_models.py"
fi

echo "Starting fault detection API on port 8081..."
"${PYTHON_BIN}" "${ROOT_DIR}/ai/fault_detection_api.py" &
API_PID=$!

trap 'echo "Stopping..."; kill ${API_PID} 2>/dev/null || true; exit 0' INT TERM

sleep 2

# Choose remediation agent based on mode
if [[ "$choice" == "2" ]]; then
  echo "Starting production remediation agent..."
  echo "This agent implements production-ready remediation strategies"
  "${PYTHON_BIN}" "${ROOT_DIR}/ai/production_remediation_agent.py"
else
  echo "Starting demo remediation agent..."
  echo "This agent simulates chaos engineering remediation"
  echo ""
  echo "  IMPORTANT: For interactive demos, run the agent manually:"
  echo "   python ai/demo_remediation_agent.py"
  echo ""
  echo " API is running on port 8081"
  echo " Ready for fault detection!"
  echo ""
  echo "Next steps:"
  echo "1. Open a NEW terminal"
  echo "2. Run: python ai/demo_remediation_agent.py"
  echo "3. In another terminal: python chaos/simulate_fault.py network-delay"
  echo ""
  echo "Press Ctrl+C to stop the API"
  
  # Keep the API running and wait for user to stop it
  wait ${API_PID}
fi


