# Quick Start: Automic Integration

Your Automic environment: `https://awi-aut1494.saastest.automic.com/awi/AUT1494N/0500@pa/explorer?folder=1035252`

## 🚀 Fastest Integration (5 Minutes)

### **Step 1: Register Test Workflow in Billing System**

Open PowerShell:
```powershell
# Start the billing API if not running
cd C:\LAB\BlockchainChargebackSystem
python api.py
```

In another terminal:
```powershell
# Register a test account
curl -X POST http://localhost:8000/accounts `
  -H "Content-Type: application/json" `
  -d '{
    "account_id": "AUTOMIC_TEST",
    "account_name": "Automic Test Account",
    "service_tier": "STANDARD",
    "billing_email": "test@company.com",
    "contract_start": "2025-01-01T00:00:00Z",
    "is_active": true
  }'

# Register a test workflow
curl -X POST http://localhost:8000/workflows `
  -H "Content-Type: application/json" `
  -d '{
    "workflow_id": "WF_AUTOMIC_TEST",
    "workflow_name": "Automic Test Job",
    "description": "Testing Automic integration",
    "service_tier": "STANDARD",
    "base_price": 5.00,
    "estimated_duration_seconds": 300
  }'
```

### **Step 2: Test Manual Billing Event**

Simulate what Automic would send:
```powershell
curl -X POST http://localhost:8000/workflows/WF_AUTOMIC_TEST/execute `
  -H "Content-Type: application/json" `
  -d '{
    "account_id": "AUTOMIC_TEST",
    "workflow_id": "WF_AUTOMIC_TEST",
    "parameters": {
      "automic_job_name": "TEST.JOB",
      "automic_run_id": "123456",
      "test": "manual trigger"
    },
    "correlation_id": "AUTOMIC-123456"
  }'
```

You should see:
```json
{
  "run_id": "...",
  "status": "COMPLETED",
  "result_code": "1900",
  "billable": true,
  "billing": {
    "event_id": "...",
    "base_price": 5.00,
    "final_price": 5.00
  }
}
```

### **Step 3: Choose Integration Method**

**Option A: REST Agent in Automic (Best for Production)**
- Most native to Automic
- No external polling needed
- Real-time billing events
- See `AUTOMIC_INTEGRATION.md` for full setup

**Option B: Polling Script (Quick & Easy)**
- No Automic configuration needed
- Runs independently
- Good for testing/proof-of-concept
- See below for setup

---

## 🔄 Quick Setup: Polling Script

### **Configure the Poller**

Edit `C:\LAB\BlockchainChargebackSystem\automic_poller.py`:

```python
# Line 15-18: Your Automic credentials
AUTOMIC_BASE_URL = "https://awi-aut1494.saastest.automic.com/ae/api/v1"
AUTOMIC_CLIENT = "0500"  # From your URL (0500@pa)
AUTOMIC_USER = "YOUR_USERNAME"  # Your Automic login
AUTOMIC_PASSWORD = "YOUR_PASSWORD"  # Your Automic password

# Line 26-31: Map your Automic jobs
WORKFLOW_MAPPING = {
    "YOUR.JOB.NAME": "WF_YOUR_JOB",  # Add your actual job names
}

# Line 34-39: Map jobs to billing accounts
ACCOUNT_MAPPING = {
    "YOUR.JOB": "AUTOMIC_TEST",  # Jobs starting with "YOUR.JOB" → Account "AUTOMIC_TEST"
}
```

### **Run the Poller**

```powershell
cd C:\LAB\BlockchainChargebackSystem
python automic_poller.py
```

You'll see:
```
============================================================
Automic Blockchain Billing Poller
============================================================
Automic URL: https://awi-aut1494.saastest.automic.com/ae/api/v1
Billing API: http://localhost:8000
Poll Interval: 60s
Lookback: 5 minutes
============================================================

Logging into Automic...
✓ Successfully logged into Automic

Starting polling loop (press Ctrl+C to stop)...

Found 3 newly completed jobs
✓ Billable event created for YOUR.JOB (RunID: 2003103, Account: AUTOMIC_TEST, Amount: $5.00)
✓ Billable event created for YOUR.JOB (RunID: 2003104, Account: AUTOMIC_TEST, Amount: $5.00)
○ Non-billable event for FAILED.JOB (RunID: 2003105, Status: 3001)
Processed 2/3 jobs successfully
```

