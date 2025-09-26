#!/usr/bin/env python3
"""
Enhanced Data Generator - Adds More Training Data to Existing Dataset
This script generates additional realistic data to improve AI model performance.
"""

import pandas as pd
import numpy as np
import random
from pathlib import Path

def generate_enhanced_dataset():
    """Generate additional training data to append to existing dataset."""
    
    print(" Generating Additional Training Data for Enhanced AI Performance")
    print("=" * 70)
    
    # Load existing dataset
    existing_file = Path("artifacts/observability/observability_clean.csv")
    if existing_file.exists():
        df_existing = pd.read_csv(existing_file)
        print(f" Loaded existing dataset: {len(df_existing)} samples")
    else:
        print("  No existing dataset found, creating new one")
        df_existing = pd.DataFrame()
    
    # Set random seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    # Enhanced scenarios with more realistic variations
    scenarios = {
        'baseline': {
            'samples': 500,
            'description': 'Normal system operation with realistic variations',
            'cpu_range': (0.01, 0.15),
            'memory_range': (50000000, 100000000),
            'pods_range': (14, 16),
            'errors_5xx': (0.0, 0.2),
            'errors_4xx': (0.5, 1.5),
            'latency_p95': (0.1, 0.3),
            'latency_p99': (0.2, 0.5),
            'latency_avg': (0.05, 0.2)
        },
        'cpu_stress': {
            'samples': 400,
            'description': 'High CPU usage scenarios',
            'cpu_range': (0.75, 0.95),
            'memory_range': (70000000, 120000000),
            'pods_range': (10, 13),
            'errors_5xx': (3.0, 8.0),
            'errors_4xx': (2.0, 5.0),
            'latency_p95': (4.0, 8.0),
            'latency_p99': (6.0, 12.0),
            'latency_avg': (2.0, 5.0)
        },
        'memory_stress': {
            'samples': 350,
            'description': 'High memory usage scenarios',
            'cpu_range': (0.6, 0.8),
            'memory_range': (2000000000, 3000000000),
            'pods_range': (8, 12),
            'errors_5xx': (2.0, 6.0),
            'errors_4xx': (1.5, 4.0),
            'latency_p95': (3.0, 6.0),
            'latency_p99': (5.0, 10.0),
            'latency_avg': (2.0, 4.0)
        },
        'network_delay': {
            'samples': 300,
            'description': 'Network latency issues',
            'cpu_range': (0.4, 0.7),
            'memory_range': (60000000, 90000000),
            'pods_range': (12, 14),
            'errors_5xx': (2.0, 5.0),
            'errors_4xx': (2.0, 4.0),
            'latency_p95': (3.0, 7.0),
            'latency_p99': (5.0, 10.0),
            'latency_avg': (2.0, 4.0)
        },
        'pod_failures': {
            'samples': 250,
            'description': 'Pod restart and failure scenarios',
            'cpu_range': (0.3, 0.6),
            'memory_range': (50000000, 80000000),
            'pods_range': (8, 12),
            'errors_5xx': (1.0, 4.0),
            'errors_4xx': (1.0, 3.0),
            'latency_p95': (1.0, 3.0),
            'latency_p99': (2.0, 5.0),
            'latency_avg': (0.5, 2.0)
        },
        'high_load': {
            'samples': 300,
            'description': 'High traffic load scenarios',
            'cpu_range': (0.5, 0.8),
            'memory_range': (80000000, 150000000),
            'pods_range': (13, 15),
            'errors_5xx': (1.0, 3.0),
            'errors_4xx': (1.5, 3.5),
            'latency_p95': (1.0, 3.0),
            'latency_p99': (2.0, 4.0),
            'latency_avg': (0.5, 1.5)
        }
    }
    
    all_data = []
    
    for scenario_name, config in scenarios.items():
        print(f"\n Generating {config['samples']} samples for: {scenario_name}")
        print(f"   {config['description']}")
        
        for i in range(config['samples']):
            # Generate realistic data with correlations
            data = {}
            
            # Traffic rate (consistent across scenarios)
            data['traffic_rate'] = random.uniform(10.0, 20.0)
            
            # CPU usage with scenario-specific ranges
            data['cpu_usage'] = random.uniform(*config['cpu_range'])
            
            # Memory usage with realistic variations
            data['mem_usage_bytes'] = random.uniform(*config['memory_range'])
            
            # Pod readiness (affected by faults)
            data['shop_pods_ready'] = random.uniform(*config['pods_range'])
            
            # HTTP requests (traffic dependent)
            data['http_requests_total'] = data['traffic_rate'] * random.uniform(0.8, 1.2)
            
            # Error rates (higher during faults)
            data['http_5xx_errors'] = random.uniform(*config['errors_5xx'])
            data['http_4xx_errors'] = random.uniform(*config['errors_4xx'])
            
            # Latency metrics (correlated with CPU and errors)
            data['http_p95_latency'] = random.uniform(*config['latency_p95'])
            data['http_p99_latency'] = random.uniform(*config['latency_p99'])
            data['http_avg_latency'] = random.uniform(*config['latency_avg'])
            
            # Network metrics
            data['network_rx_bytes'] = random.uniform(10000.0, 20000.0)
            data['network_tx_bytes'] = random.uniform(8000.0, 18000.0)
            
            # Pod restart count (higher during failures)
            if scenario_name in ['pod_failures', 'cpu_stress', 'memory_stress']:
                data['pod_restart_count'] = random.uniform(1.0, 5.0)
            else:
                data['pod_restart_count'] = random.uniform(0.0, 1.0)
            
            # Disk I/O
            data['disk_io_read'] = random.uniform(80.0, 200.0)
            data['disk_io_write'] = random.uniform(100.0, 250.0)
            
            # File descriptors
            data['open_file_descriptors'] = random.uniform(40.0, 80.0)
            
            # Memory working set (correlated with memory usage)
            data['memory_working_set'] = data['mem_usage_bytes'] * random.uniform(0.8, 1.2)
            
            # CPU throttle (higher during stress)
            if scenario_name in ['cpu_stress', 'high_load']:
                data['cpu_throttle'] = random.uniform(0.1, 0.5)
            else:
                data['cpu_throttle'] = random.uniform(0.0, 0.1)
            
            # Binary classification: 0 for baseline, 1 for faults
            data['action_required'] = 0 if scenario_name == 'baseline' else 1
            
            all_data.append(data)
        
        print(f"    Generated {config['samples']} samples")
    
    # Create DataFrame
    df_new = pd.DataFrame(all_data)
    
    # Combine with existing data
    if not df_existing.empty:
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        print(f"\n Combined dataset: {len(df_existing)} + {len(df_new)} = {len(df_combined)} samples")
    else:
        df_combined = df_new
        print(f"\n New dataset: {len(df_combined)} samples")
    
    # Save enhanced dataset
    output_file = Path("artifacts/observability/observability_enhanced.csv")
    df_combined.to_csv(output_file, index=False)
    
    # Save summary
    summary = {
        'total_samples': len(df_combined),
        'scenarios': {name: len(df_combined[df_combined['action_required'] == (0 if name == 'baseline' else 1)]) 
                     for name in scenarios.keys()},
        'features': list(df_combined.columns),
        'normal_samples': len(df_combined[df_combined['action_required'] == 0]),
        'fault_samples': len(df_combined[df_combined['action_required'] == 1])
    }
    
    summary_file = Path("artifacts/observability/enhanced_dataset_summary.json")
    import json
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n Enhanced Dataset Generated!")
    print(f"   Total samples: {len(df_combined)}")
    print(f"   Features: {len(df_combined.columns)}")
    print(f"   Output file: {output_file}")
    print(f"   Normal samples: {summary['normal_samples']}")
    print(f"   Fault samples: {summary['fault_samples']}")
    print(f"   Summary saved: {summary_file}")
    
    return df_combined

if __name__ == "__main__":
    generate_enhanced_dataset()
