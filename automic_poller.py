"""
Automic Job Completion Poller
Polls Automic REST API for completed jobs and creates blockchain billing events
"""
import requests
import time
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION - Update these values for your environment
# ============================================================================

# Automic Configuration
AUTOMIC_BASE_URL = "https://awi-aut1494.saastest.automic.com/ae/api/v1"
AUTOMIC_CLIENT = "0500"  # Your client number from URL (0500@pa)
AUTOMIC_USER = "YOUR_USERNAME"  # Replace with your Automic username
AUTOMIC_PASSWORD = "YOUR_PASSWORD"  # Replace with your Automic password

# Billing API Configuration
BILLING_API_URL = "http://localhost:8000"

# Workflow Mapping: Automic job name → Billing workflow ID
# Add your Automic jobs here
WORKFLOW_MAPPING = {
    "JOBS.ETL.DAILY": "WF_ETL_DAILY",
    "JOBS.BACKUP.NIGHTLY": "WF_BACKUP",
    "JOBS.ML.TRAINING": "WF_ML_TRAIN",
    "JOBS.DATA.PROCESSING": "WF_DATA_PROC"
}

# Account Mapping: Job name pattern → Billing account ID
# Jobs are assigned to accounts based on name patterns
ACCOUNT_MAPPING = {
    "JOBS.ETL": "A",
    "JOBS.BACKUP": "B",
    "JOBS.ML": "A",
    "JOBS.DATA": "C"
}

# Polling Configuration
POLL_INTERVAL_SECONDS = 60  # How often to check for completed jobs
LOOKBACK_MINUTES = 5  # How far back to look on first run

# ============================================================================


