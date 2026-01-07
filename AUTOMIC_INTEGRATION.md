# Automic Integration Guide - Blockchain Billing System

## 🎯 Integration Overview

This guide shows how to integrate your Automic environment at `https://awi-aut1494.saastest.automic.com` with the Blockchain Billing System to automatically create billable events when Automic jobs complete successfully.

## 📋 Prerequisites

- ✅ Blockchain Billing API running at: `http://localhost:8000` (or deployed server)
- ✅ Access to Automic AWI (Web Interface)
- ✅ Automic REST Agent configured
- ✅ Account and Workflow registered in billing system

---

## 🔧 Integration Approach 1: REST Agent (Recommended)

Use Automic's REST Agent to call the billing API directly from workflows.

### **Step 1: Create REST Connection Object**

In Automic AWI:

1. Navigate to **Administration** → **Connections**
2. Click **New** → **REST Connection**
3. Configure:
   ```
   Name: BILLING_API_CONN
   Description: Blockchain Billing System API
   Base URL: http://localhost:8000
   Authentication: None (or add if you implement it)
   ```

### **Step 2: Create REST Job for Billing**

1. Navigate to **Objects** → **Jobs**
2. Create new **REST Job**: `REST.BILLING.RECORD_EXECUTION`
3. Configure REST Job:

**General Tab:**
```
Name: REST.BILLING.RECORD_EXECUTION
Type: REST
Connection: BILLING_API_CONN
```

**REST Configuration:**
```
Method: POST
Endpoint: /workflows/{workflow_id}/execute
Content-Type: application/json
```

**Request Body** (use Automic variables):
```json
{
  "account_id": "&UC_ACCOUNT_ID#",
  "workflow_id": "&UC_WORKFLOW_ID#",
  "parameters": {
    "automic_job_name": "&$NAME#",
    "automic_run_id": "&$RUN_NR#",
    "started_at": "&$START_DATE# &$START_TIME#",
    "completed_at": "&$END_DATE# &$END_TIME#"
  },
  "correlation_id": "AUTOMIC-&$RUN_NR#"
}
```

**Response Handling:**
- Store response in variable: `&BILLING_RESPONSE#`
- Parse `billing.event_id` for audit trail

### **Step 3: Modify Your Automic Workflows**

Add the billing REST job as a **Post-Processing** step:

**Option A: Add to Workflow End**
```
[Your Job 1] → [Your Job 2] → [REST.BILLING.RECORD_EXECUTION]
```

**Option B: Add to Job Post-Process**
In each billable job's properties:
- **Attributes** → **Post Process** tab
- Set: `Post Script = CALL REST.BILLING.RECORD_EXECUTION`

### **Step 4: Set Workflow Variables**

Before executing the billing REST job, set:
```
:SET &UC_ACCOUNT_ID# = "A"              # Your account ID
:SET &UC_WORKFLOW_ID# = "WF_ETL_DAILY"  # Your workflow ID
```

---

## 🔧 Integration Approach 2: Post-Processing Script

Add a script to each Automic job that directly calls the billing API.

### **PowerShell Post-Process Script**

Add this to your job's **Post-Process** tab:

```powershell
# Automic Job Post-Processing - Blockchain Billing
$billingUrl = "http://localhost:8000/workflows/$env:UC_WORKFLOW_ID/execute"

# Get job execution details from Automic variables
$payload = @{
    account_id = $env:UC_ACCOUNT_ID
    workflow_id = $env:UC_WORKFLOW_ID
    parameters = @{
        automic_job_name = $env:UC_JOB_NAME
        automic_run_id = $env:UC_RUN_NR
        status_code = $env:UC_RETURN_CODE
    }
    correlation_id = "AUTOMIC-$env:UC_RUN_NR"
} | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Uri $billingUrl -Method POST `
        -ContentType "application/json" -Body $payload
    
    Write-Host "✓ Billing event created: $($response.billing.event_id)"
    Write-Host "  Amount charged: $($response.billing.final_price)"
} catch {
    Write-Warning "Failed to record billing event: $_"
    # Don't fail the job if billing fails
}
```

### **Shell Script (Linux/Unix) Post-Process**

```bash
#!/bin/bash
# Automic Job Post-Processing - Blockchain Billing

BILLING_URL="http://localhost:8000/workflows/${UC_WORKFLOW_ID}/execute"

# Create JSON payload
PAYLOAD=$(cat <<EOF
{
  "account_id": "${UC_ACCOUNT_ID}",
  "workflow_id": "${UC_WORKFLOW_ID}",
  "parameters": {
    "automic_job_name": "${UC_JOB_NAME}",
    "automic_run_id": "${UC_RUN_NR}",
    "status_code": "${UC_RETURN_CODE}"
  },
  "correlation_id": "AUTOMIC-${UC_RUN_NR}"
}
EOF
)

