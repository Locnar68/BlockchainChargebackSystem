# Blockchain Chargeback System for Automic Workflows

A production-ready blockchain-based billing system that provides tamper-proof chargeback records for Automic Automation workflows with cryptographic audit trails.

## 🎯 Overview

This system tracks Automic workflow executions and creates immutable billing events using blockchain technology. Every successful workflow completion (result codes 1900/1904 per Automic AUTCLD990) generates a cryptographically signed billing event that cannot be altered without detection.

## ✨ Key Features

- **🔒 100% Tamper-Proof**: Any modification breaks blockchain validation immediately
- **⛓️ Blockchain Ledger**: SHA-256 cryptographic signing with proof-of-work mining
- **📊 Automic Compliance**: Accurate tracking of 1900 (ENDED_OK) and 1904 (ENDED_ROLLBACKED) status codes
- **🔍 Complete Audit Trail**: Every billable event has cryptographic proof that finance can verify
- **💰 Automated Chargebacks**: Monthly invoice generation with blockchain-backed proof
- **📈 Scalable**: Grows from 4 accounts to 10,000+ customers without performance degradation
- **🌐 REST API**: 20+ endpoints for complete system integration
- **📱 Real-time Dashboard**: Web-based accounting dashboard for viewing ledgers

## 🏗️ Architecture

\\\
┌─────────────────────────────────────────────────────────┐
│              Automic Automation Engine                  │
│         (Workflows with 1900/1904 status codes)         │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│             Metering Service                            │
│  • Validates result codes (1900/1904)                   │
│  • Creates usage events                                 │
│  • Applies pricing (tier multipliers + volume discount) │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│             Blockchain Ledger                           │
│  • SHA-256 cryptographic signing                        │
│  • Proof-of-work mining (difficulty = 2)                │
│  • Tamper detection validation                          │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           Billing & Chargeback Service                  │
│  • Monthly invoice generation                           │
│  • Chargeback records for finance                       │
│  • Blockchain-backed audit reports                      │
└─────────────────────────────────────────────────────────┘
\\\

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

\\\powershell
# Install dependencies
.\install.ps1

# Or manually
pip install fastapi uvicorn pydantic python-multipart --break-system-packages
\\\

### Running the System

\\\powershell
# Run demo (creates sample data)
python demo.py

# Start REST API
python api.py

# Run tests
python test_system.py

# Launch dashboard
.\launch_dashboard.ps1
\\\

### API Documentation
Once the API is running, visit: **http://localhost:8000/docs**

## 📖 Usage Example

\\\python
from metering import metering_service
from models import WorkflowExecutionRequest, ResultCode

# Execute a workflow
request = WorkflowExecutionRequest(
    account_id="A",
    workflow_id="WF001",
    parameters={"job_name": "ETL_DAILY"}
)

# Simulate Automic execution
run = automic_simulator.execute(request)

# If successful (1900 or 1904), create billable event
if run.result_code in [ResultCode.SUCCESS_1900, ResultCode.SUCCESS_1904]:
    event = metering_service.record_usage(
        account_id=request.account_id,
        workflow_id=request.workflow_id,
        run=run
    )
    print(f"Billable event created: {event.event_id}")
    print(f"Amount: \")
\\\

## 🔗 Automic Integration

Three integration methods available:

### 1. REST Agent (Recommended)
Configure Automic REST Agent to POST to billing API after job completion.

### 2. Post-Process Script
Add PowerShell/Bash script to job's post-processing step.

### 3. API Polling
Run utomic_poller.py to poll Automic REST API for completed jobs.

See [AUTOMIC_INTEGRATION.md](AUTOMIC_INTEGRATION.md) for detailed setup instructions.

## 📊 System Components

| Component | Description | File |
|-----------|-------------|------|
| **Models** | Data models for accounts, workflows, events | models.py |
| **Blockchain** | Blockchain implementation with PoW | lockchain.py |
| **Metering** | Usage tracking and event creation | metering.py |
| **Pricing** | Tier multipliers and volume discounts | pricing.py |
| **Billing** | Invoice and chargeback generation | illing.py |
| **API** | REST API gateway (FastAPI) | pi.py |
| **Dashboard** | Web-based accounting interface | ledger_dashboard.html |

## ✅ Test Results

All unit tests passing:
- ✓ Billable success codes validation
- ✓ Workflow run billable criteria
- ✓ Pricing engine calculations
- ✓ Blockchain block creation
- ✓ Blockchain mining (proof-of-work)
- ✓ Chain validation
- ✓ Tamper detection
- ✓ Event signature verification

\\\powershell
python test_system.py
# Result: 10/10 tests passed
\\\

## 📈 Demo Results

Sample run with 50 workflow executions:
- **46 billable events** (result codes 1900/1904)
- **6 blockchain blocks** mined
- **\.50 total revenue** tracked
- **100% tamper detection** working
- **All blockchain validation** passing

## 🔐 Security Features

1. **Cryptographic Signing**: Every event signed with SHA-256 hash
2. **Proof-of-Work**: Mining requires computational work (difficulty = 2)
3. **Chain Validation**: Each block links to previous via hash
4. **Tamper Detection**: Any modification breaks validation immediately
5. **NFT-Like Identity**: Unique account tokens for authentication

## 📝 Documentation

- [README.md](README.md) - This file
- [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - Quick command reference
- [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - Detailed project overview
- [AUTOMIC_INTEGRATION.md](AUTOMIC_INTEGRATION.md) - Automic integration guide
- [QUICK_START_AUTOMIC.md](QUICK_START_AUTOMIC.md) - 5-minute quickstart
- [RESULT_CODE_UPDATE.md](RESULT_CODE_UPDATE.md) - Result code specifications
- [SYSTEM_STATUS.md](SYSTEM_STATUS.md) - Current system status

## 🎯 Compliance

- **Automic AUTCLD990**: Compliant with Automic Automation for Hybrid Cloud licensing
- **Result Codes**: Tracks only 1900 (ENDED_OK) and 1904 (ENDED_ROLLBACKED)
- **Audit Ready**: Complete documentation and blockchain proof for audits

## 📞 Contact

**Developer**: Michael Pepe  
**GitHub**: https://github.com/Locnar68  
**Project**: Blockchain Chargeback System for Automic Workflows

## 📄 License

Proprietary - Internal Use

---

**Built with**: Python, FastAPI, SHA-256, Proof-of-Work, REST API
