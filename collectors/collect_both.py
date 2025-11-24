#!/usr/bin/env python3
"""
Collect Both Metrics - Prometheus + Kubernetes
Collects real-time metrics from both Prometheus and Kubernetes APIs
This was the main data collection script for training the AI models
"""

import requests
import subprocess
import json
import time
import csv
from datetime import datetime
from pathlib import Path

class MetricsCollector:
    def __init__(self):
        self.prometheus_url = "http://localhost:9090"
        self.kubernetes_namespace = "shop"
        self.output_file = "artifacts/observability/collected_metrics.csv"
        
    def collect_prometheus_metrics(self):
        """Collect metrics from Prometheus"""
        try:
            # Prometheus queries for key metrics
            queries = {
                'cpu_usage': 'rate(container_cpu_usage_seconds_total[5m])',
                'mem_usage_bytes': 'container_memory_usage_bytes',
                'http_requests_total': 'rate(http_requests_total[5m])',
                'http_5xx_errors': 'rate(http_requests_total{status=~"5.."}[5m])',
                'http_4xx_errors': 'rate(http_requests_total{status=~"4.."}[5m])',
                'http_p95_latency': 'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))',
                'http_p99_latency': 'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))',
                'http_avg_latency': 'rate(http_request_duration_seconds_sum[5m]) / rate(http_request_duration_seconds_count[5m])',
                'network_rx_bytes': 'rate(container_network_receive_bytes_total[5m])',
                'network_tx_bytes': 'rate(container_network_transmit_bytes_total[5m])',
                'pod_restart_count': 'kube_pod_container_status_restarts_total',
                'disk_io_read': 'rate(container_fs_reads_total[5m])',
                'disk_io_write': 'rate(container_fs_writes_total[5m])',
                'open_file_descriptors': 'container_fd_usage',
                'memory_working_set': 'container_memory_working_set_bytes',
                'cpu_throttle': 'rate(container_cpu_cfs_throttled_seconds_total[5m])'
            }
            
            metrics = {}
            for name, query in queries.items():
                try:
                    response = requests.get(f"{self.prometheus_url}/api/v1/query", 
                                          params={'query': query}, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        if data['status'] == 'success' and data['data']['result']:
                            # Get the first result value
                            value = float(data['data']['result'][0]['value'][1])
                            metrics[name] = value
                        else:
                            metrics[name] = 0.0
                    else:
                        metrics[name] = 0.0
                except Exception as e:
                    print(f"Error collecting {name}: {e}")
                    metrics[name] = 0.0
            
            return metrics
            
        except Exception as e:
            print(f"Error connecting to Prometheus: {e}")
            return {}
    
    def collect_kubernetes_metrics(self):
        """Collect metrics from Kubernetes API"""
        try:
            metrics = {}
            
            # Get pod count
            result = subprocess.run(['kubectl', 'get', 'pods', '-n', self.kubernetes_namespace, 
                                   '--no-headers'], capture_output=True, text=True)
            if result.returncode == 0:
                pod_lines = result.stdout.strip().split('\n')
                metrics['shop_pods_ready'] = len([line for line in pod_lines if 'Running' in line])
            else:
                metrics['shop_pods_ready'] = 0
            
            # Get traffic rate (simulated)
            metrics['traffic_rate'] = 15.0  # This would be from load testing
            
            return metrics
            
        except Exception as e:
            print(f"Error collecting Kubernetes metrics: {e}")
            return {}
    
    def collect_website_metrics(self):
        """Collect metrics from the website"""
        try:
            import time
            start_time = time.time()
            
            response = requests.get("http://localhost:8080", timeout=10)
            response_time = time.time() - start_time
            
            metrics = {
                'website_status_code': response.status_code,
                'website_response_time': response_time,
                'website_accessible': response.status_code == 200
            }
            
            return metrics
            
        except Exception as e:
            print(f"Error collecting website metrics: {e}")
            return {
                'website_status_code': 0,
                'website_response_time': 999.0,
                'website_accessible': False
            }
    
    def collect_all_metrics(self):
        """Collect all metrics from all sources"""
        print("Collecting metrics from all sources...")
        
        # Collect from all sources
        prometheus_metrics = self.collect_prometheus_metrics()
        k8s_metrics = self.collect_kubernetes_metrics()
        website_metrics = self.collect_website_metrics()
        
        # Combine all metrics
        all_metrics = {}
        all_metrics.update(prometheus_metrics)
        all_metrics.update(k8s_metrics)
        all_metrics.update(website_metrics)
        
        # Add timestamp
        all_metrics['timestamp'] = datetime.now().isoformat()
        
        # Add fault label (this would be determined by chaos engineering)
        all_metrics['is_fault'] = 0  # 0 = normal, 1 = fault
        
        return all_metrics
    
    def save_metrics(self, metrics):
        """Save metrics to CSV file"""
        output_path = Path(self.output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if file exists to determine if we need headers
        file_exists = output_path.exists()
        
        with open(output_path, 'a', newline='') as csvfile:
            fieldnames = list(metrics.keys())
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow(metrics)
    
    def run_collection(self, duration_minutes=30, interval_seconds=30):
        """Run continuous metrics collection"""
        print(f"Starting metrics collection for {duration_minutes} minutes...")
        print(f"Collecting every {interval_seconds} seconds")
        print(f"Output file: {self.output_file}")
        print()
        
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        
        sample_count = 0
        
        try:
            while time.time() < end_time:
                print(f"Sample {sample_count + 1}: Collecting metrics...")
                
                metrics = self.collect_all_metrics()
                self.save_metrics(metrics)
                
                sample_count += 1
                print(f"  Collected {len(metrics)} metrics")
                print(f"  Timestamp: {metrics['timestamp']}")
                print(f"  Pods ready: {metrics.get('shop_pods_ready', 0)}")
                print(f"  Website status: {metrics.get('website_status_code', 0)}")
                print()
                
                # Wait for next collection
                time.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            print("\nCollection stopped by user")
        
        print(f"\nCollection completed!")
        print(f"Total samples: {sample_count}")
        print(f"Output file: {self.output_file}")

def main():
    """Main function"""
    collector = MetricsCollector()
    
    print("Metrics Collection for AI Training")
    print("==================================")
    print("This script collects real-time metrics from:")
    print("  - Prometheus (system metrics)")
    print("  - Kubernetes API (pod status)")
    print("  - Website (response times)")
    print()
    
    # Run collection for 30 minutes, every 30 seconds
    collector.run_collection(duration_minutes=30, interval_seconds=30)

if __name__ == "__main__":
    main()



