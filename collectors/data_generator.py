#!/usr/bin/env python3
"""
Data Generator for AI Observability Platform
Generates realistic fault scenarios for AI model training
"""

import pandas as pd
import numpy as np
import random
from pathlib import Path
import json

# Realistic fault scenarios based on actual Prometheus data patterns
FAULT_SCENARIOS = {
    "baseline": {
        "description": "Normal operation",
        "samples": 800,
        "metrics": {
            "traffic_rate": (10, 20),
            "cpu_usage": (0.15, 0.35),
            "mem_usage_bytes": (1200000000, 1800000000),
            "shop_pods_ready": (14, 16),
            "http_requests_total": (8, 15),
            "http_5xx_errors": (0, 0.5),
            "http_4xx_errors": (1, 3),
            "http_p95_latency": (0.15, 0.25),
            "http_p99_latency": (0.4, 0.6),
            "http_avg_latency": (0.08, 0.12),
            "network_rx_bytes": (10000, 20000),
            "network_tx_bytes": (8000, 15000),
            "pod_restart_count": (0, 1),
            "disk_io_read": (500, 2000),
            "disk_io_write": (300, 1500),
            "open_file_descriptors": (100, 500),
            "memory_working_set": (1100000000, 1700000000),
            "cpu_throttle": (0, 0.01)
        }
    },
    "cpu_stress": {
        "description": "High CPU usage",
        "samples": 600,
        "metrics": {
            "traffic_rate": (5, 15),
            "cpu_usage": (0.65, 0.85),
            "mem_usage_bytes": (1500000000, 2200000000),
            "shop_pods_ready": (12, 15),
            "http_requests_total": (3, 8),
            "http_5xx_errors": (1, 4),
            "http_4xx_errors": (2, 6),
            "http_p95_latency": (0.4, 0.8),
            "http_p99_latency": (0.8, 1.5),
            "http_avg_latency": (0.2, 0.4),
            "network_rx_bytes": (5000, 12000),
            "network_tx_bytes": (4000, 10000),
            "pod_restart_count": (1, 3),
            "disk_io_read": (1000, 3000),
            "disk_io_write": (800, 2500),
            "open_file_descriptors": (200, 800),
            "memory_working_set": (1400000000, 2100000000),
            "cpu_throttle": (0.02, 0.05)
        }
    },
    "memory_stress": {
        "description": "High memory usage",
        "samples": 500,
        "metrics": {
            "traffic_rate": (8, 18),
            "cpu_usage": (0.25, 0.45),
            "mem_usage_bytes": (2500000000, 3500000000),
            "shop_pods_ready": (10, 14),
            "http_requests_total": (5, 12),
            "http_5xx_errors": (0.5, 2),
            "http_4xx_errors": (2, 5),
            "http_p95_latency": (0.3, 0.6),
            "http_p99_latency": (0.6, 1.2),
            "http_avg_latency": (0.15, 0.3),
            "network_rx_bytes": (8000, 18000),
            "network_tx_bytes": (6000, 14000),
            "pod_restart_count": (2, 5),
            "disk_io_read": (800, 2500),
            "disk_io_write": (600, 2000),
            "open_file_descriptors": (300, 700),
            "memory_working_set": (2400000000, 3400000000),
            "cpu_throttle": (0.01, 0.03)
        }
    },
    "network_delay": {
        "description": "Network latency issues",
        "samples": 400,
        "metrics": {
            "traffic_rate": (12, 25),
            "cpu_usage": (0.2, 0.4),
            "mem_usage_bytes": (1300000000, 1900000000),
            "shop_pods_ready": (13, 16),
            "http_requests_total": (10, 20),
            "http_5xx_errors": (1, 3),
            "http_4xx_errors": (3, 7),
            "http_p95_latency": (0.8, 1.5),
            "http_p99_latency": (1.5, 3.0),
            "http_avg_latency": (0.4, 0.8),
            "network_rx_bytes": (15000, 30000),
            "network_tx_bytes": (12000, 25000),
            "pod_restart_count": (0, 2),
            "disk_io_read": (600, 1800),
            "disk_io_write": (400, 1200),
            "open_file_descriptors": (150, 600),
            "memory_working_set": (1200000000, 1800000000),
            "cpu_throttle": (0, 0.02)
        }
    },
    "pod_failures": {
        "description": "Pod restart issues",
        "samples": 350,
        "metrics": {
            "traffic_rate": (6, 16),
            "cpu_usage": (0.3, 0.5),
            "mem_usage_bytes": (1400000000, 2000000000),
            "shop_pods_ready": (8, 13),
            "http_requests_total": (4, 10),
            "http_5xx_errors": (2, 6),
            "http_4xx_errors": (2, 5),
            "http_p95_latency": (0.5, 1.0),
            "http_p99_latency": (1.0, 2.0),
            "http_avg_latency": (0.25, 0.5),
            "network_rx_bytes": (7000, 15000),
            "network_tx_bytes": (5000, 12000),
            "pod_restart_count": (5, 15),
            "disk_io_read": (1000, 2500),
            "disk_io_write": (700, 2000),
            "open_file_descriptors": (200, 700),
            "memory_working_set": (1300000000, 1900000000),
            "cpu_throttle": (0.01, 0.04)
        }
    },
    "high_load": {
        "description": "Traffic overload",
        "samples": 400,
        "metrics": {
            "traffic_rate": (25, 40),
            "cpu_usage": (0.4, 0.7),
            "mem_usage_bytes": (1800000000, 2800000000),
            "shop_pods_ready": (15, 16),
            "http_requests_total": (20, 35),
            "http_5xx_errors": (3, 8),
            "http_4xx_errors": (5, 12),
            "http_p95_latency": (0.6, 1.2),
            "http_p99_latency": (1.2, 2.5),
            "http_avg_latency": (0.3, 0.6),
            "network_rx_bytes": (25000, 45000),
            "network_tx_bytes": (20000, 40000),
            "pod_restart_count": (1, 4),
            "disk_io_read": (1500, 3500),
            "disk_io_write": (1000, 3000),
            "open_file_descriptors": (400, 1000),
            "memory_working_set": (1700000000, 2700000000),
            "cpu_throttle": (0.02, 0.06)
        }
    }
}

