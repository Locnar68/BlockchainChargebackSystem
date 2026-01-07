"""
FastAPI Application - API Gateway for Automic Workflow Billing
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from typing import List, Optional
import logging
from uuid import UUID, uuid4

from models import (
    Account, WorkflowDefinition, WorkflowExecutionRequest, WorkflowRun,
    WorkflowStatus, ResultCode, UsageEvent, BillingPeriod
)
from metering import metering_service
from blockchain import blockchain
from billing import billing_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Automic Blockchain Billing API",
    description="Blockchain-based billable event tracking for Automic workflows",
    version="1.0.0"
)

# Enable CORS for local HTML file access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (use specific origins in production)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Simulated Automic integration (in production, this would call actual Automic API)
class AutomicSimulator:
    """Simulates Automic workflow execution"""
    
    def execute_workflow(
        self, 
        account_id: str, 
        workflow_id: str, 
        parameters: dict
    ) -> WorkflowRun:
        """
        Simulate workflow execution by Automic
        
        Args:
            account_id: Customer account
            workflow_id: Workflow to execute
            parameters: Workflow parameters
            
        Returns:
            WorkflowRun object with simulated results
        """
        # Create initial run record
        run = WorkflowRun(
            account_id=account_id,
            workflow_id=workflow_id,
            parameters=parameters,
            status=WorkflowStatus.INITIATED,
            automic_job_id=f"AUTOMIC-{uuid4().hex[:8]}"
        )
        
        logger.info(
            f"[AUTOMIC] Started workflow {workflow_id} for account {account_id} "
            f"(Job ID: {run.automic_job_id})"
        )
        
        # Simulate workflow execution (in reality, this would be async)
        # For demo purposes, we'll simulate instant completion
        import random
        import time
        
        # Simulate some processing time
        duration = random.uniform(5, 15)
        time.sleep(0.1)  # Small delay for demo
        
        # 90% success rate
        success = random.random() < 0.9
        
        if success:
            run.status = WorkflowStatus.COMPLETED
            run.result_code = random.choice([ResultCode.SUCCESS_1900, ResultCode.SUCCESS_1904])
            run.completed_at = datetime.utcnow()
            run.duration_seconds = duration
            logger.info(
                f"[AUTOMIC] Workflow completed successfully: {run.automic_job_id} "
                f"({run.result_code})"
            )
        else:
            run.status = WorkflowStatus.FAILED
            run.result_code = random.choice([
                ResultCode.ERROR_3001, ResultCode.ERROR_3002, ResultCode.ERROR_3003
            ])
            run.completed_at = datetime.utcnow()
            run.duration_seconds = duration
            run.error_message = "Simulated error for demo purposes"
            logger.warning(
                f"[AUTOMIC] Workflow failed: {run.automic_job_id} ({run.result_code})"
            )
        
        return run


automic_simulator = AutomicSimulator()


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
def root():
    """API root endpoint"""
    return {
        "service": "Automic Blockchain Billing API",
        "version": "1.0.0",
        "blockchain_info": blockchain.get_chain_info()
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    chain_valid = blockchain.is_valid()
    return {
        "status": "healthy" if chain_valid else "degraded",
        "blockchain_valid": chain_valid,
        "total_blocks": len(blockchain.chain),
        "total_events": blockchain.get_total_events(),
        "pending_events": len(blockchain.pending_events)
    }


# ============================================================================
# Account Management
# ============================================================================

@app.post("/accounts", status_code=status.HTTP_201_CREATED)
def create_account(account: Account):
    """Register a new customer account"""
    metering_service.register_account(account)
    return {
        "message": f"Account {account.account_id} registered successfully",
        "account": account.model_dump()
    }


@app.get("/accounts/{account_id}")
def get_account(account_id: str):
    """Get account details"""
    account = metering_service.get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    return account.model_dump()


@app.get("/accounts/{account_id}/statistics")
def get_account_statistics(account_id: str):
    """Get usage statistics for an account"""
    account = metering_service.get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    return metering_service.get_account_statistics(account_id)


# ============================================================================
# Workflow Management
# ============================================================================

@app.post("/workflows", status_code=status.HTTP_201_CREATED)
def create_workflow(workflow: WorkflowDefinition):
    """Register a new workflow definition"""
    metering_service.register_workflow(workflow)
    return {
        "message": f"Workflow {workflow.workflow_id} registered successfully",
        "workflow": workflow.model_dump()
    }


@app.get("/workflows/{workflow_id}")
def get_workflow(workflow_id: str):
    """Get workflow definition"""
    workflow = metering_service.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return workflow.model_dump()


# ============================================================================
# Workflow Execution (Core Billable Event Creation)
# ============================================================================

@app.post("/workflows/{workflow_id}/execute")
def execute_workflow(
    workflow_id: str,
    request: WorkflowExecutionRequest,
    background_tasks: BackgroundTasks
):
    """
    Execute an Automic workflow and create billable events
    
    This is the main entry point that:
    1. Authenticates the account
    2. Triggers Automic workflow execution
    3. Captures completion and creates metered event
    4. Records to blockchain ledger
    """
    # Validate account
    account = metering_service.get_account(request.account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {request.account_id} not found")
    
    if not account.is_active:
        raise HTTPException(status_code=403, detail=f"Account {request.account_id} is inactive")
    
    # Validate workflow
    workflow = metering_service.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    
    # Execute workflow via Automic (simulated)
    run = automic_simulator.execute_workflow(
        account_id=request.account_id,
        workflow_id=workflow_id,
        parameters=request.parameters
    )
    
    # Process completion and create billable event
    event = metering_service.process_workflow_completion(run)
    
    # Schedule blockchain mining in background
    background_tasks.add_task(mine_pending_events)
    
    # Build response
    response = {
        "run_id": str(run.run_id),
        "automic_job_id": run.automic_job_id,
        "status": run.status.value,
        "result_code": run.result_code.value if run.result_code else None,
        "duration_seconds": run.duration_seconds,
        "billable": event is not None
    }
    
    if event:
        response["billing"] = {
            "event_id": str(event.event_id),
            "base_price": event.base_price,
            "final_price": event.final_price,
            "pricing_metadata": event.pricing_metadata
        }
    
    return response


# ============================================================================
# Blockchain & Events
# ============================================================================

@app.get("/blockchain/info")
def get_blockchain_info():
    """Get blockchain statistics"""
    return blockchain.get_chain_info()


@app.get("/blockchain/blocks")
def get_blocks(start: int = 0, limit: int = 10):
    """Get blockchain blocks"""
    end = min(start + limit, len(blockchain.chain))
    blocks = blockchain.chain[start:end]
    return {
        "total_blocks": len(blockchain.chain),
        "start": start,
        "count": len(blocks),
        "blocks": [block.model_dump() for block in blocks]
    }


@app.get("/blockchain/blocks/{block_number}")
def get_block(block_number: int):
    """Get a specific block"""
    block = blockchain.get_block(block_number)
    if not block:
        raise HTTPException(status_code=404, detail=f"Block {block_number} not found")
    return block.model_dump()


@app.post("/blockchain/mine")
def mine_blocks(background_tasks: BackgroundTasks):
    """Manually trigger blockchain mining"""
    background_tasks.add_task(mine_pending_events)
    return {
        "message": "Mining started",
        "pending_events": len(blockchain.pending_events)
    }


@app.get("/blockchain/validate")
def validate_blockchain():
    """Validate blockchain integrity"""
    is_valid = blockchain.is_valid()
    return {
        "valid": is_valid,
        "total_blocks": len(blockchain.chain),
        "total_events": blockchain.get_total_events()
    }


@app.get("/events")
def get_events(
    account_id: Optional[str] = None,
    workflow_id: Optional[str] = None,
    limit: int = 100
):
    """
    Query billable events
    
    Args:
        account_id: Filter by account
        workflow_id: Filter by workflow
        limit: Maximum events to return
    """
    all_events = []
    for block in blockchain.chain:
        all_events.extend(block.events)
    
    # Filter
    if account_id:
        all_events = [e for e in all_events if e.account_id == account_id]
    if workflow_id:
        all_events = [e for e in all_events if e.workflow_id == workflow_id]
    
    # Sort by completion time (newest first)
    all_events.sort(key=lambda e: e.completed_at, reverse=True)
    
    return {
        "total": len(all_events),
        "events": [evt.model_dump() for evt in all_events[:limit]]
    }


# ============================================================================
# Billing & Chargebacks
# ============================================================================

@app.post("/billing/generate/{account_id}")
def generate_billing(
    account_id: str,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None
):
    """Generate billing report for an account"""
    account = metering_service.get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    # Default to current month if not specified
    if not period_start:
        period_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if not period_end:
        period_end = datetime.utcnow()
    
    billing = billing_service.generate_billing_period(account_id, period_start, period_end)
    
    if not billing:
        return {
            "message": "No billable events in period",
            "account_id": account_id,
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat()
        }
    
    return billing.model_dump()


@app.post("/billing/chargeback/{account_id}")
def create_chargeback(
    account_id: str,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None,
    invoice_number: Optional[str] = None
):
    """Create internal chargeback record"""
    account = metering_service.get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    # Default to current month if not specified
    if not period_start:
        period_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if not period_end:
        period_end = datetime.utcnow()
    
    chargeback = billing_service.create_chargeback(
        account_id, 
        period_start, 
        period_end,
        invoice_number
    )
    
    if not chargeback:
        raise HTTPException(
            status_code=400,
            detail="No billable events found for period"
        )
    
    return chargeback.model_dump()


# ============================================================================
# Background Tasks
# ============================================================================

def mine_pending_events():
    """Background task to mine pending events into blocks"""
    if len(blockchain.pending_events) > 0:
        logger.info(f"Mining {len(blockchain.pending_events)} pending events...")
        block = blockchain.mine_pending_events(max_events_per_block=100)
        if block:
            logger.info(
                f"Mined block {block.block_number} with {len(block.events)} events. "
                f"Hash: {block.block_hash}"
            )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