# Call billing API
curl -X POST "${BILLING_URL}" \
  -H "Content-Type: application/json" \
  -d "${PAYLOAD}" \
  --silent --show-error || echo "Warning: Billing API call failed"
```

---

## 🔧 Integration Approach 3: Polling Automic API

Have the billing system poll Automic's REST API for completed jobs.

### **Create Poller Script**

Save as `C:\LAB\BlockchainChargebackSystem\automic_poller.py`:

```python
"""
Automic Job Completion Poller
Polls Automic REST API and creates billing events
"""
import requests
import time
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
AUTOMIC_BASE_URL = "https://awi-aut1494.saastest.automic.com/ae/api/v1"
AUTOMIC_CLIENT = "0500"  # Your client number
AUTOMIC_USER = "YOUR_USERNAME"
AUTOMIC_PASSWORD = "YOUR_PASSWORD"

BILLING_API_URL = "http://localhost:8000"

# Mapping: Automic job name → Billing workflow ID
WORKFLOW_MAPPING = {
    "JOBS.ETL.DAILY": "WF_ETL_DAILY",
    "JOBS.BACKUP.NIGHTLY": "WF_BACKUP",
    "JOBS.ML.TRAINING": "WF_ML_TRAIN"
}

# Account mapping (could be based on job folder, tags, etc.)
ACCOUNT_MAPPING = {
    "JOBS.ETL.*": "A",
    "JOBS.BACKUP.*": "B",
    "JOBS.ML.*": "A"
}

def get_automic_session():
    """Login to Automic and get session token"""
    login_url = f"{AUTOMIC_BASE_URL}/login"
    payload = {
        "client": AUTOMIC_CLIENT,
        "username": AUTOMIC_USER,
        "password": AUTOMIC_PASSWORD
    }
    
    response = requests.post(login_url, json=payload)
    response.raise_for_status()
    return response.json()["token"]

def get_completed_jobs(token, since_time):
    """
    Get jobs completed since a specific time
    Status 1900 = ENDED_OK
    Status 1904 = ENDED_ROLLBACKED
    """
    executions_url = f"{AUTOMIC_BASE_URL}/{AUTOMIC_CLIENT}/executions"
    
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "time_frame_option": "end",
        "time_frame_from": since_time.isoformat(),
        "time_frame_to": datetime.utcnow().isoformat(),
        "status": "1900,1904",  # Only successful completions
        "type": "Job"
    }
    
    response = requests.get(executions_url, headers=headers, params=params)
    response.raise_for_status()
    return response.json().get("data", [])

def determine_account(job_name):
    """Determine billing account from job name"""
    for pattern, account in ACCOUNT_MAPPING.items():
        if pattern.replace("*", "") in job_name:
            return account
    return "A"  # Default account

def create_billing_event(job):
    """Create billing event from Automic job execution"""
    job_name = job["name"]
    workflow_id = WORKFLOW_MAPPING.get(job_name, f"WF_{job_name}")
    account_id = determine_account(job_name)
    
    payload = {
        "account_id": account_id,
        "workflow_id": workflow_id,
        "parameters": {
            "automic_run_id": job["run_id"],
            "automic_status": job["status"],
            "automic_agent": job.get("agent"),
            "runtime_seconds": job.get("runtime", 0)
        },
        "correlation_id": f"AUTOMIC-{job['run_id']}"
    }
    
    url = f"{BILLING_API_URL}/workflows/{workflow_id}/execute"
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        logger.info(
            f"✓ Created billing event for {job_name} "
            f"(RunID: {job['run_id']}, "
            f"Amount: ${result['billing']['final_price']:.2f})"
        )
        return True
    except Exception as e:
        logger.error(f"Failed to create billing event for {job_name}: {e}")
        return False

def poll_loop(interval_seconds=60):
    """Main polling loop"""
    logger.info("Starting Automic job poller...")
    
    # Get initial session
    token = get_automic_session()
    last_poll_time = datetime.utcnow() - timedelta(minutes=5)
    
    while True:
        try:
            # Get completed jobs since last poll
            jobs = get_completed_jobs(token, last_poll_time)
            
            logger.info(f"Found {len(jobs)} completed jobs")
            
            # Create billing events
            for job in jobs:
                create_billing_event(job)
            
            # Update last poll time
            last_poll_time = datetime.utcnow()
            
            # Wait for next poll
            time.sleep(interval_seconds)
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                # Token expired, re-login
                logger.info("Session expired, re-logging in...")
                token = get_automic_session()
            else:
                logger.error(f"HTTP error: {e}")
                time.sleep(interval_seconds)
        
        except Exception as e:
            logger.error(f"Polling error: {e}")
            time.sleep(interval_seconds)

