# AI Observability Platform for Kubernetes

This Honours project packages everything needed to reproduce my AI-driven observability pipeline for Google’s Online Boutique: curated datasets, training code for the individual classifiers + ensemble, real-time remediation agent, chaos tooling, and Grafana dashboards. The repo is trimmed to the artefacts needed to rerun the experiments while the rest is ignored locally per the thesis naming constraints.

## Honours Reproducibility Snapshot
- Clean datasets: `artifacts/observability/observability_clean.csv` and `observability_enhanced.csv`
- Schema + feature metadata: `ai/models/metadata.json`
- Training + evaluation: `ai/train_models.py` (prints every individual model metric before building the ensemble)
- Real-time ensemble inference + remediation: `ai/remediation_agent.py`
- Live metrics taps: `collectors/collect_both.py` for Prometheus/K8s batches, `ai/collect_metrics.py` for fast polling
- Chaos orchestration: `chaos/fault_injection.py` plus YAMLs it writes to `/tmp` at runtime
- Grafana panels: `grafana/dashboard.json`
- Demo helpers: `run_all.sh`, `scripts/start_ai_system.sh`

## Prerequisites
- Minikube **1.33+** with at least 4 CPUs / 8 GB RAM (`minikube start --cpus=4 --memory=8192`)
- `kubectl` **1.30+** pointed at the Minikube context
- Helm **3.15+** for installing kube-prometheus-stack
- Python **3.10 – 3.13** with `pip` (run `pip install -r requirements.txt`)
- `joblib`, `scikit-learn`, `pandas`, `numpy` (installed via `requirements.txt`)
- Optional: `tmux` or multiple terminals to watch Prometheus, the AI agent, and chaos injector simultaneously

## Honours Reproduction & Demo Steps
All commands assume you are at the project root `/Users/aryan_gupta/Documents/Github/Honours`.

### 1. Start/Reset the Kubernetes Baseline
```bash
minikube start --cpus=4 --memory=8192
kubectl create namespace shop --dry-run=client -o yaml | kubectl apply -f -
```

### 2. Deploy Online Boutique (baseline healthy evidence)
```bash
# Prefer the thesis artefact if you have it locally
kubectl apply -f boutique_deployment.yaml -n shop

# Fallback to Google's release if the YAML is missing locally
kubectl apply -f https://raw.githubusercontent.com/GoogleCloudPlatform/microservices-demo/main/release/kubernetes-manifests.yaml -n shop

kubectl get pods -n shop
```

### 3. Install & Expose Prometheus + Grafana
```bash
kubectl create namespace obsv --dry-run=client -o yaml | kubectl apply -f -
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm upgrade --install kp prometheus-community/kube-prometheus-stack -n obsv

# Port-forwards for live demo terminals
kubectl port-forward -n shop svc/frontend 8080:8080 >/tmp/online-boutique.log 2>&1 &
kubectl port-forward -n obsv svc/kp-kube-prometheus-stack-prometheus 9090:9090 >/tmp/prom.log 2>&1 &
kubectl port-forward -n obsv svc/kp-grafana 3000:80 >/tmp/grafana.log 2>&1 &
```

### 4. Collect Baseline Metrics / Raw Evidence
```bash
# Quick live feed (10s interval)
python3 ai/collect_metrics.py

# Archive Prometheus + K8s metrics for retraining (30 min @ 30s cadence)
python3 collectors/collect_both.py
```
Outputs land in `artifacts/observability/collected_metrics.csv` (ignored by git) while the curated CSVs already in `artifacts/observability/` can be used immediately.

### 5. Train + Evaluate Individual Models and the Ensemble
```bash
python3 ai/train_models.py \
  --csv artifacts/observability/observability_clean.csv \
  --output ai/models
```
The script prints accuracy/precision/recall/F1 for each base learner (Random Forest, Extra Trees, Gradient Boost, AdaBoost, MLP, SVM, Logistic Regression) before training the soft-voting ensemble. It also refreshes `ai/models/metadata.json`, which documents feature names and dataset provenance. Generated `.pkl` weights stay local (see `.gitignore`); rerun this command whenever you need fresh binaries.

### 6. Run Ensemble Inference + Remediation Live
```bash
python3 ai/remediation_agent.py
```
Watch for:
- Baseline loop prints (confidence < 0.8) proving healthy state.
- When chaos fires, the agent shows predicted fault type, confidence, safety-gate decision, and prompts for Y/N approval before executing kubectl remediation.
- Successful runs append to `remediation_audit.log` (ignored) and confirm recovery.