class AutomicBillingPoller:
    """Polls Automic for completed jobs and creates billing events"""
    
    def __init__(self):
        self.session_token = None
        self.last_poll_time = datetime.utcnow() - timedelta(minutes=LOOKBACK_MINUTES)
        self.processed_runs = set()  # Track processed run IDs to avoid duplicates
    
    def get_session(self) -> str:
        """Login to Automic and get session token"""
        login_url = f"{AUTOMIC_BASE_URL}/login"
        payload = {
            "client": int(AUTOMIC_CLIENT),
            "username": AUTOMIC_USER,
            "password": AUTOMIC_PASSWORD
        }
        
        logger.info(f"Logging into Automic at {AUTOMIC_BASE_URL}...")
        
        try:
            response = requests.post(login_url, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            token = result.get("token")
            
            if not token:
                raise ValueError("No token in login response")
            
            logger.info("✓ Successfully logged into Automic")
            return token
            
        except Exception as e:
            logger.error(f"Failed to login to Automic: {e}")
            raise
    
    def get_completed_jobs(self, since_time: datetime) -> List[Dict]:
        """
        Get jobs that completed successfully since a specific time
        Status 1900 = ENDED_OK (billable)
        Status 1904 = ENDED_ROLLBACKED (billable)
        """
        executions_url = f"{AUTOMIC_BASE_URL}/{AUTOMIC_CLIENT}/executions"
        
        headers = {"Authorization": f"Bearer {self.session_token}"}
        params = {
            "time_frame_option": "end",
            "time_frame_from": since_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "time_frame_to": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": "1900,1904",  # Only successful completions
            "type": "Job"
        }
        
        try:
            response = requests.get(executions_url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            jobs = result.get("data", [])
            
            # Filter out already processed jobs
            new_jobs = [j for j in jobs if j["run_id"] not in self.processed_runs]
            
            return new_jobs
            
        except Exception as e:
            logger.error(f"Failed to get completed jobs: {e}")
            return []
    
    def determine_account(self, job_name: str) -> str:
        """Determine billing account from job name"""
        for pattern, account in ACCOUNT_MAPPING.items():
            if job_name.startswith(pattern):
                return account
        
        # Default account
        logger.warning(f"No account mapping for job {job_name}, using default account 'A'")
        return "A"
    
    def determine_workflow(self, job_name: str) -> str:
        """Determine workflow ID from job name"""
        # First check exact mapping
        if job_name in WORKFLOW_MAPPING:
            return WORKFLOW_MAPPING[job_name]
        
        # Generate workflow ID from job name
        workflow_id = f"WF_{job_name.replace('.', '_').replace('-', '_')}"
        logger.info(f"Generated workflow ID '{workflow_id}' for job '{job_name}'")
        return workflow_id
    
    def create_billing_event(self, job: Dict) -> bool:
        """Create billing event from Automic job execution"""
        job_name = job["name"]
        run_id = job["run_id"]
        
        # Determine account and workflow
        account_id = self.determine_account(job_name)
        workflow_id = self.determine_workflow(job_name)
        
        # Build payload for billing API
        payload = {
            "account_id": account_id,
            "workflow_id": workflow_id,
            "parameters": {
                "automic_job_name": job_name,
                "automic_run_id": run_id,
                "automic_status": job["status"],
                "automic_status_text": job.get("status_text", ""),
                "automic_agent": job.get("agent", "N/A"),
                "automic_platform": job.get("platform", "N/A"),
                "automic_user": job.get("user", "N/A"),
                "runtime_seconds": job.get("runtime", 0),
                "activation_time": job.get("activation_time", ""),
                "start_time": job.get("start_time", ""),
                "end_time": job.get("end_time", "")
            },
            "correlation_id": f"AUTOMIC-{run_id}"
        }
        
        url = f"{BILLING_API_URL}/workflows/{workflow_id}/execute"
        
        try:
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            # Check if billable
            if result.get("billable"):
                billing = result.get("billing", {})
                logger.info(
                    f"✓ Billable event created for {job_name} "
                    f"(RunID: {run_id}, "
                    f"Account: {account_id}, "
                    f"Amount: ${billing.get('final_price', 0):.2f})"
                )
            else:
                logger.info(
                    f"○ Non-billable event for {job_name} "
                    f"(RunID: {run_id}, Status: {job['status']})"
                )
            
            # Mark as processed
            self.processed_runs.add(run_id)
            return True
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(
                    f"Workflow '{workflow_id}' not registered in billing system. "
                    f"Register it first at {BILLING_API_URL}/docs"
                )
            else:
                logger.error(f"HTTP error creating billing event for {job_name}: {e}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to create billing event for {job_name}: {e}")
            return False
    
    def poll_once(self):
        """Execute one polling cycle"""
        try:
            # Get completed jobs since last poll
            jobs = self.get_completed_jobs(self.last_poll_time)
            
            if jobs:
                logger.info(f"Found {len(jobs)} newly completed jobs")
                
                # Create billing events
                success_count = 0
                for job in jobs:
                    if self.create_billing_event(job):
                        success_count += 1
                
                logger.info(f"Processed {success_count}/{len(jobs)} jobs successfully")
            else:
                logger.debug(f"No new completed jobs since {self.last_poll_time}")
            
            # Update last poll time
            self.last_poll_time = datetime.utcnow()
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                # Token expired, re-login
                logger.info("Session expired, re-logging in...")
                self.session_token = self.get_session()
            else:
                logger.error(f"HTTP error during polling: {e}")
        
        except Exception as e:
            logger.error(f"Polling error: {e}")
    
    def run(self):
        """Main polling loop"""
        logger.info("="*60)
        logger.info("Automic Blockchain Billing Poller")
        logger.info("="*60)
        logger.info(f"Automic URL: {AUTOMIC_BASE_URL}")
        logger.info(f"Billing API: {BILLING_API_URL}")
        logger.info(f"Poll Interval: {POLL_INTERVAL_SECONDS}s")
        logger.info(f"Lookback: {LOOKBACK_MINUTES} minutes")
        logger.info("="*60)
        
        # Initial login
        try:
            self.session_token = self.get_session()
        except Exception as e:
            logger.error(f"Failed to start poller: {e}")
            return
        
        logger.info("\nStarting polling loop (press Ctrl+C to stop)...\n")
        
        # Main loop
        while True:
            try:
                self.poll_once()
                time.sleep(POLL_INTERVAL_SECONDS)
                
            except KeyboardInterrupt:
                logger.info("\n\nStopping poller...")
                break
            
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                time.sleep(POLL_INTERVAL_SECONDS)


def main():
    """Entry point"""
    poller = AutomicBillingPoller()
    poller.run()


if __name__ == "__main__":
    main()
