"""
Demo Script - Initialize system and demonstrate blockchain billing
"""
import time
from datetime import datetime, timedelta
import logging

from models import (
    Account, WorkflowDefinition, WorkflowExecutionRequest,
    ServiceTier, WorkflowStatus, ResultCode, WorkflowRun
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


def setup_demo_accounts():
    """Create initial A/B/C/D accounts"""
    accounts = [
        Account(
            account_id="A",
            account_name="Alpha Corporation",
            service_tier=ServiceTier.ENTERPRISE,
            billing_email="billing@alpha.com",
            contract_start=datetime(2025, 1, 1)
        ),
        Account(
            account_id="B",
            account_name="Beta Industries",
            service_tier=ServiceTier.PREMIUM,
            billing_email="billing@beta.com",
            contract_start=datetime(2025, 1, 1)
        ),
        Account(
            account_id="C",
            account_name="Gamma Solutions",
            service_tier=ServiceTier.STANDARD,
            billing_email="billing@gamma.com",
            contract_start=datetime(2025, 2, 1)
        ),
        Account(
            account_id="D",
            account_name="Delta Services",
            service_tier=ServiceTier.BASIC,
            billing_email="billing@delta.com",
            contract_start=datetime(2025, 3, 1)
        )
    ]
    
    for account in accounts:
        metering_service.register_account(account)
    
    logger.info(f"✓ Created {len(accounts)} demo accounts")


def setup_demo_workflows():
    """Create sample workflow definitions"""
    workflows = [
        WorkflowDefinition(
            workflow_id="WF001",
            workflow_name="Daily ETL Pipeline",
            description="Extract, Transform, Load for customer data",
            service_tier=ServiceTier.STANDARD,
            base_price=5.00,
            estimated_duration_seconds=600
        ),
        WorkflowDefinition(
            workflow_id="WF002",
            workflow_name="Backup & Archive",
            description="Automated backup and archival process",
            service_tier=ServiceTier.BASIC,
            base_price=2.00,
            estimated_duration_seconds=300
        ),
        WorkflowDefinition(
            workflow_id="WF003",
            workflow_name="Real-time Analytics",
            description="Real-time data analytics pipeline",
            service_tier=ServiceTier.PREMIUM,
            base_price=10.00,
            estimated_duration_seconds=900
        ),
        WorkflowDefinition(
            workflow_id="WF004",
            workflow_name="ML Model Training",
            description="Machine learning model training workflow",
            service_tier=ServiceTier.ENTERPRISE,
            base_price=25.00,
            estimated_duration_seconds=3600
        )
    ]
    
    for workflow in workflows:
        metering_service.register_workflow(workflow)
    
    logger.info(f"✓ Created {len(workflows)} demo workflows")


def simulate_workflow_executions(num_executions: int = 50):
    """
    Simulate workflow executions across different accounts
    
    Args:
        num_executions: Number of workflow runs to simulate
    """
    import random
    
    accounts = ["A", "B", "C", "D"]
    workflows = ["WF001", "WF002", "WF003", "WF004"]
    
    logger.info(f"Simulating {num_executions} workflow executions...")
    
    successful_runs = 0
    failed_runs = 0
    
    for i in range(num_executions):
        # Random account and workflow
        account_id = random.choice(accounts)
        workflow_id = random.choice(workflows)
        
        # Get workflow definition
        workflow = metering_service.get_workflow(workflow_id)
        
        # Create workflow run
        run = WorkflowRun(
            account_id=account_id,
            workflow_id=workflow_id,
            status=WorkflowStatus.INITIATED,
            automic_job_id=f"AUTO-{i:05d}"
        )
        
        # Simulate execution (90% success rate)
        success = random.random() < 0.9
        
        if success:
            run.status = WorkflowStatus.COMPLETED
            run.result_code = random.choice([ResultCode.SUCCESS_1900, ResultCode.SUCCESS_1904])
            run.duration_seconds = random.uniform(
                workflow.estimated_duration_seconds * 0.5,
                workflow.estimated_duration_seconds * 1.2
            )
            successful_runs += 1
        else:
            run.status = WorkflowStatus.FAILED
            run.result_code = random.choice([
                ResultCode.ERROR_3001, ResultCode.ERROR_3002, ResultCode.ERROR_3003
            ])
            run.duration_seconds = random.uniform(10, 100)
            run.error_message = "Simulated error"
            failed_runs += 1
        
        run.completed_at = datetime.utcnow() - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23)
        )
        
        # Process through metering service
        event = metering_service.process_workflow_completion(run)
        
        # Mine blocks periodically (every 10 events)
        if (i + 1) % 10 == 0:
            mined = blockchain.mine_pending_events(max_events_per_block=10)
            if mined:
                logger.info(f"  → Mined block {mined.block_number} with {len(mined.events)} events")
    
    # Mine any remaining events
    while len(blockchain.pending_events) > 0:
        mined = blockchain.mine_pending_events(max_events_per_block=10)
        if mined:
            logger.info(f"  → Mined block {mined.block_number} with {len(mined.events)} events")
    
    logger.info(
        f"✓ Simulation complete: {successful_runs} successful, {failed_runs} failed"
    )


