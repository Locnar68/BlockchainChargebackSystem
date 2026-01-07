# Automic Blockchain Billing System

A production-ready blockchain-based billing system for tracking and charging Automic workflow executions with tamper-evident audit trails.

## 🎯 Overview

This system provides **append-only, tamper-evident metering** for Automic workflow executions using blockchain technology. It creates billable usage events that are cryptographically signed and stored in an immutable ledger, enabling:

- ✅ Accurate chargeback calculation per customer account
- ✅ Auditable trail for finance and dispute resolution
- ✅ Tamper detection and blockchain validation
- ✅ Tiered pricing and volume discounts
- ✅ RESTful API for integration with existing systems

## 🏗️ Architecture

### Core Components

```
┌─────────────────┐
│  Customer API   │ ← Account calls workflow execution endpoint
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  API Gateway    │ ← Authenticates, validates, routes requests
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Automic Engine  │ ← Executes workflow (simulated in demo)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Metering Service│ ← Validates success criteria, creates events
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Blockchain    │ ← Append-only ledger with proof-of-work
│     Ledger      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Billing Service │ ← Aggregates events, generates invoices
└─────────────────┘
```

### Key Design Principles

1. **Source of Truth**: Blockchain ledger is the canonical record, not logs
2. **Success Criteria**: Precisely defined (status==COMPLETED AND result_code IN [1900, 1904])
3. **Event-First**: Store event data/hashes, not executable code
4. **Account Identity**: NFT-like mapping where each account has a unique billing identity token

## 📦 Data Models

### Account
Customer billing identity with service tier and contract terms.

### WorkflowDefinition
Automic workflow template with pricing and SLA information.

### WorkflowRun
Record of a specific workflow execution with outcome details.

### UsageEvent (Billable Unit)
The core metering object containing:
- Account ID and workflow ID
- Execution outcome (status, result code)
- Pricing (base price, final price with multipliers)
- Digital signature for verification
- Correlation to original workflow run

### BlockchainBlock
Container for multiple usage events with:
- Cryptographic hash linking to previous block
- Proof-of-work (configurable difficulty)
- Timestamp and block number
- Tamper-evident chaining

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Run demo to see the system in action
python demo.py

# Start the API server
python api.py
```

The API will be available at `http://localhost:8000` with interactive docs at `http://localhost:8000/docs`.

### Demo Output

The demo script will:
1. Create 4 customer accounts (A, B, C, D) with different service tiers
2. Register 4 workflow definitions
3. Simulate 50 workflow executions across accounts
4. Mine events into blockchain blocks
5. Generate billing reports and chargebacks
6. Demonstrate audit trail with blockchain proof
7. Show tamper detection capabilities

## 🔧 API Usage

### 1. Register an Account

```bash
curl -X POST http://localhost:8000/accounts \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "A",
    "account_name": "Acme Corporation",
    "service_tier": "PREMIUM",
    "billing_email": "billing@acme.com",
    "contract_start": "2025-01-01T00:00:00Z",
    "is_active": true
  }'
```

### 2. Register a Workflow

```bash
curl -X POST http://localhost:8000/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "WF001",
    "workflow_name": "Data Pipeline ETL",
    "description": "Daily ETL for customer data",
    "service_tier": "STANDARD",
    "base_price": 5.00,
    "estimated_duration_seconds": 600
  }'
```

### 3. Execute a Workflow (Creates Billable Event)

```bash
curl -X POST http://localhost:8000/workflows/WF001/execute \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "A",
    "workflow_id": "WF001",
    "parameters": {"date": "2025-12-27", "region": "US-EAST"}
  }'
```

Response:
```json
{
  "run_id": "550e8400-e29b-41d4-a716-446655440000",
  "automic_job_id": "AUTOMIC-abc12345",
  "status": "COMPLETED",
  "result_code": "1900",
  "duration_seconds": 625.3,
  "billable": true,
  "billing": {
    "event_id": "660e8400-e29b-41d4-a716-446655440001",
    "base_price": 5.00,
    "final_price": 7.50,
    "pricing_metadata": {
      "tier": "PREMIUM",
      "multipliers_applied": [
        {"type": "tier", "value": 1.5, "reason": "PREMIUM_tier"}
      ]
    }
  }
}
```

### 4. Get Account Statistics

```bash
curl http://localhost:8000/accounts/A/statistics
```

### 5. Generate Billing Report

```bash
curl -X POST http://localhost:8000/billing/generate/A
```

### 6. Create Chargeback Record

```bash
curl -X POST "http://localhost:8000/billing/chargeback/A?invoice_number=INV-2025-A"
```

### 7. Query Blockchain

```bash
# Get blockchain info
curl http://localhost:8000/blockchain/info

# Validate blockchain
curl http://localhost:8000/blockchain/validate

# Get specific block
curl http://localhost:8000/blockchain/blocks/5

# Query events
curl "http://localhost:8000/events?account_id=A&limit=10"
```

## 💰 Pricing Engine

### Tier Multipliers

| Tier       | Multiplier |
|------------|------------|
| BASIC      | 1.0x       |
| STANDARD   | 1.0x       |
| PREMIUM    | 1.5x       |
| ENTERPRISE | 2.0x       |

