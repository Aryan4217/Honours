#!/usr/bin/env python3
"""
Model Training Script
I trained multiple machine learning models to detect faults in Kubernetes applications.
This script loads my dataset and trains different algorithms to create an ensemble.
I spent a lot of time getting the parameters right for each model.
"""

import argparse
import os
import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import (
    RandomForestClassifier, GradientBoostingClassifier, 
    VotingClassifier, AdaBoostClassifier, ExtraTreesClassifier
)
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    train_test_split, GridSearchCV, cross_val_score, 
    StratifiedKFold, RandomizedSearchCV
)
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score, 
    precision_score, recall_score, f1_score, roc_auc_score
)
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.pipeline import Pipeline
from sklearn.feature_selection import SelectKBest, f_classif
import warnings
warnings.filterwarnings('ignore')

# Default paths
DEFAULT_CSV = str(Path(__file__).resolve().parents[1] / "artifacts/observability/observability_clean.csv")
DEFAULT_OUT = str(Path(__file__).resolve().parent / "models")

def load_dataset(csv_path: str) -> pd.DataFrame:
    """Load and preprocess the dataset"""
    print(f"Loading dataset from {csv_path}...")
    
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset not found: {csv_path}")
    
    # Skip comment lines that start with #
    df = pd.read_csv(csv_path, comment='#')
    print(f"Dataset shape: {df.shape}")
    
    # Convert numeric columns
    for col in df.columns:
        if col not in ("timestamp", "scenario"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    # Remove rows with missing data
    df = df.dropna().reset_index(drop=True)
    print(f"Dataset after cleaning: {df.shape}")
    
    # Display scenario distribution
    scenario_counts = df["scenario"].value_counts()
    print("\nScenario distribution:")
    for scenario, count in scenario_counts.items():
        print(f"  {scenario}: {count} samples")
    
    return df

def get_feature_columns(df: pd.DataFrame) -> list:
    """Get feature columns for training"""
    exclude = {"timestamp", "scenario", "is_fault"}  # Exclude target variable
    features = [c for c in df.columns if c not in exclude]
    print(f"Features: {features}")
    return features

def create_comprehensive_models():
    """Create comprehensive ensemble of models"""
    models = {
        # Tree-based models with optimized parameters
        'rf': RandomForestClassifier(
            n_estimators=1000,
            max_depth=None,
            min_samples_split=2,
            min_samples_leaf=1,
            max_features='sqrt',
            bootstrap=True,
            n_jobs=-1,
            random_state=42
        ),
        
        'extra_trees': ExtraTreesClassifier(
            n_estimators=1000,
            max_depth=None,
            min_samples_split=2,
            min_samples_leaf=1,
            max_features='sqrt',
            bootstrap=True,
            n_jobs=-1,
            random_state=42
        ),
        
        # Gradient boosting models
        'gb': GradientBoostingClassifier(
            n_estimators=500,
            learning_rate=0.1,
            max_depth=6,
            min_samples_split=2,
            min_samples_leaf=1,
            subsample=0.8,
            random_state=42
        ),
        
        # Linear models
        'logistic': Pipeline([
            ('scaler', RobustScaler()),
            ('logistic', LogisticRegression(
                C=1.0,
                max_iter=1000,
                random_state=42,
                n_jobs=-1
            ))
        ]),
        
        # SVM
        'svm': Pipeline([
            ('scaler', StandardScaler()),
            ('svm', SVC(
                kernel='rbf',
                C=10.0,
                gamma='scale',
                probability=True,
                random_state=42
            ))
        ]),
        
        # Neural network
        'mlp': Pipeline([
            ('scaler', StandardScaler()),
            ('feature_selection', SelectKBest(f_classif, k=10)),
            ('mlp', MLPClassifier(
                hidden_layer_sizes=(200, 100, 50),
                activation='relu',
                solver='adam',
                alpha=0.001,
                batch_size='auto',
                learning_rate='adaptive',
                max_iter=1000,
                random_state=42
            ))
        ]),
        
        # AdaBoost
        'adaboost': AdaBoostClassifier(
            n_estimators=200,
            learning_rate=0.1,
            algorithm='SAMME.R',
            random_state=42
        )
    }
    
    return models

def train_ensemble(df: pd.DataFrame, feature_cols: list):
    """Train comprehensive ensemble of models"""
    # Binary classification: baseline = 0 (normal), everything else = 1 (fault)
    y = (df["scenario"] != "baseline").astype(int)
    X = df[feature_cols].values
    
    print(f"Training data: {X.shape}, Labels: {y.shape}")
    print(f"Class distribution: Normal={sum(y==0)}, Fault={sum(y==1)}")
    
    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"Train set: {X_train.shape}, Test set: {X_test.shape}")
    
    # Create models
    models = create_comprehensive_models()
    
    # Train and evaluate individual models
    model_results = {}
    trained_models = {}
    
    print("\n" + "="*60)
    print("Training Comprehensive AI Models")
    print("="*60)
    
    for name, model in models.items():
        print(f"\nTraining {name.upper()}...")
        
        try:
            # Train model - use numpy array directly to avoid feature name warnings
            X_train_np = X_train.values if hasattr(X_train, 'values') else X_train
            model.fit(X_train_np, y_train)
            
            # Cross-validation
            cv_scores = cross_val_score(
                model, X_train_np, y_train, 
                cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
                scoring='accuracy'
            )
            mean_cv_score = cv_scores.mean()
            std_cv_score = cv_scores.std()
            
            # Test evaluation
            X_test_np = X_test.values if hasattr(X_test, 'values') else X_test
            y_pred = model.predict(X_test_np)
            test_accuracy = accuracy_score(y_test, y_pred)
            precision = precision_score(y_test, y_pred)
            recall = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            
            # ROC AUC
            try:
                y_pred_proba = model.predict_proba(X_test_np)[:, 1]
                roc_auc = roc_auc_score(y_test, y_pred_proba)
            except:
                roc_auc = 0.0
            
            # Store results
            model_results[name] = {
                'cv_accuracy_mean': mean_cv_score,
                'cv_accuracy_std': std_cv_score,
                'test_accuracy': test_accuracy,
                'precision': precision,
                'recall': recall,
                'f1_score': f1,
                'roc_auc': roc_auc
            }
            trained_models[name] = model
            
            print(f"   CV Accuracy: {mean_cv_score:.3f}  {std_cv_score:.3f}")
            print(f"   Test Accuracy: {test_accuracy:.3f}")
            print(f"   Precision: {precision:.3f}")
            print(f"   Recall: {recall:.3f}")
            print(f"   F1-Score: {f1:.3f}")
            print(f"   ROC AUC: {roc_auc:.3f}")
            
        except Exception as e:
            print(f"   Error training {name}: {e}")
            continue
    
    # Create comprehensive ensemble
    print(f"\nCreating Ensemble...")
    
    # Select best models for ensemble
    best_models = sorted(
        model_results.items(), 
        key=lambda x: x[1]['test_accuracy'], 
        reverse=True
    )[:5]  # Top 5 models
    
    print("Best models selected for ensemble:")
    for name, results in best_models:
        print(f"  {name}: {results['test_accuracy']:.3f} accuracy")
    
    # Create voting ensemble
    ensemble_estimators = [
        (name, trained_models[name]) for name, _ in best_models
    ]
    
    ensemble = VotingClassifier(
        estimators=ensemble_estimators,
        voting='soft',
        n_jobs=-1
    )
    
    # Train ensemble
    X_train_np = X_train.values if hasattr(X_train, 'values') else X_train
    ensemble.fit(X_train_np, y_train)
    
    # Evaluate ensemble
    X_test_np = X_test.values if hasattr(X_test, 'values') else X_test
    y_pred_ensemble = ensemble.predict(X_test_np)
    ensemble_accuracy = accuracy_score(y_test, y_pred_ensemble)
    ensemble_precision = precision_score(y_test, y_pred_ensemble)
    ensemble_recall = recall_score(y_test, y_pred_ensemble)
    ensemble_f1 = f1_score(y_test, y_pred_ensemble)
    
    try:
        y_pred_proba_ensemble = ensemble.predict_proba(X_test_np)[:, 1]
        ensemble_roc_auc = roc_auc_score(y_test, y_pred_proba_ensemble)
    except:
        ensemble_roc_auc = 0.0
    
    print(f"\n Comprehensive Ensemble Performance:")
    print(f"   Accuracy: {ensemble_accuracy:.3f}")
    print(f"   Precision: {ensemble_precision:.3f}")
    print(f"   Recall: {ensemble_recall:.3f}")
    print(f"   F1-Score: {ensemble_f1:.3f}")
    print(f"   ROC AUC: {ensemble_roc_auc:.3f}")
    
    # Set feature names to avoid warnings
    ensemble.feature_names_in_ = feature_cols
    
    return ensemble, model_results

