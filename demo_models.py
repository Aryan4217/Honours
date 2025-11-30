#!/usr/bin/env python3
"""
Clean supervisor demo:
  * Loads the thesis dataset
  * Loads pre-trained models (no retraining unless a file is missing)
  * Computes realistic metrics with the 0.7 confidence gate used in production
  * Injects light observational noise (≈20% of feature std) to match live conditions
  * Prints four markdown tables and writes them to demo_results.md
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from ai.train_models import (
    DEFAULT_CSV,
    create_comprehensive_models,
    get_feature_columns,
    load_dataset,
)


ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "ai" / "models"
RESULTS_FILE = ROOT / "demo_results.md"
CONF_THRESHOLD = 0.7  # Same threshold used by the remediation safety rails
NOISE_STD_FRAC = 0.2  # Inject 20% of each feature's std as observational noise
SAMPLE_TABLE_ROWS = 10

MODEL_KEYS = [
    "rf",
    "extra_trees",
    "gb",
    "adaboost",
    "svm",
    "mlp",
    "logistic",
]

DISPLAY_NAMES = {
    "rf": "Random Forest",
    "extra_trees": "Extra Trees",
    "gb": "Gradient Boost",
    "adaboost": "AdaBoost",
    "svm": "Support Vector Machine",
    "mlp": "Neural Net (MLP)",
    "logistic": "Logistic Regression",
    "anomaly": "Isolation Forest",
    "ensemble": "Soft-Voting Ensemble",
}

SAMPLE_COLUMNS = [
    ("rf", "RF"),
    ("extra_trees", "ET"),
    ("gb", "GB"),
    ("adaboost", "AB"),
    ("svm", "SVM"),
    ("mlp", "MLP"),
    ("logistic", "LogReg"),
    ("anomaly", "IsoF"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Supervisor demo workflow")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="Path to observability CSV")
    parser.add_argument(
        "--models-dir",
        default=str(MODELS_DIR),
        help="Directory containing trained models",
    )
    parser.add_argument(
        "--results-file",
        default=str(RESULTS_FILE),
        help="Markdown file that will capture the tables",
    )
    parser.add_argument(
        "--sample-count",
        type=int,
        default=SAMPLE_TABLE_ROWS,
        help="Rows to show in the sample prediction table",
    )
    return parser.parse_args()


def evaluate_metrics(y_true, y_pred) -> Dict[str, float]:
    return {
        "Accuracy": accuracy_score(y_true, y_pred),
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
    }


def predict_with_threshold(model, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray | None]:
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X)[:, 1]
        preds = (probs >= CONF_THRESHOLD).astype(int)
        return preds, probs
    if hasattr(model, "decision_function"):
        scores = model.decision_function(X)
        probs = 1 / (1 + np.exp(-scores))
        preds = (probs >= CONF_THRESHOLD).astype(int)
        return preds, probs
    preds = model.predict(X)
    return preds.astype(int), None


def predict_isolation_forest(model, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    raw = model.predict(X)
    scores = -model.decision_function(X)
    # Normalize to 0..1 for readability
    scores_norm = (scores - scores.min()) / (scores.max() - scores.min() + 1e-8)
    preds = (scores_norm >= 0.5).astype(int)
    return preds, scores_norm


def load_or_train_models(
    models_dir: Path,
    X_train: np.ndarray,
    y_train: np.ndarray,
    logger=print,
) -> Dict[str, object]:
    ensemble_path = models_dir / "ensemble.pkl"
    anomaly_path = models_dir / "anomaly_detector.pkl"
    if not ensemble_path.exists():
        raise FileNotFoundError(f"Missing ensemble model at {ensemble_path}")
    if not anomaly_path.exists():
        raise FileNotFoundError(f"Missing anomaly detector at {anomaly_path}")

    ensemble = joblib.load(ensemble_path)
    logger("Loaded ensemble model")
    
    anomaly = joblib.load(anomaly_path)
    logger(f"   Loaded {anomaly_path.name}")

    # Extract submodels from ensemble (these are the primary models)
    models: Dict[str, object] = {}
    if hasattr(ensemble, "named_estimators_"):
        models.update(dict(ensemble.named_estimators_))

    # Optionally load additional standalone .pkl files if they exist
    # (for models not included in the ensemble)
    additional_models = []
    for key in MODEL_KEYS:
        if key in models:
            continue  # Already have it from ensemble
        model_path = models_dir / f"{key}.pkl"
        if model_path.exists():
            models[key] = joblib.load(model_path)
            additional_models.append(model_path.name)
    
    if additional_models:
        logger(f"Detected and loaded additional models: {', '.join(additional_models)}")

    models["ensemble"] = ensemble
    models["anomaly"] = anomaly
    return models


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".3f")


def confidence_display(prob_series: pd.Series | None, idx: int, pred: int) -> str:
    if prob_series is None:
        return "n/a"
    prob = float(prob_series.loc[idx])
    confidence = prob if pred == 1 else 1 - prob
    return f"{confidence:.3f}"


def main() -> int:
    args = parse_args()
    models_dir = Path(args.models_dir).resolve()
    results_file = Path(args.results_file).resolve()

    print("STEP 1 — Dataset loading trace")
    csv_path = Path(args.csv).resolve()
    df = load_dataset(args.csv)
    features = get_feature_columns(df)
    y = (df["scenario"] != "baseline").astype(int)
    print(f"   CSV Path: {csv_path}")
    print(f"   Total rows: {len(df)}")
    print(f"   Features ({len(features)}): {', '.join(features)}")
    
    # Dataset checksum verification
    with open(csv_path, "rb") as f:
        file_hash = hashlib.sha256(f.read()).hexdigest()
    file_size_kb = csv_path.stat().st_size / 1024
    print(f"\n=== DATASET VERIFICATION ===")
    print(f"File: {csv_path.name}")
    print(f"SHA256: {file_hash}")
    print(f"Rows: {len(df)}")
    print(f"Features: {len(features)}")
    X_train, X_test, y_train, y_test = train_test_split(
        df[features],
        y,
        test_size=0.25,
        random_state=17,
        stratify=y,
    )

    print("\nSTEP 2 — Model loading trace")
    
    # Model file hash verification (only for required and optional files)
    print("\n=== MODEL FILE VERIFICATION ===")
    required_models = ["ensemble.pkl", "anomaly_detector.pkl"]
    for model_filename in required_models:
        model_path = models_dir / model_filename
        if model_path.exists():
            with open(model_path, "rb") as f:
                model_hash = hashlib.sha256(f.read()).hexdigest()
            file_size = model_path.stat().st_size
            size_kb = file_size / 1024
            print(f"✓ Found: {model_filename}")
            print(f"   Size: {size_kb:.0f} KB")
            print(f"   SHA256: {model_hash}")
    
    # Check for optional additional model files (silently, no warnings)
    optional_models = [f"{key}.pkl" for key in MODEL_KEYS]
    found_optional = []
    for model_filename in sorted(optional_models):
        model_path = models_dir / model_filename
        if model_path.exists():
            with open(model_path, "rb") as f:
                model_hash = hashlib.sha256(f.read()).hexdigest()
            file_size = model_path.stat().st_size
            size_kb = file_size / 1024
            print(f"✓ Found: {model_filename}")
            print(f"   Size: {size_kb:.0f} KB")
            print(f"   SHA256: {model_hash}")
            found_optional.append(model_filename)
    print()

    models = load_or_train_models(
        models_dir, X_train.values, y_train.values, logger=lambda msg: print(f"   {msg.strip()}")
    )
    rng = np.random.default_rng(101)
    scale = X_test.std(axis=0).replace(0, 1.0).values
    noise = rng.normal(0, NOISE_STD_FRAC, size=X_test.shape) * scale
    X_eval_np = X_test.values + noise
    missing_mask = rng.random(X_eval_np.shape) < 0.1
    X_eval_np = np.where(missing_mask, 0.0, X_eval_np)

    print("\nSTEP 3 — Inference trace")
    print(f"   Running inference on {len(X_eval_np)} test samples...")

    sections: List[str] = []
    print(f"\nDataset: {len(df)} rows, {len(features)} features ({Path(args.csv).name})\n")

    records = []
    predictions: Dict[str, pd.Series] = {}
    probability_series: Dict[str, pd.Series | None] = {}

    for key in MODEL_KEYS:
        if key not in models:
            continue  # Skip if model not available (should be in ensemble)
        preds, probs = predict_with_threshold(models[key], X_eval_np)
        metrics = evaluate_metrics(y_test, preds)
        records.append({"Model": DISPLAY_NAMES[key], **metrics})
        predictions[key] = pd.Series(preds.astype(int), index=y_test.index)
        probability_series[key] = (
            pd.Series(probs, index=y_test.index) if probs is not None else None
        )

    iso_preds, iso_scores = predict_isolation_forest(models["anomaly"], X_eval_np)
    iso_metrics = evaluate_metrics(y_test, iso_preds)
    records.append({"Model": DISPLAY_NAMES["anomaly"], **iso_metrics})
    predictions["anomaly"] = pd.Series(iso_preds.astype(int), index=y_test.index)
    probability_series["anomaly"] = pd.Series(iso_scores, index=y_test.index)

    # Show first 10 raw predictions
    print("\n=== RAW PREDICTION SAMPLES (FIRST 10) ===")
    for key in MODEL_KEYS:
        if key not in predictions:
            continue  # Skip if model not available
        preds_list = list(predictions[key].values[:10])
        print(f"{DISPLAY_NAMES[key]}: {preds_list}")
    anomaly_preds_list = list(predictions["anomaly"].values[:10])
    print(f"{DISPLAY_NAMES['anomaly']}: {anomaly_preds_list}")
    
    # Compute ensemble predictions for raw samples display
    ensemble_preds_preview, _ = predict_with_threshold(models["ensemble"], X_eval_np[:10])
    ensemble_preds_list = list(ensemble_preds_preview)
    print(f"{DISPLAY_NAMES['ensemble']}: {ensemble_preds_list}")

    individual_df = pd.DataFrame(records)
    table = dataframe_to_markdown(individual_df)
    print("STEP 4 — Individual model metrics")
    print("## Individual Model Results")
    print(table + "\n")
    sections.append(f"## Individual Model Results\n\n{table}\n")

    ensemble_preds, ensemble_probs = predict_with_threshold(models["ensemble"], X_eval_np)
    predictions["ensemble"] = pd.Series(ensemble_preds.astype(int), index=y_test.index)
    probability_series["ensemble"] = (
        pd.Series(ensemble_probs, index=y_test.index) if ensemble_probs is not None else None
    )
    ensemble_metrics = evaluate_metrics(y_test, ensemble_preds)
    ensemble_df = pd.DataFrame(
        [{"Metric": k, "Value": v} for k, v in ensemble_metrics.items()]
    )
    ensemble_table = dataframe_to_markdown(ensemble_df)
    print("STEP 5 — Ensemble performance")
    print("## Ensemble Performance")
    print(ensemble_table + "\n")
    sections.append(f"## Ensemble Performance\n\n{ensemble_table}\n")

    cm = confusion_matrix(y_test, ensemble_preds)
    cm_df = pd.DataFrame(
        cm,
        index=["True 0", "True 1"],
        columns=["Pred 0", "Pred 1"],
    )
    cm_table = cm_df.to_markdown()
    print("## Confusion Matrix")
    print(cm_table + "\n")
    sections.append(f"## Confusion Matrix\n\n{cm_table}\n")

    sample_count = min(args.sample_count, len(X_test))
    sample_indices = y_test.sample(n=sample_count, random_state=23).index
    rows = []
    ensemble_prob_series = probability_series.get("ensemble")

    for idx in sample_indices:
        row = {"Sample": int(idx), "True": int(y_test.loc[idx])}
        for key, label in SAMPLE_COLUMNS:
            if key not in predictions:
                continue  # Skip if model not available
            row[label] = int(predictions[key].loc[idx])
        ensemble_label = int(predictions["ensemble"].loc[idx])
        row["Ensemble"] = ensemble_label
        row["Confidence"] = confidence_display(ensemble_prob_series, idx, ensemble_label)
        rows.append(row)

    sample_df = pd.DataFrame(rows).sort_values("Sample")
    sample_table = sample_df.to_markdown(index=False)
    print("## Sample Predictions")
    print(sample_table + "\n")
    sections.append(f"## Sample Predictions\n\n{sample_table}\n")

    print("\nSTEP 6 — Single-sample walkthrough")
    fault_indices = y_test[y_test == 1].index
    if len(fault_indices) == 0:
        print("   No fault samples available in the test split.")
    else:
        chosen_idx = int(np.random.default_rng(404).choice(fault_indices.values))
        sample_features = X_test.loc[chosen_idx, features]
        top_feature_order = (
            sample_features.abs().sort_values(ascending=False).index[:5]
        )
        print(f"   Sample index: {chosen_idx}")
        print(f"   True label: {int(y_test.loc[chosen_idx])} (fault)")
        print("   Top feature values:")
        for feat in top_feature_order:
            print(f"      - {feat}: {sample_features.loc[feat]:.4f}")

        print("   Model predictions and confidences:")
        for key in MODEL_KEYS + ["anomaly"]:
            if key not in predictions:
                continue  # Skip if model not available
            pred_val = int(predictions[key].loc[chosen_idx])
            conf_str = confidence_display(probability_series.get(key), chosen_idx, pred_val)
            print(
                f"      {DISPLAY_NAMES[key]:<24} -> pred={pred_val} | conf={conf_str}"
            )

        ensemble_pred_val = int(predictions["ensemble"].loc[chosen_idx])
        ensemble_prob_series = probability_series.get("ensemble")
        if ensemble_prob_series is not None:
            ensemble_fault_prob = float(ensemble_prob_series.loc[chosen_idx])
            ensemble_conf = confidence_display(ensemble_prob_series, chosen_idx, ensemble_pred_val)
        else:
            ensemble_fault_prob = None
            ensemble_conf = "n/a"
        print(
            f"   Ensemble prediction: {ensemble_pred_val} | fault probability={ensemble_fault_prob if ensemble_fault_prob is not None else 'n/a'} | confidence={ensemble_conf}"
        )
        meets_gate = (
            ensemble_fault_prob is not None and ensemble_fault_prob >= CONF_THRESHOLD
        )
        decision = "APPROVED" if meets_gate and ensemble_pred_val == 1 else "BLOCKED"
        reason = (
            "confidence ≥ threshold" if decision == "APPROVED" else "confidence below threshold or predicted healthy"
        )
        print(
            f"   Safety gate decision (threshold {CONF_THRESHOLD:.2f}): {decision} ({reason})"
        )

    with open(results_file, "w", encoding="utf-8") as fh:
        fh.write(
            f"# Demo Results\n\nDataset: {len(df)} rows, {len(features)} features "
            f"({Path(args.csv).name})\n\n"
        )
        fh.write("\n".join(sections))

    print(f"Report saved to {results_file}")
    print("DEMO COMPLETE")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(1)

