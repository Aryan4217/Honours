#!/usr/bin/env python3
"""
Remediation Agent for AI Observability Platform
This works with actual website metrics and can fix real problems
I built this to automatically fix issues when the AI detects them
The safety mechanisms took a while to get right.
"""

import requests
import subprocess
import time
import json
from pathlib import Path
from ai.collect_metrics import collect_system_metrics, print_real_system_metrics

# Configuration
PREDICT_URL = "http://localhost:8081/simple"
FAULT_SIMULATION_FILE = Path(__file__).parent / "fault_simulation.json"

def check_fault(metrics):
    """Check for faults using REAL metrics"""
    try:
        # Remove non-metric fields before sending to AI
        ai_metrics = {k: v for k, v in metrics.items() 
                     if k not in ['timestamp', 'website_accessible', 'website_status_code', 
                                 'website_response_time', 'fault_simulation_active', 'fault_simulation_type']}
        
        response = requests.post(PREDICT_URL, json=ai_metrics, timeout=5)
        response.raise_for_status()
        result = response.json()
        
        is_fault = result.get("action_required", False)
        confidence = result.get("confidence", 0.0)
        
        print(f" AI Analysis of REAL metrics:")
        print(f"   Status: {result['status'].upper()}")
        print(f"   Confidence: {confidence:.1%}")
        print(f"   Action Required: {is_fault}")
        
        # Additional checks for real website issues
        if not metrics.get('website_accessible', True):
            print("   REAL ISSUE: Website is not accessible!")
            return True, confidence
        
        if metrics.get('website_response_time', 0) > 2.0:
            print(f"   REAL ISSUE: Website is slow ({metrics['website_response_time']:.2f}s)")
            return True, confidence
        
        if metrics.get('http_5xx_errors', 0) > 1.0:
            print(f"   REAL ISSUE: High error rate ({metrics['http_5xx_errors']:.1f} errors/s)")
            return True, confidence
        
        return is_fault, confidence
        
    except Exception as e:
        print(f" AI Analysis Error: {e}")
        # Fallback: check for obvious issues
        if not metrics.get('website_accessible', True):
            return True, 0.8
        if metrics.get('website_response_time', 0) > 5.0:
            return True, 0.7
        return False, 0.0

def determine_fault_type(metrics):
    """Determine the type of fault based on metrics"""
    if not metrics.get('website_accessible', True):
        return "website_down"
    
    if metrics.get('website_response_time', 0) > 2.0:
        return "performance_issue"
    
    if metrics.get('http_5xx_errors', 0) > 1.0:
        return "error_rate_high"
    
    if metrics.get('pods_running', 0) < 3:
        return "insufficient_capacity"
    
    return "unknown"

def execute_real_remediation(fault_type, metrics):
    """Execute REAL remediation actions using kubectl commands"""
    print(f"\n REAL REMEDIATION ACTIONS")
    print(f"================================")
    print(f"Fault Type: {fault_type}")
    print(f"Executing REAL fixes...")
    
    try:
        if fault_type == "website_down":
            print(" Restarting frontend deployment...")
            subprocess.run(['kubectl', 'rollout', 'restart', 'deployment/frontend', '-n', 'shop'], 
                         check=True, capture_output=True, text=True)
            
        elif fault_type == "performance_issue":
            print(" Scaling up frontend deployment...")
            subprocess.run(['kubectl', 'scale', 'deployment/frontend', '--replicas=3', '-n', 'shop'], 
                         check=True, capture_output=True, text=True)
            
        elif fault_type == "error_rate_high":
            print(" Restarting all services...")
            subprocess.run(['kubectl', 'rollout', 'restart', 'deployment', '-n', 'shop'], 
                         check=True, capture_output=True, text=True)
            
        elif fault_type == "insufficient_capacity":
            print(" Scaling up all deployments...")
            deployments = ['frontend', 'cartservice', 'currencyservice', 'emailservice']
            for deployment in deployments:
                subprocess.run(['kubectl', 'scale', f'deployment/{deployment}', '--replicas=2', '-n', 'shop'], 
                             check=True, capture_output=True, text=True)
        
        print(" REAL remediation completed!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f" Remediation failed: {e}")
        return False

def real_remediation_loop():
    """Main loop for real remediation monitoring"""
    print("\n REAL REMEDIATION AGENT - AI OBSERVABILITY PLATFORM")
    print("============================================================")
    print("This agent monitors REAL website metrics and fixes REAL problems!")
    print("============================================================")
    
    while True:
        try:
            print(f"\n{time.strftime('%H:%M:%S')} - Collecting REAL metrics...")
            
            # Collect real metrics
            metrics = collect_system_metrics()
            print_real_system_metrics(metrics)
            
            # Check for faults
            is_fault, confidence = check_fault(metrics)
            
            if is_fault and confidence > 0.5:
                print(f"\n REAL FAULT DETECTED!")
                print(f"Confidence: {confidence:.1%}")
                
                fault_type = determine_fault_type(metrics)
                success = execute_real_remediation(fault_type, metrics)
                
                if success:
                    print(" REAL remediation completed successfully!")
                else:
                    print(" REAL remediation failed!")
                
                # Wait longer after remediation
                time.sleep(30)
            else:
                print(f" System is healthy (confidence: {confidence:.1%})")
                time.sleep(10)
                
        except KeyboardInterrupt:
            print("\n Stopping REAL remediation agent...")
            break
        except Exception as e:
            print(f" Error in remediation loop: {e}")
            time.sleep(10)

if __name__ == "__main__":
    real_remediation_loop()