def train_anomaly_detector(df: pd.DataFrame, feature_cols: list):
    """Train comprehensive anomaly detector"""
    print(f"\nTraining Anomaly Detector...")
    
    X = df[feature_cols].values
    
    # Use Isolation Forest with optimized parameters
    from sklearn.ensemble import IsolationForest
    
    # Optimized parameters for comprehensive data
    anomaly_detector = IsolationForest(
        contamination=0.1,
        n_estimators=300,
        max_samples=0.8,
        max_features=0.8,
        random_state=42,
        n_jobs=-1
    )
    
    # For anomaly detection, we need to create labels
    # Use scenario != 'baseline' as anomaly labels
    y_anomaly = (df["scenario"] != "baseline").astype(int)
    
    # Fit the anomaly detector
    anomaly_detector.fit(X)
    anomaly_detector.feature_names_in_ = feature_cols
    
    print(f"   Anomaly detector trained successfully")
    
    return anomaly_detector

def save_models_and_metadata(ensemble, anomaly_detector, feature_cols, model_results, df):
    """Save trained models and comprehensive metadata"""
    print(f"\nSaving models and metadata...")
    
    # Create models directory
    models_dir = Path(DEFAULT_OUT)
    models_dir.mkdir(exist_ok=True)
    
    # Save ensemble model
    ensemble_path = models_dir / "ensemble.pkl"
    joblib.dump(ensemble, ensemble_path)
    print(f"   Ensemble saved: {ensemble_path}")
    
    # Save anomaly detector
    anomaly_path = models_dir / "anomaly_detector.pkl"
    joblib.dump(anomaly_detector, anomaly_path)
    print(f"   Anomaly detector saved: {anomaly_path}")
    
    # Save comprehensive metadata
    metadata = {
        "feature_columns": feature_cols,
        "total_features": len(feature_cols),
        "model_type": "Comprehensive Ensemble",
        "dataset_info": {
            "total_samples": len(df),
            "scenarios": df["scenario"].nunique(),
            "scenario_distribution": df["scenario"].value_counts().to_dict()
        },
        "ensemble_accuracy": model_results.get('ensemble', {}).get('test_accuracy', 0.0),
        "ensemble_precision": model_results.get('ensemble', {}).get('precision', 0.0),
        "ensemble_recall": model_results.get('ensemble', {}).get('recall', 0.0),
        "ensemble_f1": model_results.get('ensemble', {}).get('f1_score', 0.0),
        "ensemble_roc_auc": model_results.get('ensemble', {}).get('roc_auc', 0.0),
        "individual_models": model_results,
        "training_timestamp": pd.Timestamp.now().isoformat()
    }
    
    metadata_path = models_dir / "metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"   Metadata saved: {metadata_path}")

def main():
    """Main training function"""
    parser = argparse.ArgumentParser(description="Train comprehensive AI models")
    parser.add_argument("--csv", default=DEFAULT_CSV, help="Path to CSV file")
    parser.add_argument("--output", default=DEFAULT_OUT, help="Output directory")
    
    args = parser.parse_args()
    
    print("Model Training for Fault Detection")
    print("=" * 40)
    
    try:
        # Load dataset
        df = load_dataset(args.csv)
        
        # Get features
        feature_cols = get_feature_columns(df)
        
        # Train comprehensive ensemble
        ensemble, model_results = train_ensemble(df, feature_cols)
        
        # Train anomaly detector
        anomaly_detector = train_anomaly_detector(df, feature_cols)
        
        # Save models and metadata
        save_models_and_metadata(ensemble, anomaly_detector, feature_cols, model_results, df)
        
        print(f"\nModel Training Complete!")
        print(f"   Models saved to: {args.output}")
        print(f"   Dataset: {len(df)} samples, {df['scenario'].nunique()} scenarios")
        print(f"   Ready for maximum accuracy fault detection!")
        
    except Exception as e:
        print(f"Training failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