def generate_sample(scenario_name, scenario_config):
    """Generate a realistic sample for a given scenario"""
    sample = {"scenario": scenario_name}
    
    metrics_config = scenario_config["metrics"]
    
    for metric, (min_val, max_val) in metrics_config.items():
        if metric in ["mem_usage_bytes", "memory_working_set"]:
            value = int(random.uniform(min_val, max_val))
        elif metric in ["shop_pods_ready", "pod_restart_count", "open_file_descriptors"]:
            value = int(random.uniform(min_val, max_val))
        else:
            value = round(random.uniform(min_val, max_val), 6)
        
        sample[metric] = value
    
    return sample

def add_correlations(samples):
    """Add realistic correlations between metrics"""
    for sample in samples:
        if sample['cpu_usage'] > 0.6:
            sample['mem_usage_bytes'] = int(sample['mem_usage_bytes'] * 1.1)
            sample['http_avg_latency'] *= 1.2
        
        if sample['mem_usage_bytes'] > 2000000000:
            sample['pod_restart_count'] = max(sample['pod_restart_count'], 1)
        
        if sample['pod_restart_count'] > 5:
            sample['http_5xx_errors'] *= 1.5
            sample['http_4xx_errors'] *= 1.2
        
        if sample['traffic_rate'] > 30:
            sample['http_p95_latency'] *= 1.3
            sample['http_p99_latency'] *= 1.3
            sample['http_avg_latency'] *= 1.2
    
    return samples

def generate_dataset():
    """Generate comprehensive dataset for AI training"""
    print(" Generating Dataset for AI Observability Platform")
    print("=" * 55)
    
    all_samples = []
    
    for scenario_name, scenario_config in FAULT_SCENARIOS.items():
        samples_needed = scenario_config["samples"]
        print(f" Generating {samples_needed} samples for: {scenario_name}")
        
        scenario_samples = []
        for i in range(samples_needed):
            sample = generate_sample(scenario_name, scenario_config)
            scenario_samples.append(sample)
        
        all_samples.extend(scenario_samples)
        print(f"    Generated {len(scenario_samples)} samples")
    
    all_samples = add_correlations(all_samples)
    random.shuffle(all_samples)
    
    output_dir = Path("artifacts/observability")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "observability_clean.csv"
    df = pd.DataFrame(all_samples)
    df.to_csv(output_file, index=False)
    
    print(f"\n Dataset Generated!")
    print(f"   Total samples: {len(all_samples)}")
    print(f"   Features: {len(df.columns)}")
    print(f"   Output file: {output_file}")
    
    scenario_counts = df['scenario'].value_counts()
    for scenario, count in scenario_counts.items():
        percentage = (count / len(df)) * 100
        print(f"   {scenario}: {count} samples ({percentage:.1f}%)")
    
    return output_file

if __name__ == "__main__":
    generate_dataset()
