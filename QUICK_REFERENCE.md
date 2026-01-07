# Automic Blockchain Billing - Quick Reference Guide

## 🎯 Core Concept

**Problem**: Need tamper-evident, auditable billing for Automic workflow executions  
**Solution**: Blockchain-based append-only ledger that stores signed billable events  
**Result**: Immutable chargeback records with cryptographic proof

## 📊 System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     Customer Account                         │
│              (A, B, C, D... thousands)                       │
└──────────────┬───────────────────────────────────────────────┘
               │
               │ POST /workflows/WF001/execute
               ▼
┌──────────────────────────────────────────────────────────────┐
│                      API Gateway                             │
│  • Authenticate account                                      │
│  • Validate workflow exists                                  │
│  • Route to Automic                                          │
└──────────────┬───────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────────┐
│                   Automic Workflow Engine                    │
│  • Executes workflow                                         │
│  • Returns: status, result_code, duration                    │
└──────────────┬───────────────────────────────────────────────┘
               │
               │ Completion event
               ▼
┌──────────────────────────────────────────────────────────────┐
│                   Metering Service                           │
│  ✓ Validate success criteria                                │
│    - status == COMPLETED                                     │
│    - result_code IN [1900, 1904]                            │
│  ✓ Calculate pricing (tier × base_price - discounts)        │
│  ✓ Create UsageEvent                                         │
│  ✓ Sign event with SHA-256                                   │
└──────────────┬───────────────────────────────────────────────┘
               │
               │ Add signed event
               ▼
┌──────────────────────────────────────────────────────────────┐
│              Blockchain Ledger (Append-Only)                 │
│  • Events accumulate in pending queue                        │
│  • Mining process creates new blocks                         │
│  • Each block links to previous (hash chain)                 │
│  • Proof-of-work ensures tamper resistance                   │
└──────────────┬───────────────────────────────────────────────┘
               │
               │ Query events by account/period
               ▼
┌──────────────────────────────────────────────────────────────┐
│                   Billing Service                            │
│  • Aggregate events per account                             │
│  • Apply pricing rules                                       │
│  • Generate invoices                                         │
│  • Create chargeback records                                 │
│  • Export audit reports with blockchain proof                │
└──────────────────────────────────────────────────────────────┘
```

## 🔑 Key Data Models

### Account (NFT-like Identity Token)
```python
{
  "account_id": "A",
  "account_name": "Acme Corporation",
  "service_tier": "PREMIUM",        # Affects pricing multiplier
  "billing_email": "billing@acme.com",
  "is_active": true
}
```

### WorkflowDefinition
```python
{
  "workflow_id": "WF001",
  "workflow_name": "Daily ETL Pipeline",
  "base_price": 5.00,               # Base cost per execution
  "estimated_duration_seconds": 600
}
```

### UsageEvent (The Billable Unit)
```python
{
  "event_id": "550e8400-...",
  "run_id": "660e8400-...",
  "account_id": "A",
  "workflow_id": "WF001",
  "result_code": "1900",            # ENDED_OK
  "completed_at": "2025-12-27T10:30:00Z",
  "base_price": 5.00,
  "final_price": 7.50,              # After tier multiplier (1.5x)
  "signature": "a7f5d9e..."         # SHA-256 hash for verification
}
```

### BlockchainBlock
```python
{
  "block_number": 42,
  "previous_hash": "0000abc123...", # Links to parent
  "events": [UsageEvent, ...],      # Up to 100 events
  "block_hash": "0000def456...",    # Proof-of-work (difficulty=2)
  "nonce": 12847,
  "timestamp": "2025-12-27T10:30:00Z"
}
```

## ✅ Billable Event Criteria

An event is billable when **ALL** conditions are met:

```python
def is_billable(run: WorkflowRun) -> bool:
    return (
        run.status == WorkflowStatus.COMPLETED and
        run.result_code in [ResultCode.SUCCESS_1900, ResultCode.SUCCESS_1904] and
        account.is_active and
        workflow exists
    )
```

**Failed runs are logged but NOT billed** (ERROR_3001, ERROR_3002, etc.)

## 💰 Pricing Formula

```
final_price = base_price × tier_multiplier × (1 - volume_discount) ± sla_adjustment

Where:
  tier_multiplier:
    BASIC       = 1.0x
    STANDARD    = 1.0x
    PREMIUM     = 1.5x
    ENTERPRISE  = 2.0x
  
  volume_discount (by monthly executions):
    0-999       = 0%
    1000-4999   = 5%
    5000-9999   = 10%
    10000+      = 15%
  
  sla_adjustment:
    >50% over SLA   = -100% (no charge)
    <50% under SLA  = +10% (efficiency bonus)
