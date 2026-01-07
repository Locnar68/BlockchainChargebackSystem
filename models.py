"""
Data models for Automic Blockchain Billing System
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class ServiceTier(str, Enum):
    """Workflow service tiers for pricing"""
    BASIC = "BASIC"
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    ENTERPRISE = "ENTERPRISE"


class WorkflowStatus(str, Enum):
    """Workflow execution status"""
    INITIATED = "INITIATED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"


class ResultCode(str, Enum):
    """Standard Automic result codes (per Automic Automation documentation)"""
    SUCCESS_1900 = "1900"  # ENDED_OK - Normal successful completion
    SUCCESS_1904 = "1904"  # ENDED_ROLLBACKED - Successful with rollback
    ERROR_3001 = "3001"    # Configuration error
    ERROR_3002 = "3002"    # Runtime error
    ERROR_3003 = "3003"    # Timeout error
    ERROR_3004 = "3004"    # Authorization error


# Define which result codes count as billable success
# Per Automic documentation: "Job Execution refers to all jobs with a terminal 
# job state of 1900 ENDED_OK and 1904 ENDED_ROLLBACKED"
BILLABLE_SUCCESS_CODES = {
    ResultCode.SUCCESS_1900,
    ResultCode.SUCCESS_1904
}


class Account(BaseModel):
    """Customer account with billing identity"""
    account_id: str = Field(..., description="Unique account identifier (A, B, C, D, etc.)")
    account_name: str = Field(..., description="Human-readable account name")
    service_tier: ServiceTier = Field(default=ServiceTier.STANDARD)
    billing_email: str
    contract_start: datetime
    is_active: bool = True
    metadata: dict = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "account_id": "A",
                "account_name": "Acme Corporation",
                "service_tier": "PREMIUM",
                "billing_email": "billing@acme.com",
                "contract_start": "2025-01-01T00:00:00Z",
                "is_active": True
            }
        }


class WorkflowDefinition(BaseModel):
    """Definition of an Automic workflow"""
    workflow_id: str = Field(..., description="Unique workflow identifier")
    workflow_name: str
    description: str
    service_tier: ServiceTier
    base_price: float = Field(..., description="Price per successful execution")
    estimated_duration_seconds: int = 300
    
    class Config:
        json_schema_extra = {
            "example": {
                "workflow_id": "WF001",
                "workflow_name": "Data Pipeline ETL",
                "description": "Daily ETL for customer data",
                "service_tier": "STANDARD",
                "base_price": 5.00,
                "estimated_duration_seconds": 600
            }
        }


class WorkflowExecutionRequest(BaseModel):
    """API request to execute a workflow"""
    account_id: str
    workflow_id: str
    parameters: dict = Field(default_factory=dict)
    correlation_id: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "account_id": "A",
                "workflow_id": "WF001",
                "parameters": {"date": "2025-12-27", "region": "US-EAST"},
                "correlation_id": "REQ-2025-12-27-001"
            }
        }


class WorkflowRun(BaseModel):
    """Record of a workflow execution"""
    run_id: UUID = Field(default_factory=uuid4)
    account_id: str
    workflow_id: str
    correlation_id: Optional[str] = None
    status: WorkflowStatus = WorkflowStatus.INITIATED
    result_code: Optional[ResultCode] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    parameters: dict = Field(default_factory=dict)
    error_message: Optional[str] = None
    automic_job_id: Optional[str] = None  # External Automic reference
    
    def is_billable(self) -> bool:
        """Determine if this run qualifies as a billable event"""
        return (
            self.status == WorkflowStatus.COMPLETED and
            self.result_code in BILLABLE_SUCCESS_CODES
        )


class UsageEvent(BaseModel):
    """Billable usage event - the core metering unit"""
    event_id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    account_id: str
    workflow_id: str
    service_tier: ServiceTier
    
    # Outcome details
    result_code: ResultCode
    completed_at: datetime
    duration_seconds: float
    
    # Pricing
    base_price: float
    final_price: float  # After any multipliers/discounts
    pricing_metadata: dict = Field(default_factory=dict)
    
    # Audit trail
    created_at: datetime = Field(default_factory=datetime.utcnow)
    signature: Optional[str] = None  # Digital signature of event payload
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_id": "550e8400-e29b-41d4-a716-446655440000",
                "run_id": "660e8400-e29b-41d4-a716-446655440001",
                "account_id": "A",
                "workflow_id": "WF001",
                "service_tier": "PREMIUM",
                "result_code": "1900",
                "completed_at": "2025-12-27T10:30:00Z",
                "duration_seconds": 625.3,
                "base_price": 5.00,
                "final_price": 7.50,
                "pricing_metadata": {"multiplier": 1.5, "reason": "premium_tier"}
            }
        }


class BlockchainBlock(BaseModel):
    """A block in our append-only ledger"""
    block_number: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    previous_hash: str
    events: List[UsageEvent]
    block_hash: str
    nonce: int = 0
    
    class Config:
        json_schema_extra = {
            "example": {
                "block_number": 42,
                "timestamp": "2025-12-27T10:30:00Z",
                "previous_hash": "0000abc123...",
                "events": [],
                "block_hash": "0000def456...",
                "nonce": 12847
            }
        }


class BillingPeriod(BaseModel):
    """Aggregated billing for an account over a period"""
    account_id: str
    period_start: datetime
    period_end: datetime
    total_executions: int
    billable_executions: int
    total_amount: float
    events: List[UUID] = Field(default_factory=list)  # event_ids
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ChargebackRecord(BaseModel):
    """Internal chargeback record for finance"""
    chargeback_id: UUID = Field(default_factory=uuid4)
    account_id: str
    billing_period: BillingPeriod
    invoice_number: Optional[str] = None
    status: str = "PENDING"  # PENDING, APPROVED, PAID, DISPUTED
    created_at: datetime = Field(default_factory=datetime.utcnow)
