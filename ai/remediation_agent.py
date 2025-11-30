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
        
    def _ensure_frontend_port_forward(self) -> bool:
        """Ensure localhost:8080 is reachable by repairing port-forward if needed."""
        try:
            # Quick probe
            requests.get("http://localhost:8080", timeout=3)
            print("Frontend reachable at http://localhost:8080")
            return True
        except Exception:
            pass

        print("Frontend not reachable, repairing port-forward...")
        try:
            # Kill any existing forwards to 8080
            subprocess.run(["pkill", "-f", "kubectl port-forward.*8080:8080"], check=False, capture_output=True)
        except Exception:
            pass

        # Try service/frontend first
        try:
            subprocess.Popen([
                "kubectl", "port-forward", "-n", "shop", "svc/frontend", "8080:8080"
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            requests.get("http://localhost:8080", timeout=3)
            print("Port-forward restored to svc/frontend on 8080")
            return True
        except Exception:
            pass

        # Fallback to frontend-external 80
        try:
            subprocess.run(["pkill", "-f", "kubectl port-forward.*8080:80"], check=False, capture_output=True)
        except Exception:
            pass
        try:
            subprocess.Popen([
                "kubectl", "port-forward", "-n", "shop", "svc/frontend-external", "8080:80"
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            requests.get("http://localhost:8080", timeout=3)
            print("Port-forward restored to svc/frontend-external on 8080")
            return True
        except Exception:
            print("Failed to restore port-forward; website may remain inaccessible")
            return False
        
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
            if confidence < 0.7:  # Need at least 70% confidence (raised from 60%)
                fault_detected = False
                confidence = 1.0 - confidence  # Convert to "normal" confidence
            
            # Also check if metrics clearly indicate a fault (manual override)
            # Prefer classifying Pod Failure when pod count is low
            website_rt = metrics.get('website_response_time', metrics.get('http_avg_latency', 0.0))
            website_ok = metrics.get('website_accessible', True)
            pods_ready = metrics.get('shop_pods_ready', 99)
            pods_low = pods_ready < 2
            high_cpu = metrics.get('cpu_usage', 0.0) > 0.85
            high_mem = metrics.get('mem_usage_bytes', 0) > 2_000_000_000
            severe_latency = website_rt > 2.0 or metrics.get('http_p95_latency', 0.0) > 3.0
            site_down = not website_ok
            http_5xx = metrics.get('http_5xx_errors', 0.0) > 0.0
            pod_failure_symptom = pods_low and (site_down or website_rt > 1.0 or http_5xx)

            if not fault_detected:
                # If pods are healthy (>=3) but site appears down/slow, likely local connectivity; handle separately
                if pods_ready >= 3 and (site_down or severe_latency):
                    # Flag as connectivity to trigger lightweight remediation rather than full network delay
                    fault_detected = True
                    confidence = max(confidence, 0.9)
                    fault_type = "Connectivity"
                elif pod_failure_symptom or site_down or severe_latency or high_cpu or high_mem:
                    fault_detected = True
                    confidence = max(confidence, 0.9 if (pod_failure_symptom or site_down or severe_latency) else 0.85)
            
            fault_type = "Unknown"
            
            if fault_detected:
                # Determine fault type with precedence: connectivity > cpu > memory > pod failure > network delay
                # Check CPU/Memory first since they're more specific fault types
                if fault_type == "Connectivity" or (pods_ready >= 3 and (site_down or severe_latency)):
                    fault_type = "Connectivity"
                elif metrics.get('cpu_usage', 0.0) > 0.6:  # Lower threshold to catch CPU stress
                    fault_type = "CPU Stress"
                elif metrics.get('mem_usage_bytes', 0) > 2_000_000_000:
                    fault_type = "Memory Stress"
                elif pod_failure_symptom:
                    fault_type = "Pod Failure"
                elif site_down or (website_rt > 1.5 or metrics.get('http_p95_latency', 0.0) > 2.5):
                    fault_type = "Network Delay"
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
            if fault_type == "Connectivity":
                print("Repairing local connectivity (port-forward)...")
                ok = self._ensure_frontend_port_forward()
                if not ok:
                    raise RuntimeError("Failed to restore port-forward")
                print("Connectivity repaired")
                return True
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
        # Correct policy name created by injector is 'network-delay-policy'
        subprocess.run([
            "kubectl", "delete", "networkpolicy", "network-delay-policy",
            "-n", "shop", "--ignore-not-found=true"
        ], check=True)
        # As a fallback, remove any leftover temp-applied policy file if present
        subprocess.run([
            "kubectl", "delete", "-f", "/tmp/network_delay.yaml",
            "--ignore-not-found=true"
        ], check=False)
        print("Network policies removed")
        # Repair connectivity if needed
        self._ensure_frontend_port_forward()
    
    def _remediate_pod_failure(self):
        """Fix pod failures by ensuring sufficient replicas and waiting for readiness"""
        print("Healing pod failures: scaling frontend and waiting for readiness...")
        try:
            # Ensure at least 3 replicas for frontend
            subprocess.run([
                "kubectl", "scale", "deployment", "frontend",
                "--replicas=3", "-n", "shop"
            ], check=True)

            # Wait for rollout to complete
            subprocess.run([
                "kubectl", "rollout", "status", "deployment/frontend",
                "-n", "shop", "--timeout=90s"
            ], check=True)

            print("Frontend scaled and ready")
            # Repair connectivity if needed
            self._ensure_frontend_port_forward()
            return True
        except subprocess.CalledProcessError as e:
            print(f"Failed to heal pod failures: {e}")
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
                    
                    # Map fault type to action type label for safety logs
                    action_type = {
                        "CPU Stress": "scale_up_frontend",
                        "Memory Stress": "clear_memory_stress",
                        "Network Delay": "remove_network_policy",
                        "Pod Failure": "restart_deployments",
                        "Connectivity": "repair_connectivity",
                    }.get(fault_type, "general_remediation")

                    # Adapt metrics for SafetyRails expectations
                    safety_metrics = dict(metrics)
                    safety_metrics['response_time'] = metrics.get('website_response_time', metrics.get('http_avg_latency', 0.0))
                    safety_metrics['website_accessible'] = metrics.get('website_accessible', True)

                    # Run safety checks (rate-limit, cooldown, two-key turn)
                    should_proceed, reason, _slo_status = self.safety_system.should_proceed_with_remediation(
                        ai_prediction=True,
                        confidence=confidence,
                        metrics=safety_metrics,
                        action_type=action_type,
                    )

                    if should_proceed:
                        print("   Safety check: PASSED")

                        # Ask for approval
                        response = input("   Execute remediation? (y/n): ").lower().strip()

                        # Prepare audit action record
                        from ai.safety_system import RemediationAction
                        from datetime import datetime

                        executed = False
                        result_msg = "User declined remediation"

                        if response == 'y':
                            success = self.remediate_fault(fault_type, metrics)
                            executed = True
                            result_msg = "Remediation executed successfully" if success else "Remediation execution failed"
                        else:
                            print("   Remediation skipped by user")

                        # Refresh SLO status snapshot for logging
                        _, slo_status = self.safety_system.check_slo_breach(safety_metrics)

                        action = RemediationAction(
                            timestamp=datetime.now().isoformat(),
                            action_type=action_type,
                            confidence=confidence,
                            metrics_snapshot=safety_metrics.copy(),
                            user_approved=(response == 'y'),
                            executed=executed,
                            result=result_msg,
                            cooldown_until=None,
                        )

                        self.safety_system.log_remediation_decision(action, slo_status)
                    else:
                        print(f"   Safety check: FAILED - {reason}")
                        # Log the blocked attempt
                        from ai.safety_system import RemediationAction
                        from datetime import datetime
                        _, slo_status = self.safety_system.check_slo_breach(safety_metrics)
                        action = RemediationAction(
                            timestamp=datetime.now().isoformat(),
                            action_type=action_type,
                            confidence=confidence,
                            metrics_snapshot=safety_metrics.copy(),
                            user_approved=False,
                            executed=False,
                            result=f"Blocked by safety: {reason}",
                            cooldown_until=None,
                        )
                        self.safety_system.log_remediation_decision(action, slo_status)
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