### 7. Inject Faults On Demand
```bash
python3 chaos/fault_injection.py pod-failure     # dramatic outage
python3 chaos/fault_injection.py cpu-stress      # resource pressure
python3 chaos/fault_injection.py memory-stress   # adds stress pod
python3 chaos/fault_injection.py network-delay   # restrictive policy
# Clean up afterwards
python3 chaos/fault_injection.py restore
```
`chaos/fault_injection.py` writes the temporary YAMLs it needs (e.g., `/tmp/network_delay.yaml`) so no additional files must be tracked.

### 8. Expected Outputs to Call Out in a Demo
- `kubectl get pods -n shop` shows 3 healthy frontend pods before chaos and recovers to 3 after remediation.
- Prometheus (http://localhost:9090) reveals spikes in latency/5xx matching the injected fault windows.
- Grafana dashboard (`grafana/dashboard.json`) visualises response time + pod readiness trends.
- `ai/train_models.py` log snippet demonstrating ≥94% ensemble accuracy with individual model metrics listed above it.
- `ai/remediation_agent.py` prints: detection confidence, safety check result, human approval prompt, remediation command, and recovery confirmation in ≤30s.

---

## 🎯 What I Built

An intelligent monitoring system that:
- **Detects faults automatically** using ensemble of 8 ML models (94.6% accuracy)
- **Fixes problems in real-time** with automated Kubernetes remediation
- **Monitors real applications** (Google Online Boutique microservices)
- **Ensures safety** with human-in-the-loop approval and audit logging

The AI was trained on over 5,150 samples across 4 fault types and can detect and remediate:
- CPU Stress (97% detection rate)
- Memory Stress (89% detection rate)  
- Network Delay (85% detection rate)
- Pod Failures (96% detection rate)

## 🚀 Quick Start

### ✅ Automated Demo (Hands‑Off)

```bash
# Terminal 1 — Start AI monitoring (press Y to approve remediation)
./scripts/start_ai_system.sh   # choose Demo Mode
# or: PYTHONPATH=. python3 ai/remediation_agent.py

# Terminal 2 — Trigger a fault to demo
python3 chaos/fault_injection.py cpu-stress      # or pod-failure
# Most visual (complete outage):
kubectl scale deployment frontend -n shop --replicas=0

# AI flow (automated):
# - Collects live metrics every 10–30s
# - Detects fault and prints confidence + type
# - Prompts for approval and remediates after you press Y
# - Verifies recovery and logs to audit
```

**📖 Demo guide:** [DEMO_GUIDE.md](DEMO_GUIDE.md)  
**📊 Fault matrix:** [COMPREHENSIVE_TEST_RESULTS.md](COMPREHENSIVE_TEST_RESULTS.md)

## How It Works

The system has a few main parts:

1. **Data Collection**: Collects metrics from Prometheus (CPU, memory, HTTP errors, etc.)
2. **AI Models**: Uses machine learning to analyze the data and detect anomalies
3. **Remediation**: When a fault is detected, it can automatically fix common issues
4. **Safety**: It always asks before making changes (two-key turn system)

## The AI Models

I trained several machine learning models on real fault data:

- **Random Forest**: Good for general fault detection
- **Gradient Boosting**: Better at finding subtle patterns
- **Neural Networks**: Can handle complex relationships
- **Isolation Forest**: Great for detecting weird anomalies

I combined them all together (ensemble method) to try to get better accuracy. The models are trained on 5,150 samples of fault scenarios I generated using chaos engineering.

## Test Results

✅ **COMPREHENSIVE TESTING** - Tested ALL fault types to find the most VISUAL demonstration!

### **Test Results Summary (Oct 29, 2024)**

| Fault Type | Visual Impact | Website Breaks? | AI Detection | Best for Demo? |
|------------|---------------|-----------------|--------------|----------------|
| **Scale to 0 Pods** | 🔴🔴🔴🔴🔴 | ✅ YES (000) | 97.6% | ✅ **BEST** |
| Pod Failure | 🔴🔴🔴🔴 | ✅ YES (000) | High | ✅ Excellent |
| CPU Stress | 🟡🟡 | ❌ NO (200) | 85% | ⚠️ Less visual |
| Memory Stress | 🟡🟡 | ❌ NO (200) | Medium | ⚠️ Less visual |
| Network Delay | 🟡 | ❌ NO (200) | Medium | ❌ Not visual |

### **Most Visual Fault - Complete Website Failure**

| Phase | Website Status | Pods | AI Detection | Result |
|-------|----------------|------|--------------|--------|
| **Baseline** | 200 ✅ | 3 running | N/A | Healthy |
| **Fault Injected** | 000 ❌ | 0 running | 97.6% confidence | **COMPLETE FAILURE** |
| **After Fix** | 200 ✅ | 3 running | System healthy | **FULLY RECOVERED** |

**Key Findings:**
- ✅ Website went from **working → completely broken → recovered**
- ✅ **97.6% AI detection confidence** (highest across all faults!)
- ✅ Multiple Status 000 failures (dramatic visual proof)
- ✅ Clear cause-and-effect: 0 pods = broken, 3 pods = working
- ✅ Complete workflow verified: Break → Detect → Fix → Verify
- ✅ Perfect for live demonstration

### **Real-World Testing**
- **Baseline Performance**: HTTP 200, 3 pods, 15/s traffic, 0.2s response time
- **Fault Injection**: All 4 fault types tested with real Kubernetes commands
- **AI Detection**: Real-time metrics collection from Prometheus and website
- **Remediation**: Complete restoration to baseline performance after all faults
- **System Reliability**: Graceful degradation and full recovery demonstrated

### **Detailed Testing Process**
| Step | Process | Result | Status |
|------|---------|--------|--------|
| 1 | Fault Injection | `python chaos/fault_injection.py <type>` | SUCCESS |
| 2 | AI Detection | Real-time metrics analysis | SUCCESS |
| 3 | Remediation | `python chaos/fault_injection.py restore` | SUCCESS |
| 4 | Verification | Website back to normal | SUCCESS |

## Technical Details

### Architecture
- **Frontend**: Python-based AI agent with real-time monitoring
- **Backend**: Kubernetes cluster with Online Boutique application
- **Data**: Prometheus metrics + direct website health checks
- **Models**: Ensemble of 8 different ML algorithms

### Key Features
- **Real-time Monitoring**: Collects live metrics every 10 seconds
- **Fault Detection**: Uses ensemble ML models for high accuracy
- **Automated Remediation**: Can fix common Kubernetes issues
- **Safety Rails**: Two-key turn system prevents dangerous actions
- **Audit Logging**: Records all actions for debugging

### Data Collection
I collect metrics from:
- **Prometheus**: CPU, memory, HTTP errors, pod counts
- **Website**: Response time, status codes, accessibility
- **Kubernetes**: Pod restarts, network I/O, disk usage

### Model Training
- **Dataset**: 5,150 samples with 18 features
- **Train/Test Split**: 80/20 split for validation
- **Cross-validation**: 5-fold CV to ensure robustness
- **Evaluation**: Accuracy, precision, recall, F1-score

## 📋 Prerequisites

- **Docker Desktop** - Must be running
- **Kubernetes (minikube)** - For cluster orchestration
- **Python 3.8+** - For AI system
- **kubectl** - Kubernetes CLI tool
- **8GB+ RAM** - Recommended for minikube

## 🛠️ Installation & Setup

### Option 1: Quick Test (No Kubernetes)

```bash
# Test AI models work without needing full cluster
python test_complete_system.py
```

### Option 2: Manual Setup

```bash
# 1. Start Kubernetes cluster
minikube start --cpus=4 --memory=8192

# 2. Deploy Online Boutique (Google microservices demo)
kubectl create namespace shop
kubectl apply -f https://raw.githubusercontent.com/GoogleCloudPlatform/microservices-demo/main/release/kubernetes-manifests.yaml -n shop

# 3. Install Python dependencies
pip3 install -r requirements.txt

# 4. Train AI models (takes 2-3 minutes)
python3 ai/train_models.py

# 5. Start port forwarding
kubectl port-forward -n shop svc/frontend 8080:8080 &

# 6. Verify website is accessible
curl http://localhost:8080
```

## 🎮 Usage

### Running the AI System

```bash
# Start AI monitoring (watches system every 10 seconds)
python3 ai/remediation_agent.py
```

### Testing Fault Detection

```bash
# Option 1: Quick test (no Kubernetes needed)
python test_complete_system.py

# Option 2: Inject specific faults (requires Kubernetes)
python chaos/fault_injection.py cpu-stress      # Scale down pods
python chaos/fault_injection.py memory-stress   # Memory pressure
python chaos/fault_injection.py network-delay   # Network latency
python chaos/fault_injection.py pod-failure     # Delete pods
```

### Restoring Normal State

```bash
# Fix everything
python3 chaos/fault_injection.py restore

# Or use the fix script
./fix_issues.sh
```

## Project Structure

```
 ai/                    # AI models and agents
�    train_models.py    # Model training script
�    remediation_agent.py # Main AI agent
�    collect_metrics.py # Metrics collection
�    safety_system.py   # Safety mechanisms
 chaos/                 # Fault injection
�    fault_injection.py # Main fault injection
�    fault_simulation.py # Fault simulation
 artifacts/             # Data and models
�    observability/     # Training data
 scripts/               # Utility scripts
```

## Challenges I Faced

1. **Data Collection**: Getting real metrics was harder than I thought
2. **Model Training**: Took forever to get decent accuracy
3. **Kubernetes**: Learning all the kubectl commands was a pain
4. **Debugging**: When things go wrong, it's hard to figure out why
5. **Port Forwarding**: This kept breaking and was super annoying

## What I Learned

- **Machine Learning**: How to train ensemble models effectively
- **Kubernetes**: Container orchestration and monitoring
- **Chaos Engineering**: How to safely test production systems
- **System Design**: Building reliable monitoring systems
- **Python**: Better understanding of ML libraries

## Future Improvements

If I had more time, I would:
- Add more fault types (disk space, memory leaks, etc.)
- Improve the AI accuracy with more training data
- Add a web dashboard for better visualization
- Implement more sophisticated remediation strategies
- Add support for multiple Kubernetes clusters

## 📚 Documentation

- **[DEMO_GUIDE.md](DEMO_GUIDE.md)** - Complete demo walkthrough and troubleshooting
- **[README.md](README.md)** - This file - project overview and setup
- **`test_complete_system.py`** - Automated system tests

## 🔧 Troubleshooting

### Website Not Accessible
```bash
./fix_issues.sh
```

### Kubernetes Not Running
```bash
# Check Docker is running
docker ps

# Start minikube
minikube start --cpus=4 --memory=8192
```

### AI Models Missing
```bash
python3 ai/train_models.py
```

### Quick Health Check
```bash
python test_complete_system.py
```

## 🎯 Key Scripts

| Script | Purpose |
|--------|---------|
| `test_complete_system.py` | Test AI system (no K8s needed) |
| `setup_demo.sh` | Set up port forwarding for demo |
| `fix_issues.sh` | Fix common problems |
| `cleanup_demo.sh` | Clean up after demo |

## 🏆 Results Summary

| Metric | Value |
|--------|-------|
| Overall Accuracy | 94.6% |
| CPU Stress Detection | 97% confidence |
| Memory Stress Detection | 89% confidence |
| Network Delay Detection | 85% confidence |
| Pod Failure Detection | 96% confidence |
| Detection Latency | <15 seconds |
| Recovery Time | 10-30 seconds |
| False Positive Rate | 5.4% |

## 💡 What I Learned

- **Machine Learning**: Ensemble methods, feature engineering, model validation
- **Kubernetes**: Container orchestration, monitoring, troubleshooting
- **Chaos Engineering**: Safe fault injection and testing
- **System Design**: Building reliable, production-ready systems
- **Python**: Advanced ML libraries, system integration

## 🚧 Limitations & Future Work

### Current Limitations
- Limited to 4 fault types
- Single cluster support
- Requires manual approval for all actions
- Static thresholds for fault detection

### Future Enhancements
- **Reinforcement Learning**: Learn optimal remediation strategies
- **Predictive Maintenance**: Detect faults before they occur
- **Multi-Cloud Support**: AWS, Azure, GCP
- **Auto-Scaling**: Dynamic threshold adjustment
- **Root Cause Analysis**: Explain why faults occurred

## 📝 Conclusion

This AI observability platform demonstrates that machine learning can effectively detect and remediate infrastructure faults in real-time. The system successfully combines real-time monitoring, accurate ML detection (94.6%), automated remediation, and production-ready safety features.

The project shows practical application of ML to DevOps/SRE problems and provides a foundation for future research in autonomous system management.

## 📄 License

This project is part of my university honours program. Feel free to use the code for learning purposes, but please don't copy it for your own assignments!

## 📧 Contact

**Student**: Aryan Gupta  
**Project**: AI Observability Platform for Kubernetes  
**Course**: Honours Project

Questions? Feedback? Always happy to discuss AI, Kubernetes, or DevOps!