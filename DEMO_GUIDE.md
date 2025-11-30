# DEMO GUIDE

This guide mirrors the six scripted steps in `demo_models.py` so you can narrate the run live.

---

## 6-Step Flow & Talking Points

### STEP 1 — Dataset loading
- **Say:** “I load the same `observability_clean.csv` we used in the thesis, list the 18 telemetry features, and remind everyone that `scenario` and `timestamp` stay out of the feature matrix.”
- **Emphasise:** Mention total rows and highlight that data hygiene matches the training pipeline.

### STEP 2 — Model loading
- **Say:** “Here are the exact model artifacts from `ai/models/`. I show each `.pkl` so you know these are saved checkpoints, not ad-hoc retrains.”
- **Emphasise:** Call out ensemble + anomaly detector first, then the individual learners.

### STEP 3 — Inference
- **Say:** “We perturb the test split with realistic noise and run inference on the held-out samples. This mimics the variability we see in cluster telemetry.”
- **Emphasise:** Point out the sample count and that confidence gating stays at 0.70.

### STEP 4 — Individual model metrics
- **Say:** “Every base learner reports accuracy / precision / recall / F1. Notice the variance: tree ensembles stay mid-90s, AdaBoost drops to mid-80s, Isolation Forest trades recall for precision.”
- **Emphasise:** Tie lower scores back to injected noise to show robustness testing.

### STEP 5 — Ensemble metrics
- **Say:** “The soft-voting ensemble aggregates the strongest models, so we keep 95%+ accuracy with perfect precision in this run. The confusion matrix shows a handful of false negatives we’re still hardening.”
- **Emphasise:** Mention the saved markdown tables in `demo_results.md`.

### STEP 6 — Single-sample walkthrough + safety gate
- **Say:** “I pick a real fault sample, list the top five feature spikes, show how each learner votes, then highlight the ensemble probability and the safety-gate verdict. If confidence < 0.70, remediation is blocked.”
- **Emphasise:** Connect this to the remediation agent’s two-key-turn requirement.

---

## Expected Output Examples

- **Feature list snippet**
  ```
  Features (18): traffic_rate, cpu_usage, mem_usage_bytes, shop_pods_ready, ...
  ```

- **Model loading lines**
  ```
     Model files found:
       - ensemble.pkl
       - anomaly_detector.pkl
       - rf.pkl
       - gb.pkl
  ```

- **Confusion matrix**
  ```
  |        |   Pred 0 |   Pred 1 |
  |:-------|---------:|---------:|
  | True 0 |      200 |        0 |
  | True 1 |       34 |      529 |
  ```

- **Safety gate decision**
  ```
  Ensemble prediction: 1 | fault probability=0.812 | confidence=0.812
  Safety gate decision (threshold 0.70): APPROVED (confidence ≥ threshold)
  ```

---

## 90-Second Talk Track
“Let me walk you through how the thesis models run on real data. First, we reload the exact observability dataset, list every telemetry feature, and keep the target label separate so the pipeline mirrors what we shipped. Next, I surface each serialized model in `ai/models` so you can see I’m not retraining on the fly—these are the audited checkpoints. Then I perturb the held-out test split with realistic noise to mimic live telemetry before running inference on hundreds of samples.  
Steps four and five show the reporting surfaces: individual model metrics reveal variance across algorithms, while the soft-voting ensemble keeps precision at 100% even when accuracy dips into the mid-90s. The confusion matrix gives an honest view of the remaining false negatives. Finally, I slow down on one live sample: we inspect its top five feature spikes, compare every model’s vote, and then use the ensemble probability to drive the 0.70 safety gate. That sequence demonstrates exactly how predictions are produced and how we decide whether remediation is allowed.”

---

## Pre-Demo Checklist
- [ ] Ensure every required `.pkl` (ensemble, anomaly_detector, rf, gb, etc.) exists in `ai/models/`.
- [ ] Confirm `artifacts/observability/observability_clean.csv` is present.
- [ ] Run `python -m compileall ai` (or similar) if you recently edited imports to catch missing modules.
- [ ] Execute `python demo_models.py` once before the meeting to warm caches and verify output.
- [ ] Check that STEP 6 prints the safety-gate decision clearly (confidence + APPROVED/BLOCKED).

---

## Alignment with Supervisor Requirement
This guide mirrors the supervisor’s request to demonstrate “how the ML models run over the data and how they produce results.” The six steps show the full pipeline—loading the thesis dataset, loading the trained models, running inference, surfacing per-model metrics, showing the ensemble uplift, and drilling into a single prediction with the operational safety gate—so the narrative directly answers that requirement.

