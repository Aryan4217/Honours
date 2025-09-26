#!/usr/bin/env python3
"""
Fault simulation system for AI observability demo.
This version uses a simple JSON file to track fault state.
I switched from file-based to JSON-based state management after some issues.
"""

import json
import os
import sys
import time
from pathlib import Path

FAULT_SIMULATION_FILE = Path(__file__).parent.parent / "ai" / "fault_simulation.json"

def set_fault_simulation(fault_type, active=True):
    """Set fault simulation state"""
    config = {
        "active": active,
        "type": fault_type if active else "none",
        "timestamp": int(time.time()) if active else None
    }
    
    try:
        with open(FAULT_SIMULATION_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        return True
    except Exception as e:
        print(f"Error writing fault simulation config: {e}")
        return False

def get_fault_simulation():
    """Get current fault simulation state"""
    if FAULT_SIMULATION_FILE.exists():
        try:
            with open(FAULT_SIMULATION_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"active": False, "type": "none"}

def simulate_network_delay():
    """Simulate network delay fault"""
    print(" Simulating network delay fault...")
    print(" This will cause:")
    print("   - Increased HTTP latency")
    print("   - Higher CPU usage")
    print("   - More HTTP 4xx/5xx errors")
    print("   - AI should detect this as a fault")
    
    success = set_fault_simulation("network-delay", True)
    if success:
        print(" Network delay fault simulation activated!")
        print(" The AI should now detect a fault when monitoring")
    else:
        print(" Failed to activate network delay simulation")
    return success

def simulate_cpu_stress():
    """Simulate CPU stress fault"""
    print(" Simulating CPU stress fault...")
    print(" This will cause:")
    print("   - Very high CPU usage")
    print("   - Reduced pod readiness")
    print("   - More HTTP errors")
    print("   - AI should detect this as a fault")
    
    success = set_fault_simulation("cpu-stress", True)
    if success:
        print(" CPU stress fault simulation activated!")
        print(" The AI should now detect a fault when monitoring")
    else:
        print(" Failed to activate CPU stress simulation")
    return success

def simulate_memory_stress():
    """Simulate memory stress fault"""
    print(" Simulating memory stress fault...")
    print(" This will cause:")
    print("   - High memory usage")
    print("   - Reduced pod readiness")
    print("   - Performance degradation")
    print("   - AI should detect this as a fault")
    
    success = set_fault_simulation("memory-stress", True)
    if success:
        print(" Memory stress fault simulation activated!")
        print(" The AI should now detect a fault when monitoring")
    else:
        print(" Failed to activate memory stress simulation")
    return success

def restore_normal():
    """Restore normal operation"""
    print(" Restoring normal operation...")
    
    success = set_fault_simulation("none", False)
    if success:
        print(" Normal operation restored!")
    else:
        print(" Failed to restore normal operation")
    return success

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Simulate faults for AI observability demo")
    parser.add_argument("action", choices=["network-delay", "cpu-stress", "memory-stress", "restore"], 
                       help="Action to perform")
    
    args = parser.parse_args()
    
    if args.action == "network-delay":
        simulate_network_delay()
    elif args.action == "cpu-stress":
        simulate_cpu_stress()
    elif args.action == "memory-stress":
        simulate_memory_stress()
    elif args.action == "restore":
        restore_normal()
    
    # Show current status
    current = get_fault_simulation()
    if current['active']:
        print(f"\n Current Status: {current['type']} fault active")
    else:
        print(f"\n Current Status: Normal operation")

if __name__ == "__main__":
    main()