### Volume Discounts

| Monthly Executions | Discount |
|-------------------|----------|
| 0 - 999           | 0%       |
| 1,000 - 4,999     | 5%       |
| 5,000 - 9,999     | 10%      |
| 10,000+           | 15%      |

### SLA Adjustments

- **50% over SLA**: No charge (customer gets credit)
- **50% under SLA**: 10% efficiency bonus applied

## 🔒 Security & Integrity

### Digital Signatures
Each billable event is signed with a SHA-256 hash of its contents, creating a tamper-evident fingerprint.

### Blockchain Validation
The system can detect tampering at multiple levels:
- Individual event signature verification
- Block hash validation
- Chain continuity verification (previous_hash linkage)
- Proof-of-work validation

### Example Validation

```python
from blockchain import blockchain

# Validate entire chain
is_valid = blockchain.is_valid()

# Verify specific event
event = blockchain.chain[1].events[0]
verified = blockchain.verify_event_signature(event)
```

## 📊 Billable Event Criteria

An event is billable when **ALL** of the following are true:

1. **Workflow Status** = `COMPLETED`
2. **Result Code** ∈ {`1900` (ENDED_OK), `1904` (ENDED_ROLLBACKED)}
3. **Account** is active
4. **Workflow** is registered

Failed runs (ERROR_3001, ERROR_3002, etc.) are logged but **not billed**.

## 🔄 Scaling Considerations

### Current Implementation
- In-memory blockchain (suitable for demo and proof-of-concept)
- Synchronous API calls
- Single instance

### Production Recommendations

1. **Blockchain Storage**: Replace in-memory with persistent storage (PostgreSQL, CockroachDB)
2. **Message Queue**: Use Kafka/RabbitMQ for async event processing
3. **Caching**: Add Redis for account/workflow lookups
4. **Load Balancing**: Deploy multiple API instances behind load balancer
5. **Database Mirror**: Maintain queryable DB alongside blockchain for fast queries
6. **Smart Contracts**: Consider Hyperledger Fabric or Ethereum for enterprise blockchain
7. **Event Streaming**: Implement event sourcing pattern for audit trail

### Scaling to Thousands of Accounts

```python
# Database-backed account registry
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine('postgresql://user:pass@localhost/billing')
Session = sessionmaker(bind=engine)

class MeteringService:
    def get_account(self, account_id: str):
        session = Session()
        return session.query(Account).filter_by(account_id=account_id).first()
```

## 📝 Integration with Real Automic

Replace the `AutomicSimulator` class in `api.py` with actual Automic API calls:

```python
class AutomicClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key
    
    def execute_workflow(self, workflow_id: str, parameters: dict) -> str:
        """Execute workflow via Automic API and return job ID"""
        response = requests.post(
            f"{self.base_url}/api/workflows/{workflow_id}/execute",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=parameters
        )
        return response.json()["job_id"]
    
    def get_job_status(self, job_id: str) -> dict:
        """Poll Automic for job completion status"""
        response = requests.get(
            f"{self.base_url}/api/jobs/{job_id}",
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        return response.json()
```

## 🧪 Testing

```bash
# Run system demo
python demo.py

# Start API server
python api.py

# Test API endpoints (in another terminal)
curl http://localhost:8000/health
curl http://localhost:8000/blockchain/info
```

## 📖 Complete User Flow

1. **Customer calls API** to execute workflow
2. **API authenticates** account and validates workflow exists
3. **Automic executes** the workflow
4. **Workflow completes** with status and result code
5. **Metering service validates** if execution is billable
6. **If billable**: Create `UsageEvent` with pricing
7. **Add event** to pending blockchain events
8. **Background miner** creates new block with pending events
9. **Block is hashed** and linked to previous block (proof-of-work)
10. **Event is now immutable** in blockchain
11. **Billing service** aggregates events for invoicing
12. **Chargeback created** for finance system
13. **Audit reports** available with blockchain proof

## 🎓 Reusable Design Patterns

### 1. Event-Driven Billing
```
Event → Validation → Pricing → Ledger → Aggregation → Invoice
```

### 2. Append-Only Ledger
```
Never modify existing blocks → Always append new data → Maintain chain integrity
```

### 3. Source of Truth Hierarchy
```
Blockchain (canonical) → Database (queryable mirror) → Logs (debugging)
```

### 4. Success Criteria Definition
```python
def is_billable(run: WorkflowRun) -> bool:
    return (
        run.status == WorkflowStatus.COMPLETED and
        run.result_code in BILLABLE_SUCCESS_CODES
    )
```

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Blockchain Fundamentals](https://en.wikipedia.org/wiki/Blockchain)
- [Automic Documentation](https://docs.automic.com/)

## 🤝 Contributing

This is a reference implementation. For production use:
1. Replace in-memory storage with persistent databases
2. Implement proper digital signatures (PKI)
3. Add comprehensive error handling
4. Implement rate limiting and API throttling
5. Add authentication/authorization
6. Implement comprehensive logging and monitoring

## 📄 License

MIT License - Feel free to use and modify for your needs.

---

**Built with:** FastAPI, Pydantic, Python 3.12+
