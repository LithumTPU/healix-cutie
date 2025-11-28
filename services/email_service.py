"""
Email Service - Handles email sending, Firebase data fetching, and email alert generation.
"""
import os
import json
import logging
import traceback
import requests
from typing import Dict, List, Any, Optional
from datetime import datetime
import yagmail

logger = logging.getLogger(__name__)

RESERVED_FIELDS = {"timestamp", "food_provided", "patient", "patientId"}

class EmailService:
    """Service for sending emails and processing patient data from Firebase."""
    
    def __init__(self):
        """Initialize Email Service with environment variables."""
        self.email_app_password = os.getenv('EMAIL_APP_PASSWORD')
        
        # Firebase configuration - matching original FIREBASE_CONFIG structure
        self.firebase_config = {
            "apiKey": os.getenv('FIREBASE_API_KEY', ''),
            "authDomain": os.getenv('FIREBASE_AUTH_DOMAIN', ''),
            "databaseURL": os.getenv('FIREBASE_DATABASE_URL', ''),
            "projectId": os.getenv('FIREBASE_PROJECT_ID', ''),
            "storageBucket": os.getenv('FIREBASE_STORAGE_BUCKET', ''),
            "messagingSenderId": os.getenv('FIREBASE_MESSAGING_SENDER_ID', ''),
            "appId": os.getenv('FIREBASE_APP_ID', '')
        }
        
        # For backward compatibility, also store database_url separately
        self.firebase_database_url = self.firebase_config["databaseURL"]
        
        if not self.email_app_password:
            logger.warning("EMAIL_APP_PASSWORD not set in environment variables")
        if not self.firebase_database_url:
            logger.warning("FIREBASE_DATABASE_URL not set in environment variables")
        
        # Log Firebase config status
        if not all([self.firebase_config["apiKey"], self.firebase_config["databaseURL"]]):
            logger.warning("Some Firebase credentials are missing. Only databaseURL is required for basic operations.")
    
    def _load_config(self, config_path: str = "config.json") -> Dict[str, Any]:
        """Load configuration from config.json."""
        try:
            backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            full_path = os.path.join(backend_root, config_path)
            with open(full_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Config file not found: {full_path}")
            return {}
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {}
    
    def _fetch_firebase_data(self) -> Dict[str, Any]:
        """
        Fetch data from Firebase Realtime Database.
        Replicates exact behavior from email_generate.py fetch_firebase_data()
        """
        if not self.firebase_database_url:
            logger.error("FIREBASE_DATABASE_URL not configured")
            return {"patients": {}}
        
        try:
            # Use databaseURL from config, matching original implementation
            url = f"{self.firebase_database_url}/.json"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data if data else {"patients": {}}
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching Firebase data: {e}")
            return {"patients": {}}
        except Exception as e:
            logger.error(f"Unexpected error fetching Firebase data: {e}")
            return {"patients": {}}
    
    def _format_firebase_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Format Firebase data into structured patient data."""
        formatted = {"patients": {}}
        if "patients" not in raw_data:
            return formatted
        
        for pid, pdata in raw_data["patients"].items():
            formatted["patients"][pid] = {}
            for key in ['temperature', 'heartRate', 'spo2', 'respiratoryRate',
                        'systolic', 'diastolic', 'pain_scale', 'food_provided', 'timestamp']:
                if key in pdata:
                    value = pdata[key]
                    if isinstance(value, dict):
                        formatted["patients"][pid][key] = [
                            value[k] for k in sorted(value.keys(), key=lambda x: int(x) if str(x).isdigit() else 0)
                        ]
                    elif isinstance(value, list):
                        formatted["patients"][pid][key] = value
                    else:
                        formatted["patients"][pid][key] = [value]
        
        return formatted
    
    def _get_vital_status(self, vital: str, value: float, thresholds: Dict[str, Any]) -> Dict[str, str]:
        """Determine status of a vital sign."""
        status = {"level": "NORMAL", "description": "", "action": "Continue monitoring"}
        
        def _num(v):
            try:
                return float(v)
            except:
                return None
        
        cfg = _num(thresholds.get(vital))
        
        # Specialized logic for known vitals
        if vital == "temperature":
            if value < 36.1:
                status.update({"level": "LOW", "description": "Hypothermia risk", "action": "Provide warming measures"})
            elif cfg and value > cfg:
                status.update({"level": "HIGH", "description": "Fever detected", "action": "Administer antipyretics"})
            elif value > 37.5:
                status.update({"level": "ELEVATED", "description": "Mild fever", "action": "Monitor frequently"})
            else:
                status["description"] = "Temperature normal"
        
        elif vital == "heartRate":
            if value < 60:
                status.update({"level": "LOW", "description": "Bradycardia", "action": "Check consciousness/meds"})
            elif cfg and value > cfg + 20:
                status.update({"level": "CRITICAL", "description": "Severe tachycardia", "action": "IMMEDIATE intervention"})
            elif cfg and value > cfg:
                status.update({"level": "HIGH", "description": "Tachycardia", "action": "Assess for pain/infection"})
            elif value > 100:
                status.update({"level": "HIGH", "description": "Tachycardia", "action": "Assess for pain/infection"})
            else:
                status["description"] = "Heart rate normal"
        
        elif vital == "spo2":
            if cfg and value < cfg - 5:
                status.update({"level": "CRITICAL", "description": "Severe hypoxemia", "action": "Provide oxygen immediately"})
            elif cfg and value < cfg:
                status.update({"level": "LOW", "description": "Hypoxemia", "action": "Start oxygen therapy"})
            elif value < 95:
                status.update({"level": "BORDERLINE", "description": "Borderline oxygen", "action": "Increase monitoring"})
            else:
                status["description"] = "Oxygen normal"
        
        elif vital == "respiratoryRate":
            if value < 12:
                status.update({"level": "LOW", "description": "Bradypnea", "action": "Check airway"})
            elif cfg and value > cfg:
                status.update({"level": "HIGH", "description": "Tachypnea", "action": "Assess respiratory distress"})
            elif value > 20:
                status.update({"level": "ELEVATED", "description": "Mildly elevated RR", "action": "Monitor"})
            else:
                status["description"] = "Respiratory rate normal"
        
        elif vital == "systolic":
            if value < 90:
                status.update({"level": "LOW", "description": "Hypotension", "action": "Assess shock"})
            elif cfg and value > cfg:
                status.update({"level": "HIGH", "description": "Hypertension", "action": "Review meds"})
            elif value > 130:
                status.update({"level": "ELEVATED", "description": "Pre-hypertension", "action": "Monitor"})
            else:
                status["description"] = "Systolic normal"
        
        elif vital == "diastolic":
            if value < 60:
                status.update({"level": "LOW", "description": "Low diastolic", "action": "Monitor"})
            elif cfg and value > cfg:
                status.update({"level": "HIGH", "description": "Elevated diastolic", "action": "Assess CV risk"})
            else:
                status["description"] = "Diastolic normal"
        
        elif vital == "pain_scale":
            if value >= 8:
                status.update({"level": "SEVERE", "description": "Severe pain", "action": "Administer analgesics"})
            elif cfg and value >= cfg:
                status.update({"level": "MODERATE", "description": "Moderate pain", "action": "Provide pain meds"})
            elif value >= 4:
                status.update({"level": "MILD", "description": "Mild pain", "action": "Monitor"})
            else:
                status["description"] = "Pain minimal"
        
        else:  # fallback
            if cfg:
                if value > cfg * 1.2:
                    status.update({"level": "CRITICAL", "description": "Above threshold", "action": "Intervene"})
                elif value > cfg:
                    status.update({"level": "HIGH", "description": "Above threshold", "action": "Monitor"})
                else:
                    status["description"] = "Within threshold"
            else:
                status["description"] = f"{vital}: {value} (no threshold)"
        
        return status
    
    def _calculate_time_difference(self, time1: str, time2: str) -> str:
        """Calculate time difference between two timestamps."""
        try:
            t1 = datetime.strptime(time1, "%Y-%m-%d %H:%M:%S")
            t2 = datetime.strptime(time2, "%Y-%m-%d %H:%M:%S")
            diff = abs((t2 - t1).total_seconds())
            h = int(diff // 3600)
            m = int((diff % 3600) // 60)
            return f"{h}h {m}m" if h > 0 else f"{m}m"
        except:
            return "Unknown"
    
    def _get_next_review_time(self, critical: int, warnings: int) -> str:
        """Get next review time based on critical/warning counts."""
        if critical > 0:
            return "Immediate continuous monitoring"
        elif warnings > 0:
            return "Within 1-2 hours"
        else:
            return "Routine 4-6 hours"
    
    def _generate_comprehensive_messages(self, patient_id: str, pdata: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate email summary for a patient."""
        thresholds = config.get("thresholds", {}) or {}
        notifications = config.get("notificationTypes", []) or []
        email_summary = []
        
        timestamps = pdata.get("timestamp", []) or []
        if len(timestamps) == 0:
            return {"email": []}
        
        vitals = [k for k in pdata.keys() if k not in RESERVED_FIELDS]
        
        critical_count = 0
        warning_count = 0
        
        for i, ts in enumerate(timestamps):
            for v in vitals:
                vals = pdata.get(v, [])
                if isinstance(vals, dict):
                    vals = [vals[k] for k in sorted(vals.keys(), key=lambda x: int(x) if str(x).isdigit() else x)]
                if not vals or i >= len(vals):
                    continue
                
                val = vals[i]
                status = self._get_vital_status(v, val, thresholds)
                
                if status['level'] in ['CRITICAL', 'SEVERE']:
                    msg = f"[{ts}] {v.title()}: {val} | {status['level']} | {status['description']} | Action: {status['action']}"
                    email_summary.append(msg)
                    critical_count += 1
                elif status['level'] in ['HIGH', 'LOW', 'ELEVATED', 'MODERATE'] and "health_alerts" in notifications:
                    msg = f"[{ts}] {v.title()}: {val} | {status['level']} | {status['description']} | Action: {status['action']}"
                    email_summary.append(msg)
                    warning_count += 1
            
            # Medication reminder
            if pdata.get("food_provided") and "medication_reminders" in notifications:
                food_times = [ft for ft in pdata.get("food_provided") if ft <= ts]
                if food_times:
                    last_food = max(food_times)
                    td = self._calculate_time_difference(last_food, ts)
                    email_summary.append(f"[{ts}] Last medication/meal: {last_food} ({td} ago)")
        
        next_review = self._get_next_review_time(critical_count, warning_count)
        email_summary.append(f"Next review: {next_review}")
        
        return {"email": email_summary}
    
    def _send_email(self, config: Dict[str, Any], patient_id: str, body: str) -> bool:
        """Send email using yagmail."""
        if not self.email_app_password:
            logger.error("EMAIL_APP_PASSWORD not configured")
            return False
        
        user = config.get("senderEmail")
        password = self.email_app_password  # Use from environment
        to_email = config.get("primaryEmail")
        backup = config.get("backupEmail")
        subject_prefix = config.get("subjectPrefix", "[HealthBot]")
        subject = f"{subject_prefix} Patient {patient_id} Status Alert"
        
        try:
            yag = yagmail.SMTP(user=user, password=password)
            recipients = [to_email]
            if backup:
                recipients.append(backup)
            yag.send(to=recipients, subject=subject, contents=body)
            logger.info(f"Email sent for {patient_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email for {patient_id}: {e}")
            return False
    
    def send_test_email(self, config: Dict[str, Any]) -> bool:
        """Send a test email."""
        if not self.email_app_password:
            logger.error("EMAIL_APP_PASSWORD not configured")
            return False
        
        try:
            user = config.get("senderEmail")
            password = self.email_app_password
            to_email = config.get("primaryEmail")
            backup = config.get("backupEmail")
            subject_prefix = config.get("subjectPrefix", "[HealthBot]")
            
            subject = f"{subject_prefix} - Test Alert"
            body = (
                "This is a Healix test notification.\n\n"
                "If you received this email, email alerting is configured correctly."
            )
            
            yag = yagmail.SMTP(user=user, password=password)
            recipients = [to_email]
            if backup:
                recipients.append(backup)
            yag.send(to=recipients, subject=subject, contents=body)
            logger.info(f"Test email sent to: {recipients}")
            return True
        except Exception as e:
            logger.error(f"Failed to send test email: {e}")
            traceback.print_exc()
            return False
    
    def process_email_alerts(self) -> None:
        """Main function to process and send email alerts for all patients."""
        try:
            config = self._load_config()
            if not config:
                logger.warning("No configuration found, skipping email alerts")
                return
            
            raw_data = self._fetch_firebase_data()
            firebase_data = self._format_firebase_data(raw_data)
            
            for pid, pdata in firebase_data.get("patients", {}).items():
                result = self._generate_comprehensive_messages(pid, pdata, config)
                if result["email"]:
                    email_body = "\n".join(result["email"])
                    self._send_email(config, pid, email_body)
            
            logger.info(f"[{datetime.now().isoformat()}] Email alerts processed successfully")
        except Exception as e:
            logger.error(f"[ERROR] email_healix() failed: {e}")
            traceback.print_exc()

# Global service instance
email_service = EmailService()