```

## 🔐 Security & Integrity

### Event Signature
```python
signature = SHA256(event_data_without_signature)
# Verifies event hasn't been tampered with
```

### Blockchain Validation
```python
blockchain.is_valid()
# Checks:
# 1. Each block's hash is correct
# 2. Each block links to previous block
# 3. Proof-of-work is satisfied (hash starts with "00")
# 4. Event signatures are valid
```

### Tamper Detection
```
If ANY block is modified:
  → Hash changes
  → Chain breaks (next block's previous_hash no longer matches)
  → is_valid() returns False
  → Tampering detected!
```

## 🚀 API Quick Examples

### Execute Workflow (Creates Billable Event)
```bash
curl -X POST http://localhost:8000/workflows/WF001/execute \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "A",
    "workflow_id": "WF001",
    "parameters": {"date": "2025-12-27"}
  }'

Response:
{
  "run_id": "...",
  "status": "COMPLETED",
  "result_code": "1009",
  "billable": true,
  "billing": {
    "event_id": "...",
    "final_price": 7.50
  }
}
```

### Get Account Statistics
```bash
curl http://localhost:8000/accounts/A/statistics

Response:
{
  "account_id": "A",
  "total_executions": 45,
  "total_amount": 337.50,
  "workflow_breakdown": [
    {"workflow_id": "WF001", "executions": 25, "total_amount": 187.50},
    {"workflow_id": "WF002", "executions": 20, "total_amount": 150.00}
  ]
}
```

### Generate Billing Report
```bash
curl -X POST http://localhost:8000/billing/generate/A

Response:
{
  "account_id": "A",
  "period_start": "2025-12-01T00:00:00Z",
  "period_end": "2025-12-31T23:59:59Z",
  "billable_executions": 45,
  "total_amount": 337.50
}
```

### Create Chargeback
```bash
curl -X POST "http://localhost:8000/billing/chargeback/A?invoice_number=INV-2025-A"

Response:
{
  "chargeback_id": "...",
  "account_id": "A",
  "billing_period": {...},
  "status": "PENDING"
}
```

### Validate Blockchain
```bash
curl http://localhost:8000/blockchain/validate

Response:
{
  "valid": true,
  "total_blocks": 42,
  "total_events": 337
}
```

### Query Events
```bash
curl "http://localhost:8000/events?account_id=A&limit=10"

Response:
{
  "total": 45,
  "events": [
    {
      "event_id": "...",
      "workflow_id": "WF001",
      "final_price": 7.50,
      "completed_at": "2025-12-27T10:30:00Z"
    },
    ...
  ]
}
```

## 🔄 Workflow Lifecycle

```
1. Customer → POST /workflows/WF001/execute
2. API validates account + workflow
3. Automic executes workflow
4. Workflow completes with status + result_code
5. Metering service checks: is_billable()?
6. If billable:
   a. Calculate final_price (with tier/discounts)
   b. Create UsageEvent
   c. Sign event (SHA-256)
   d. Add to pending blockchain events
7. Background miner creates block every N events
8. Block is hashed and linked to chain
9. Event is now IMMUTABLE
10. Billing service queries events for invoicing
```

## 📈 Scaling to Production

### Current Demo Limitations
- In-memory blockchain (no persistence)
- Synchronous API calls
- Single instance

### Production Recommendations
```
1. Storage: PostgreSQL/CockroachDB for blockchain persistence
2. Message Queue: Kafka for async event processing
3. Caching: Redis for account/workflow lookups
4. Load Balancing: Multiple API instances
5. Database Mirror: Queryable DB alongside blockchain
6. Smart Contracts: Hyperledger Fabric or Ethereum
7. Monitoring: Prometheus + Grafana
8. Rate Limiting: Protect API endpoints
```

## 🧪 Testing

```bash
# Run unit tests
python test_system.py

# Run demo
python demo.py

# Start API server
python api.py

# Access API docs
http://localhost:8000/docs
```

## 🎓 Key Takeaways

1. **Blockchain = Append-Only Ledger**: Never modify, only append
2. **Source of Truth**: Blockchain is canonical, not logs
3. **Success Criteria**: Precisely defined (COMPLETED + result_code [1900 ENDED_OK, 1904 ENDED_ROLLBACKED])
4. **Event-First**: Store event data/hashes, not executable code
5. **NFT-like Identity**: Each account has unique billing token
6. **Tamper Detection**: Any modification breaks chain validation
7. **Audit Trail**: Every event has blockchain proof (block #, hash, signature)

## 📞 Support

- Interactive API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`
- Blockchain Info: `http://localhost:8000/blockchain/info`
