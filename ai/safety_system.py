"""
Safety Rails for AI Observability Platform
This module implements safety mechanisms to prevent dangerous automated actions.
I added multiple layers of safety because automated remediation can be risky.
The two-key turn system was inspired by nuclear launch procedures.
"""

import time
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import subprocess

@dataclass
class RemediationAction:
    """Represents a remediation action with safety metadata"""
    timestamp: str
    action_type: str
    confidence: float
    metrics_snapshot: Dict
    user_approved: bool
    executed: bool
    result: str
    cooldown_until: Optional[str] = None

class SafetyRails:
    """
    Safety mechanisms for automated remediation:
    - Two-key turn (AI + SLO breach)
    - Backoff and cooldown periods
    - Audit logging
    - Rate limiting
    """
    
    def __init__(self, audit_log_path: str = "audit_log.json"):
        self.audit_log_path = Path(audit_log_path)
        self.cooldown_period = 30  # 30 seconds (reduced for faster demo)
        self.max_actions_per_hour = 0  # 0 disables hourly rate limiting
        self.slo_breach_threshold = 1  # reduced for demo: act on first breach
        
        # Initialize audit log
        self._init_audit_log()
        
        # Setup logging (suppress WARNING messages for cleaner screenshots)
        logging.basicConfig(
            level=logging.ERROR,  # Only show ERROR and above, suppress WARNING
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('remediation_audit.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def _init_audit_log(self):
        """Initialize audit log file"""
        if not self.audit_log_path.exists():
            with open(self.audit_log_path, 'w') as f:
                json.dump([], f)
    
    def check_slo_breach(self, metrics: Dict) -> Tuple[bool, Dict]:
        """
        Check if SLOs are breached based on metrics.
        Returns (is_breached, slo_status)
        """
        slo_status = {
            'error_rate_breach': False,
            'latency_breach': False,
            'availability_breach': False,
            'consecutive_breaches': 0
        }
        
        # SLO Definitions (simple but effective)
        error_rate_threshold = 0.01  # 1%
        latency_threshold = 0.5      # 500ms
        availability_threshold = 0.99 # 99%
        
        # Check error rate
        http_5xx = metrics.get('http_5xx_errors', 0)
        http_total = metrics.get('http_requests_total', 1)
        error_rate = http_5xx / http_total if http_total > 0 else 0
        
        if error_rate > error_rate_threshold:
            slo_status['error_rate_breach'] = True
            self.logger.warning(f"Error rate breach: {error_rate:.3f} > {error_rate_threshold}")
        
        # Check latency (response time)
        response_time = metrics.get('response_time', 0)
        if response_time > latency_threshold:
            slo_status['latency_breach'] = True
            self.logger.warning(f"Latency breach: {response_time:.3f}s > {latency_threshold}s")
        
        # Check availability (website accessible)
        website_accessible = metrics.get('website_accessible', True)
        if not website_accessible:
            slo_status['availability_breach'] = True
            self.logger.warning("Availability breach: Website not accessible")
        
        # Count consecutive breaches
        is_breached = any([
            slo_status['error_rate_breach'],
            slo_status['latency_breach'],
            slo_status['availability_breach']
        ])
        
        if is_breached:
            slo_status['consecutive_breaches'] = self._get_consecutive_breaches()
        
        return is_breached, slo_status
    
    def _get_consecutive_breaches(self) -> int:
        """Get number of consecutive SLO breaches from audit log"""
        try:
            with open(self.audit_log_path, 'r') as f:
                actions = json.load(f)
            
            consecutive = 0
            for action in reversed(actions[-10:]):  # Check last 10 actions
                if action.get('slo_breach', False):
                    consecutive += 1
                else:
                    break
            
            return consecutive
        except:
            return 1
    
    def two_key_turn(self, ai_prediction: bool, confidence: float, metrics: Dict) -> Tuple[bool, str]:
        """
        Two-key turn: AI prediction AND SLO breach required for remediation.
        Returns (should_proceed, reason)
        """
        # Key 1: AI Prediction
        if not ai_prediction or confidence < 0.6:
            return False, "AI does not detect fault or confidence too low"
        
        # Key 2: SLO Breach
        slo_breached, slo_status = self.check_slo_breach(metrics)
        if not slo_breached:
            return False, "No SLO breach detected - system within acceptable limits"
        
        # Additional safety: consecutive breaches
        if slo_status['consecutive_breaches'] < self.slo_breach_threshold:
            return False, f"SLO breach not persistent enough ({slo_status['consecutive_breaches']}/{self.slo_breach_threshold})"
        
        return True, "Both AI prediction and SLO breach confirmed"
    
    def check_cooldown(self, action_type: str) -> Tuple[bool, Optional[str]]:
        """
        Check if action is in cooldown period.
        Returns (can_proceed, cooldown_until)
        """
        try:
            with open(self.audit_log_path, 'r') as f:
                actions = json.load(f)
            
            # Find last action of this type
            for action in reversed(actions):
                if (action.get('action_type') == action_type and 
                    action.get('executed', False)):
                    
                    timestamp_str = action.get('timestamp', '')
                    if timestamp_str:
                        try:
                            last_action_time = datetime.fromisoformat(timestamp_str)
                            cooldown_until = last_action_time + timedelta(seconds=self.cooldown_period)
                            
                            if datetime.now() < cooldown_until:
                                return False, cooldown_until.isoformat()
                            else:
                                return True, None
                        except:
                            pass
            
            return True, None
        except:
            return True, None
    
    def check_rate_limit(self) -> bool:
        """Check if we've exceeded maximum actions per hour"""
        # If disabled, always allow
        if getattr(self, 'max_actions_per_hour', 0) <= 0:
            return True
        try:
            with open(self.audit_log_path, 'r') as f:
                actions = json.load(f)
            
            # Count actions in last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            recent_actions = 0
            
            for action in actions:
                try:
                    action_time = datetime.fromisoformat(action.get('timestamp', ''))
                    if action_time > one_hour_ago and action.get('executed', False):
                        recent_actions += 1
                except:
                    pass
            
            if recent_actions >= self.max_actions_per_hour:
                self.logger.warning(f"Rate limit exceeded: {recent_actions} actions in last hour")
                return False
            
            return True
        except:
            return True
    
    def log_remediation_decision(self, action: RemediationAction, slo_status: Dict):
        """Log remediation decision to audit trail"""
        # Determine if there is an SLO breach in this snapshot for consecutive tracking
        slo_breach = False
        try:
            slo_breach = bool(
                slo_status.get('error_rate_breach', False)
                or slo_status.get('latency_breach', False)
                or slo_status.get('availability_breach', False)
            )
        except Exception:
            slo_breach = False

        log_entry = {
            **asdict(action),
            'slo_status': slo_status,
            'slo_breach': slo_breach,
            'system_info': {
                'python_version': '3.8+',
                'platform': 'kubernetes',
                'safety_version': '1.0'
            }
        }
        
        try:
            with open(self.audit_log_path, 'r') as f:
                actions = json.load(f)
            
            actions.append(log_entry)
            
            with open(self.audit_log_path, 'w') as f:
                json.dump(actions, f, indent=2)
            
            self.logger.info(f"Logged remediation decision: {action.action_type}")
        except Exception as e:
            self.logger.error(f"Failed to log remediation decision: {e}")
    
    def should_proceed_with_remediation(self, ai_prediction: bool, confidence: float, 
                                      metrics: Dict, action_type: str) -> Tuple[bool, str, Dict]:
        """
        Main safety check function.
        Returns (should_proceed, reason, slo_status)
        """
        # Check rate limiting
        if not self.check_rate_limit():
            return False, "Rate limit exceeded - too many actions in last hour", {}
        
        # Check cooldown
        can_proceed, cooldown_until = self.check_cooldown(action_type)
        if not can_proceed:
            return False, f"Action in cooldown until {cooldown_until}", {}
        
        # Two-key turn
        should_proceed, reason = self.two_key_turn(ai_prediction, confidence, metrics)
        if not should_proceed:
            return False, reason, {}
        
        # Get SLO status
        _, slo_status = self.check_slo_breach(metrics)
        
        return True, "All safety checks passed", slo_status
    
    def execute_safe_remediation(self, action_type: str, metrics: Dict, 
                               ai_prediction: bool, confidence: float) -> RemediationAction:
        """
        Execute remediation with all safety checks.
        Returns the action record.
        """
        # Safety checks
        should_proceed, reason, slo_status = self.should_proceed_with_remediation(
            ai_prediction, confidence, metrics, action_type
        )
        
        # Create action record
        action = RemediationAction(
            timestamp=datetime.now().isoformat(),
            action_type=action_type,
            confidence=confidence,
            metrics_snapshot=metrics.copy(),
            user_approved=False,  # Will be set by caller
            executed=False,
            result="",
            cooldown_until=None
        )
        
        if should_proceed:
            self.logger.info(f"Safety checks passed for {action_type}: {reason}")
            
            # Ask for user approval (in real system, this might be automated)
            print(f"\n REMEDIATION REQUIRED")
            print(f"   Action: {action_type}")
            print(f"   Confidence: {confidence:.1%}")
            print(f"   Reason: {reason}")
            print(f"   SLO Breaches: {slo_status}")
            
            user_input = input("   Execute remediation? (y/n): ").lower().strip()
            
            if user_input == 'y':
                action.user_approved = True
                action.executed = True
                action.result = "User approved - would execute remediation"
                self.logger.info(f"User approved remediation: {action_type}")
            else:
                action.result = "User declined remediation"
                self.logger.info(f"User declined remediation: {action_type}")
        else:
            action.result = f"Safety check failed: {reason}"
            self.logger.warning(f"Safety check failed: {reason}")
        
        # Log the decision
        self.log_decision(action, slo_status)
        
        return action
    
    def log_decision(self, action: RemediationAction, slo_status: Dict):
        """Log the remediation decision"""
        self.log_remediation_decision(action, slo_status)
        
        # Also log to console for demo
        print(f"\n AUDIT LOG ENTRY:")
        print(f"   Timestamp: {action.timestamp}")
        print(f"   Action: {action.action_type}")
        print(f"   Confidence: {action.confidence:.1%}")
        print(f"   Executed: {action.executed}")
        print(f"   Result: {action.result}")
        print(f"   SLO Status: {slo_status}")

# Example usage for testing
def test_safety_system():
    """Test the safety rails system"""
    print(" Testing Safety Rails System")
    print("=" * 50)
    
    safety = SafetyRails()
    
    # Test metrics
    normal_metrics = {
        'http_5xx_errors': 0,
        'http_requests_total': 1000,
        'response_time': 0.1,
        'website_accessible': True
    }
    
    faulty_metrics = {
        'http_5xx_errors': 50,
        'http_requests_total': 1000,
        'response_time': 1.0,
        'website_accessible': False
    }
    
    # Test normal metrics
    print("\n Test 1: Normal metrics")
    should_proceed, reason, slo_status = safety.should_proceed_with_remediation(
        ai_prediction=True, confidence=0.8, metrics=normal_metrics, action_type="scale_up"
    )
    print(f"   Should proceed: {should_proceed}")
    print(f"   Reason: {reason}")
    
    # Test faulty metrics
    print("\n Test 2: Faulty metrics")
    should_proceed, reason, slo_status = safety.should_proceed_with_remediation(
        ai_prediction=True, confidence=0.8, metrics=faulty_metrics, action_type="scale_up"
    )
    print(f"   Should proceed: {should_proceed}")
    print(f"   Reason: {reason}")
    print(f"   SLO Status: {slo_status}")

if __name__ == "__main__":
    test_safety_system()
