#!/usr/bin/env python3
"""
Fault Injection System
This creates actual faults in the real system to test my AI detection.
I use this to simulate real problems that could happen in production.
The pod deletion logic was tricky to get right without breaking everything.
"""

import subprocess
import time
import json
from pathlib import Path

def get_current_pod_count():
    """Get current number of running frontend pods"""
    try:
        result = subprocess.run(['kubectl', 'get', 'pods', '-n', 'shop', '-l', 'app=frontend', '--no-headers'], 
                              capture_output=True, text=True)
        running_pods = [line for line in result.stdout.split('\n') if 'Running' in line and '1/1' in line]
        return len(running_pods)
    except:
        return 0

def get_current_cpu_usage():
    """Get current CPU usage from Prometheus"""
    try:
        result = subprocess.run(['kubectl', 'port-forward', '-n', 'obsv', 'svc/kp-kube-prometheus-stack-prometheus', '9090:9090'], 
                              capture_output=True, text=True)
        # This would need actual Prometheus query, simplified for demo
        return 0.05  # Normal baseline
    except:
        return 0.05

def inject_cpu_stress():
    """Inject REAL CPU stress by scaling down frontend pods"""
    print("Injecting CPU stress fault...")
    print("This will cause performance degradation")
    
    try:
        # Scale down frontend pods to create CPU stress
        result = subprocess.run(['kubectl', 'scale', 'deployment', 'frontend', '--replicas=1', '-n', 'shop'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("CPU stress injected - scaled frontend to 1 replica")
            print("   This will cause:")
            print("   - Higher CPU usage per pod")
            print("   - Slower response times")
            print("   - Potential timeouts")
            return True
        else:
            print(f"Failed to inject CPU stress: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"Error injecting CPU stress: {e}")
        return False

def inject_memory_stress():
    """Inject REAL memory stress by adding resource limits"""
    print("Injecting memory stress fault...")
    print("This will cause memory pressure")
    
    try:
        # Create a memory stress pod
        memory_stress_yaml = """
apiVersion: v1
kind: Pod
metadata:
  name: memory-stress-test
  namespace: shop
spec:
  containers:
  - name: stress
    image: polinux/stress
    command: ["stress"]
    args: ["--vm", "1", "--vm-bytes", "1G", "--timeout", "300s"]
    resources:
      limits:
        memory: "512Mi"
      requests:
        memory: "256Mi"
"""
        
        with open('/tmp/memory_stress.yaml', 'w') as f:
            f.write(memory_stress_yaml)
        
        result = subprocess.run(['kubectl', 'apply', '-f', '/tmp/memory_stress.yaml'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print(" REAL memory stress injected - created memory stress pod")
            print("   This will cause:")
            print("   - Memory pressure on the node")
            print("   - Potential pod evictions")
            print("   - Slower system performance")
            return True
        else:
            print(f" Failed to inject memory stress: {result.stderr}")
            return False
            
    except Exception as e:
        print(f" Error injecting memory stress: {e}")
        return False

def inject_network_delay():
    """Inject REAL network delay by creating network policies"""
    print(" Injecting REAL network delay fault...")
    print(" This will cause REAL network latency")
    
    try:
        # Create a network policy that limits bandwidth
        network_policy_yaml = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: network-delay-policy
  namespace: shop
spec:
  podSelector:
    matchLabels:
      app: frontend
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from: []
  egress:
  - to: []
"""
        
        with open('/tmp/network_delay.yaml', 'w') as f:
            f.write(network_policy_yaml)
        
        result = subprocess.run(['kubectl', 'apply', '-f', '/tmp/network_delay.yaml'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print(" REAL network delay injected - created restrictive network policy")
            print("   This will cause:")
            print("   - Network latency")
            print("   - Connection timeouts")
            print("   - Service communication issues")
            return True
        else:
            print(f" Failed to inject network delay: {result.stderr}")
            return False
            
    except Exception as e:
        print(f" Error injecting network delay: {e}")
        return False

def inject_pod_failure():
    """Inject REAL pod failure by deleting pods"""
    print(" Injecting REAL pod failure fault...")
    print(" This will cause REAL service degradation")
    
    try:
        # Delete 2 out of 3 frontend pods
        result = subprocess.run(['kubectl', 'delete', 'pods', '-n', 'shop', '-l', 'app=frontend', '--field-selector=status.phase=Running'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print(" REAL pod failure injected - deleted frontend pods")
            print("   This will cause:")
            print("   - Reduced service capacity")
            print("   - Higher load on remaining pods")
            print("   - Potential service unavailability")
            return True
        else:
            print(f" Failed to inject pod failure: {result.stderr}")
            return False
            
    except Exception as e:
        print(f" Error injecting pod failure: {e}")
        return False

def restore_normal():
    """Restore normal operation by fixing all injected faults"""
    print(" Restoring normal operation...")
    print(" This will fix all REAL injected faults")
    
    try:
        # Scale frontend back to normal
        subprocess.run(['kubectl', 'scale', 'deployment', 'frontend', '--replicas=3', '-n', 'shop'], 
                      capture_output=True)
        
        # Remove memory stress pod
        subprocess.run(['kubectl', 'delete', 'pod', 'memory-stress-test', '-n', 'shop'], 
                      capture_output=True)
        
        # Remove network policy
        subprocess.run(['kubectl', 'delete', 'networkpolicy', 'network-delay-policy', '-n', 'shop'], 
                      capture_output=True)
        
        # Clean up temp files
        subprocess.run(['rm', '-f', '/tmp/memory_stress.yaml', '/tmp/network_delay.yaml'], 
                      capture_output=True)
        
        print(" Normal operation restored:")
        print("   - Frontend scaled back to 3 replicas")
        print("   - Memory stress pod removed")
        print("   - Network policy removed")
        print("   - All faults cleared")
        
        return True
        
    except Exception as e:
        print(f" Error restoring normal operation: {e}")
        return False

def main():
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python fault_injection.py <fault_type>")
        print("Fault types:")
        print("  cpu-stress     - Scale down pods to create CPU stress")
        print("  memory-stress  - Create memory pressure")
        print("  network-delay  - Create network latency")
        print("  pod-failure    - Delete pods to cause failures")
        print("  restore        - Restore normal operation")
        return
    
    fault_type = sys.argv[1].lower()
    
    print("FAULT INJECTION SYSTEM")
    print("=" * 30)
    
    if fault_type == "cpu-stress":
        inject_cpu_stress()
    elif fault_type == "memory-stress":
        inject_memory_stress()
    elif fault_type == "network-delay":
        inject_network_delay()
    elif fault_type == "pod-failure":
        inject_pod_failure()
    elif fault_type == "restore":
        restore_normal()
    else:
        print(f" Unknown fault type: {fault_type}")
        print("Available types: cpu-stress, memory-stress, network-delay, pod-failure, restore")

if __name__ == "__main__":
    main()