def demonstrate_billing():
    """Demonstrate billing and chargeback generation"""
    logger.info("\n" + "="*60)
    logger.info("BILLING DEMONSTRATION")
    logger.info("="*60)
    
    # Generate billing for each account
    period_start = datetime.utcnow() - timedelta(days=30)
    period_end = datetime.utcnow()
    
    for account_id in ["A", "B", "C", "D"]:
        logger.info(f"\nAccount {account_id}:")
        
        # Get statistics
        stats = metering_service.get_account_statistics(account_id)
        logger.info(f"  Total executions: {stats['total_executions']}")
        logger.info(f"  Total charges: ${stats['total_amount']:.2f}")
        
        if stats['total_executions'] > 0:
            # Generate billing period
            billing = billing_service.generate_billing_period(
                account_id, period_start, period_end
            )
            
            if billing:
                logger.info(f"  Billable executions: {billing.billable_executions}")
                logger.info(f"  Period total: ${billing.total_amount:.2f}")
                
                # Create chargeback
                chargeback = billing_service.create_chargeback(
                    account_id, period_start, period_end,
                    invoice_number=f"INV-2025-{account_id}"
                )
                logger.info(f"  Chargeback ID: {chargeback.chargeback_id}")
                logger.info(f"  Status: {chargeback.status}")


def demonstrate_audit_trail():
    """Demonstrate blockchain audit trail and validation"""
    logger.info("\n" + "="*60)
    logger.info("AUDIT TRAIL DEMONSTRATION")
    logger.info("="*60)
    
    # Blockchain validation
    is_valid = blockchain.is_valid()
    logger.info(f"\nBlockchain valid: {is_valid}")
    logger.info(f"Total blocks: {len(blockchain.chain)}")
    logger.info(f"Total events: {blockchain.get_total_events()}")
    
    # Show recent blocks
    logger.info("\nRecent blocks:")
    for i in range(max(0, len(blockchain.chain) - 3), len(blockchain.chain)):
        block = blockchain.chain[i]
        logger.info(
            f"  Block {block.block_number}: {len(block.events)} events, "
            f"hash: {block.block_hash[:16]}..."
        )
    
    # Generate audit report for Account A
    period_start = datetime.utcnow() - timedelta(days=30)
    period_end = datetime.utcnow()
    
    logger.info("\nGenerating audit report for Account A...")
    audit = billing_service.export_audit_report("A", period_start, period_end)
    
    logger.info(f"  Events audited: {audit['audit_report']['summary']['total_events']}")
    logger.info(f"  Total amount: ${audit['audit_report']['summary']['total_amount']:.2f}")
    logger.info(f"  Blockchain validated: {audit['audit_report']['summary']['blockchain_validated']}")
    
    # Show sample event with blockchain proof
    if audit['audit_report']['events']:
        sample_event = audit['audit_report']['events'][0]
        logger.info(f"\nSample event with blockchain proof:")
        logger.info(f"  Event ID: {sample_event['event_id']}")
        logger.info(f"  Workflow: {sample_event['workflow_id']}")
        logger.info(f"  Price: ${sample_event['final_price']:.2f}")
        logger.info(f"  Block: {sample_event['blockchain_proof']['block_number']}")
        logger.info(f"  Verified: {sample_event['blockchain_proof']['verified']}")


def demonstrate_tamper_detection():
    """Demonstrate blockchain tamper detection"""
    logger.info("\n" + "="*60)
    logger.info("TAMPER DETECTION DEMONSTRATION")
    logger.info("="*60)
    
    # First verify chain is valid
    logger.info("\nInitial blockchain validation:")
    logger.info(f"  Valid: {blockchain.is_valid()}")
    
    # Attempt to tamper with a block (if chain has enough blocks)
    if len(blockchain.chain) > 2:
        logger.info("\nAttempting to tamper with block 1...")
        
        # Save original
        original_hash = blockchain.chain[1].block_hash
        original_event_count = len(blockchain.chain[1].events)
        
        # Tamper with the block
        if blockchain.chain[1].events:
            logger.info(f"  Original event price: ${blockchain.chain[1].events[0].final_price:.2f}")
            blockchain.chain[1].events[0].final_price = 9999.99
            logger.info(f"  Tampered event price: ${blockchain.chain[1].events[0].final_price:.2f}")
        
        # Verify chain again
        logger.info("\nBlockchain validation after tampering:")
        is_valid = blockchain.is_valid()
        logger.info(f"  Valid: {is_valid}")
        
        if not is_valid:
            logger.info("  ✓ Tampering detected successfully!")
        
        # Restore original
        if blockchain.chain[1].events:
            blockchain.chain[1].events[0].final_price = blockchain.chain[1].events[0].base_price
        
        logger.info("\nBlockchain restored and validated:")
        logger.info(f"  Valid: {blockchain.is_valid()}")


def main():
    """Run complete demonstration"""
    logger.info("\n" + "="*60)
    logger.info("AUTOMIC BLOCKCHAIN BILLING SYSTEM - DEMO")
    logger.info("="*60)
    
    # Setup
    logger.info("\n[1/6] Setting up demo accounts...")
    setup_demo_accounts()
    
    logger.info("\n[2/6] Setting up demo workflows...")
    setup_demo_workflows()
    
    logger.info("\n[3/6] Simulating workflow executions...")
    simulate_workflow_executions(num_executions=50)
    
    logger.info("\n[4/6] Demonstrating billing...")
    demonstrate_billing()
    
    logger.info("\n[5/6] Demonstrating audit trail...")
    demonstrate_audit_trail()
    
    logger.info("\n[6/6] Demonstrating tamper detection...")
    demonstrate_tamper_detection()
    
    # Final summary
    logger.info("\n" + "="*60)
    logger.info("DEMO COMPLETE")
    logger.info("="*60)
    logger.info(f"Blockchain: {len(blockchain.chain)} blocks, {blockchain.get_total_events()} events")
    logger.info(f"Accounts: {len(metering_service.accounts_cache)}")
    logger.info(f"Workflows: {len(metering_service.workflows_cache)}")
    logger.info(f"Chargebacks: {len(billing_service.chargebacks)}")
    logger.info("\nAPI Server: Run 'python api.py' to start REST API on http://localhost:8000")
    logger.info("API Docs: http://localhost:8000/docs")


if __name__ == "__main__":
    main()