if __name__ == "__main__":
    poll_loop(interval_seconds=60)  # Poll every minute
```

### **Run the Poller**

```powershell
cd C:\LAB\BlockchainChargebackSystem
python automic_poller.py
```

### **Run as Windows Service**

Use NSSM to run as a background service:
```powershell
nssm install AutomicBillingPoller "C:\Program Files\Python312\python.exe" "C:\LAB\BlockchainChargebackSystem\automic_poller.py"
nssm start AutomicBillingPoller
```

---

## 📊 Pre-Configuration Steps

### **1. Register Accounts in Billing System**

```bash
curl -X POST http://localhost:8000/accounts \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "A",
    "account_name": "Production Environment",
    "service_tier": "ENTERPRISE",
    "billing_email": "billing@company.com",
    "contract_start": "2025-01-01T00:00:00Z",
    "is_active": true
  }'
```

### **2. Register Workflows**

For each Automic job you want to bill:

```bash
curl -X POST http://localhost:8000/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "WF_ETL_DAILY",
    "workflow_name": "Daily ETL Pipeline",
    "description": "Automic job: JOBS.ETL.DAILY",
    "service_tier": "STANDARD",
    "base_price": 5.00,
    "estimated_duration_seconds": 600
  }'
```

### **3. Test the Integration**

Execute a job in Automic and verify:

1. **Check billing API logs:**
   ```
   2025-12-27 - Received execution request for WF_ETL_DAILY
   2025-12-27 - Created billable event: $5.00
   2025-12-27 - Mined into blockchain block 42
   ```

2. **Query billing events:**
   ```bash
   curl http://localhost:8000/events?account_id=A&limit=10
   ```

3. **Verify blockchain:**
   ```bash
   curl http://localhost:8000/blockchain/validate
   ```

---

## 🎯 Recommended Architecture

```
┌─────────────────────────────────────────────────────────┐
│              Automic Automation Engine                  │
│  https://awi-aut1494.saastest.automic.com              │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ (REST Agent or Post-Process Script)
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│         Blockchain Billing API (Port 8000)              │
│  POST /workflows/{id}/execute                           │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Blockchain Ledger                          │
│  • Event signing (SHA-256)                              │
│  • Proof-of-work mining                                 │
│  • Tamper detection                                     │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           Billing & Chargebacks                         │
│  • Monthly invoices                                     │
│  • Chargeback records                                   │
│  • Audit reports with blockchain proof                  │
└─────────────────────────────────────────────────────────┘
```

---

## 🔐 Security Considerations

### **Option 1: API Key Authentication**

Add to billing API (modify `api.py`):
```python
from fastapi import Header, HTTPException

API_KEY = "your-secret-key-here"

async def verify_api_key(x_api_key: str = Header()):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key
```

Then in Automic REST job, add header:
```
X-API-Key: your-secret-key-here
```

### **Option 2: Network Security**

- Run billing API behind firewall
- Only allow Automic server IPs
- Use HTTPS/TLS for production

---

## 📈 Monitoring & Troubleshooting

### **Check Billing Events**
```bash
# View recent events
curl http://localhost:8000/events?limit=20

# Check specific account
curl http://localhost:8000/accounts/A/statistics

# Validate blockchain
curl http://localhost:8000/blockchain/validate
```

### **Common Issues**

**Problem:** Jobs execute but no billing event created
- Check Automic REST job logs
- Verify workflow_id exists in billing system
- Check API endpoint URL is correct

**Problem:** Billing event created but not billable
- Verify status code is 1900 or 1904
- Check account is active
- Verify workflow is registered

**Problem:** Blockchain validation fails
- Check for manual tampering
- Review blockchain logs
- Re-mine pending events if needed

---

## 🎓 Next Steps

1. **Choose Integration Approach** (REST Agent recommended)
2. **Configure REST Connection** in Automic
3. **Register Accounts & Workflows** in billing system
4. **Test with Sample Job** execution
5. **Add Billing to Production Jobs** gradually
6. **Monitor & Validate** blockchain integrity
7. **Generate Monthly Reports** for finance

---

## 📞 Support

For questions about:
- **Automic Integration:** Check Automic REST API docs
- **Billing System:** Run `python api.py` and visit `/docs`
- **Blockchain Issues:** Run `python test_system.py`

**API Documentation:** http://localhost:8000/docs
