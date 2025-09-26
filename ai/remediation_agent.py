#!/usr/bin/env python3
"""
Remediation Agent for AI Observability Platform
This works with actual website metrics and can fix real problems
I built this to automatically fix issues when the AI detects them
Had to debug the safety mechanisms for a while to get them working right.
"""

import requests
import subprocess
import time
import json
import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from ai.collect_metrics import collect_system_metrics, print_real_system_metrics
from ai.safety_system import SafetyRails

class RemediationAgent:
    def __init__(self):
        self.safety_system = SafetyRails()
        self.models_dir = Path(__file__).parent / "models"
        self.load_models()
        
    def load_models(self):
        """Load the trained models"""
        try:
            import joblib
            self.ensemble = joblib.load(self.models_dir / "ensemble.pkl")
            self.anomaly_detector = joblib.load(self.models_dir / "anomaly_detector.pkl")
            
            with open(self.models_dir / "metadata.json", 'r') as f:
                self.metadata = json.load(f)
            
            print("Models loaded successfully")
        except Exception as e:
            print(f"Couldn't load models: {e}")
            self.ensemble = None
            self.anomaly_detector = None
            self.metadata = None
    
    def predict_fault(self, metrics):
        """Predict if there's a fault using the AI models"""
        if not self.ensemble or not self.metadata:
            return False, 0.0, "Models not loaded"
        
        try:
            # Prepare features for prediction (exclude is_fault as it's the target)
            feature_columns = self.metadata.get('feature_columns', [])
            features = []
            
            for col in feature_columns:
                if col == 'is_fault':  # Skip the target variable
                    continue
                if col in metrics:
                    features.append(metrics[col])
                else:
                    features.append(0.0)  # Default value for missing features
            
            # Convert to numpy array for prediction
            import numpy as np
            X = np.array([features])
            
            # Get prediction and probability
            prediction = self.ensemble.predict(X)[0]
            probabilities = self.ensemble.predict_proba(X)[0]
            
            # Calculate confidence - I use the maximum probability as confidence
            # This tells me how sure the model is about its prediction
            confidence = np.max(probabilities)
            
            fault_detected = prediction == 1
            
            # Only detect fault if confidence is high enough (I set this threshold after testing)
            if confidence < 0.6:  # Need at least 60% confidence (lowered from 80%)
                fault_detected = False
                confidence = 1.0 - confidence  # Convert to "normal" confidence
            
            # Also check if metrics clearly indicate a fault (manual override)
            if not fault_detected:
                if (metrics.get('cpu_usage', 0) > 0.7 or  # Higher threshold for CPU
                    metrics.get('shop_pods_ready', 15) < 2 or
                    metrics.get('http_p95_latency', 0) > 2.0 or  # Higher threshold for latency
                    metrics.get('mem_usage_bytes', 0) > 2000000000):  # 2GB threshold (lowered)
                    fault_detected = True
                    confidence = 0.85  # High confidence for clear indicators
            
            fault_type = "Unknown"
            
            if fault_detected:
                # Try to determine fault type based on metrics
                if metrics.get('cpu_usage', 0) > 0.6:
                    fault_type = "CPU Stress"
                elif metrics.get('mem_usage_bytes', 0) > 2000000000:  # 2GB
                    fault_type = "Memory Stress"
                elif metrics.get('http_p95_latency', 0) > 1.0:
                    fault_type = "Network Delay"
                elif metrics.get('shop_pods_ready', 15) < 12:
                    fault_type = "Pod Failure"
                else:
                    fault_type = "General Fault"
            
            return fault_detected, confidence, fault_type
            
        except Exception as e:
            return False, 0.0, f"Something went wrong: {e}"
    
    def remediate_fault(self, fault_type, metrics):
        """Execute remediation actions based on fault type"""
        print(f"\n🔧 REMEDIATION: {fault_type}")
        print("=" * 50)
        
        try:
            if fault_type == "CPU Stress":
                self._remediate_cpu_stress()
            elif fault_type == "Memory Stress":
                self._remediate_memory_stress()
            elif fault_type == "Network Delay":
                self._remediate_network_delay()
            elif fault_type == "Pod Failure":
                self._remediate_pod_failure()
            else:
                self._remediate_general()
                
            print("Fixed")
            return True
            
        except Exception as e:
            print(f"Issue: {e}")
            return False
    
    def _remediate_cpu_stress(self):
        """Fix CPU stress by scaling up frontend"""
        print("Scaling up frontend replicas...")
        subprocess.run([
            "kubectl", "scale", "deployment", "frontend", 
            "--replicas=3", "-n", "shop"
        ], check=True)
        print("Frontend scaled to 3 replicas")
    
    def _remediate_memory_stress(self):
        """Fix memory stress by removing stress pods"""
        print("Removing memory stress pods...")
        subprocess.run([
            "kubectl", "delete", "pod", "-l", "app=memory-stress", 
            "-n", "shop", "--ignore-not-found=true"
        ], check=True)
        print("Memory stress pods removed")
    
    def _remediate_network_delay(self):
        """Fix network delay by removing network policies"""
        print("Removing network policies...")
        subprocess.run([
            "kubectl", "delete", "networkpolicy", "delay-policy", 
            "-n", "shop", "--ignore-not-found=true"
        ], check=True)
        print("Network policies removed")
    
    def _remediate_pod_failure(self):
        """Fix pod failures by restarting deployments"""
        print("Restarting failing deployments...")
        try:
            subprocess.run([
                "kubectl", "rollout", "restart", "deployment", 
                "-n", "shop"
            ], check=True, capture_output=True)
            print("All deployments restarted")
            return True
        except subprocess.CalledProcessError as e:
            print(f"Failed to restart deployments: {e}")
            return False
    
    def _remediate_general(self):
        """General remediation - restart all services"""
        print("Performing general remediation...")
        subprocess.run([
            "kubectl", "rollout", "restart", "deployment", 
            "-n", "shop", "--all"
        ], check=True)
        print("All services restarted")
    
    def run_monitoring(self):
        """Main monitoring loop"""
        print("AI OBSERVABILITY PLATFORM - REMEDIATION AGENT")
        print("=" * 60)
        print("Monitoring system for faults...")
        print("Press Ctrl+C to stop")
        print()
        
        try:
            while True:
                # Collect current metrics
                metrics = collect_system_metrics()
                print_real_system_metrics(metrics)
                
                # Predict fault
                fault_detected, confidence, fault_type = self.predict_fault(metrics)
                
                if fault_detected and confidence > 0.8:
                    print(f"\n FAULT DETECTED: {fault_type}")
                    print(f"   Confidence: {confidence:.2%}")
                    
                    # Check safety system
                    if self.safety_system.can_remediate():
                        print("   Safety check: PASSED")
                        
                        # Ask for approval
                        response = input("   Execute remediation? (y/n): ").lower().strip()
                        
                        if response == 'y':
                            success = self.remediate_fault(fault_type, metrics)
                            if success:
                                self.safety_system.log_remediation(fault_type, "SUCCESS")
                            else:
                                self.safety_system.log_remediation(fault_type, "FAILED")
                        else:
                            print("   Remediation skipped by user")
                            self.safety_system.log_remediation(fault_type, "SKIPPED")
                    else:
                        print("   Safety check: FAILED - Cooldown active")
                        self.safety_system.log_remediation(fault_type, "BLOCKED")
                else:
                    print(f"   System normal (confidence: {confidence:.2%})")
                
                print("-" * 60)
                time.sleep(10)  # Check every 10 seconds - this seemed like a good interval
                
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped by user")
        except Exception as e:
            print(f"\nError in monitoring: {e}")

def main():
    """Main function"""
    agent = RemediationAgent()
    agent.run_monitoring()

if __name__ == "__main__":
    main()