---

## 🎯 Real-World Example

### **Scenario: Daily ETL Job**

**In Automic:**
- Job name: `ETL.CUSTOMER.DAILY`
- Runs every day at 2 AM
- Takes ~10 minutes
- Should cost $10 per successful run

**Setup:**

1. **Register in billing system:**
```powershell
curl -X POST http://localhost:8000/accounts `
  -H "Content-Type: application/json" `
  -d '{
    "account_id": "PROD_ENV",
    "account_name": "Production Environment",
    "service_tier": "ENTERPRISE",
    "billing_email": "billing@company.com",
    "contract_start": "2025-01-01T00:00:00Z"
  }'

curl -X POST http://localhost:8000/workflows `
  -H "Content-Type: application/json" `
  -d '{
    "workflow_id": "WF_ETL_CUSTOMER",
    "workflow_name": "Daily Customer ETL",
    "description": "Automic job: ETL.CUSTOMER.DAILY",
    "service_tier": "STANDARD",
    "base_price": 10.00,
    "estimated_duration_seconds": 600
  }'
```

2. **Update poller mapping:**
```python
WORKFLOW_MAPPING = {
    "ETL.CUSTOMER.DAILY": "WF_ETL_CUSTOMER",
}

ACCOUNT_MAPPING = {
    "ETL.CUSTOMER": "PROD_ENV",
}
```

3. **Run poller and execute job in Automic**

4. **Check billing:**
```powershell
# View events
curl http://localhost:8000/events?account_id=PROD_ENV

# Get statistics
curl http://localhost:8000/accounts/PROD_ENV/statistics

# Generate monthly bill
curl -X POST http://localhost:8000/billing/generate/PROD_ENV
```

---

## 🔍 Verification Checklist

After integration:

**1. Check Automic job completed:**
- ✅ Status: 1900 (ENDED_OK) or 1904 (ENDED_ROLLBACKED)
- ✅ Job finished successfully

**2. Verify billing event created:**
```powershell
curl http://localhost:8000/events?limit=10
```
Should show your job with:
- ✅ `automic_run_id` matching Automic
- ✅ `final_price` calculated correctly
- ✅ `result_code`: "1900" or "1904"

**3. Confirm blockchain storage:**
```powershell
curl http://localhost:8000/blockchain/info
```
Should show:
- ✅ `total_events` increased
- ✅ `is_valid`: true

**4. Generate billing report:**
```powershell
curl -X POST http://localhost:8000/billing/generate/YOUR_ACCOUNT_ID
```
Should show:
- ✅ Billable executions counted
- ✅ Total amount matches expectations

---

## ⚠️ Common Issues

**Issue: "Workflow not found" error**
→ Register the workflow first: `POST /workflows`

**Issue: "Account not found" error**
→ Register the account first: `POST /accounts`

**Issue: Poller says "401 Unauthorized"**
→ Check AUTOMIC_USER and AUTOMIC_PASSWORD are correct

**Issue: Events not billable**
→ Check job status is 1900 or 1904 (not 3001, 3002, etc.)

**Issue: Poller not finding jobs**
→ Verify AUTOMIC_CLIENT matches your URL (0500)

---

## 📞 Next Steps

1. ✅ Test with one Automic job
2. ✅ Verify billing event appears
3. ✅ Check blockchain validation
4. ✅ Add more jobs gradually
5. ✅ Monitor for 1 week
6. ✅ Generate first monthly report
7. ✅ Review with finance team

**Full documentation:** `AUTOMIC_INTEGRATION.md`
**API docs:** http://localhost:8000/docs
**System status:** `SYSTEM_STATUS.md`
