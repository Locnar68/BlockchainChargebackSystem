"""
Unit Tests - Verify core system components
"""
from datetime import datetime, timedelta
from models import (
    Account, WorkflowDefinition, WorkflowRun,
    ServiceTier, WorkflowStatus, ResultCode,
    UsageEvent, BILLABLE_SUCCESS_CODES
)
from blockchain import Blockchain
from metering import MeteringService, PricingEngine


def test_billable_success_codes():
    """Verify billable result codes are correctly defined"""
    assert ResultCode.SUCCESS_1900 in BILLABLE_SUCCESS_CODES
    assert ResultCode.SUCCESS_1904 in BILLABLE_SUCCESS_CODES
    assert ResultCode.ERROR_3001 not in BILLABLE_SUCCESS_CODES


def test_workflow_run_is_billable():
    """Test billable criteria logic"""
    # Successful run should be billable
    run = WorkflowRun(
        account_id="A",
        workflow_id="WF001",
        status=WorkflowStatus.COMPLETED,
        result_code=ResultCode.SUCCESS_1900,
        completed_at=datetime.utcnow(),
        duration_seconds=100.0
    )
    assert run.is_billable() == True
    
    # Failed run should not be billable
    run_failed = WorkflowRun(
        account_id="A",
        workflow_id="WF001",
        status=WorkflowStatus.FAILED,
        result_code=ResultCode.ERROR_3001,
        completed_at=datetime.utcnow(),
        duration_seconds=50.0
    )
    assert run_failed.is_billable() == False


def test_pricing_engine_tier_multiplier():
    """Test tier-based pricing multipliers"""
    engine = PricingEngine()
    
    # BASIC tier (1.0x)
    price, metadata = engine.calculate_price(10.0, ServiceTier.BASIC)
    assert price == 10.0
    
    # PREMIUM tier (1.5x)
    price, metadata = engine.calculate_price(10.0, ServiceTier.PREMIUM)
    assert price == 15.0
    
    # ENTERPRISE tier (2.0x)
    price, metadata = engine.calculate_price(10.0, ServiceTier.ENTERPRISE)
    assert price == 20.0


def test_pricing_engine_volume_discount():
    """Test volume-based discounts"""
    engine = PricingEngine()
    
    # No discount (under 1000)
    price, _ = engine.calculate_price(10.0, ServiceTier.BASIC, account_monthly_volume=500)
    assert price == 10.0
    
    # 5% discount (1000-4999)
    price, _ = engine.calculate_price(10.0, ServiceTier.BASIC, account_monthly_volume=2000)
    assert price == 9.5
    
    # 10% discount (5000-9999)
    price, _ = engine.calculate_price(10.0, ServiceTier.BASIC, account_monthly_volume=7000)
    assert price == 9.0
    
    # 15% discount (10000+)
    price, _ = engine.calculate_price(10.0, ServiceTier.BASIC, account_monthly_volume=15000)
    assert price == 8.5


def test_blockchain_genesis_block():
    """Test genesis block creation"""
    chain = Blockchain(difficulty=1)
    assert len(chain.chain) == 1
    assert chain.chain[0].block_number == 0
    assert chain.chain[0].previous_hash == "0" * 64


def test_blockchain_add_event():
    """Test adding events to blockchain"""
    chain = Blockchain(difficulty=1)
    
    event = UsageEvent(
        run_id="550e8400-e29b-41d4-a716-446655440000",
        account_id="A",
        workflow_id="WF001",
        service_tier=ServiceTier.STANDARD,
        result_code=ResultCode.SUCCESS_1900,
        completed_at=datetime.utcnow(),
        duration_seconds=100.0,
        base_price=5.0,
        final_price=5.0
    )
    
    assert chain.add_event(event) == True
    assert len(chain.pending_events) == 1


def test_blockchain_mining():
    """Test blockchain mining and block creation"""
    chain = Blockchain(difficulty=2)
    
    # Add some events
    for i in range(5):
        event = UsageEvent(
            run_id=f"550e8400-e29b-41d4-a716-44665544000{i}",
            account_id="A",
            workflow_id="WF001",
            service_tier=ServiceTier.STANDARD,
            result_code=ResultCode.SUCCESS_1900,
            completed_at=datetime.utcnow(),
            duration_seconds=100.0,
            base_price=5.0,
            final_price=5.0
        )
        chain.add_event(event)
    
    # Mine block
    block = chain.mine_pending_events(max_events_per_block=10)
    
    assert block is not None
    assert len(block.events) == 5
    assert len(chain.chain) == 2
    assert len(chain.pending_events) == 0
    assert block.block_hash.startswith("00")  # Difficulty = 2


def test_blockchain_validation():
    """Test blockchain tamper detection"""
    chain = Blockchain(difficulty=2)
    
    # Add and mine events
    event = UsageEvent(
        run_id="550e8400-e29b-41d4-a716-446655440000",
        account_id="A",
        workflow_id="WF001",
        service_tier=ServiceTier.STANDARD,
        result_code=ResultCode.SUCCESS_1900,
        completed_at=datetime.utcnow(),
        duration_seconds=100.0,
        base_price=5.0,
        final_price=5.0
    )
    chain.add_event(event)
    chain.mine_pending_events()
    
    # Chain should be valid
    assert chain.is_valid() == True
    
    # Tamper with block
    if len(chain.chain) > 1 and chain.chain[1].events:
        chain.chain[1].events[0].final_price = 9999.0
    
    # Chain should now be invalid
    assert chain.is_valid() == False


def test_metering_service_process_completion():
    """Test metering service creates billable events correctly"""
    service = MeteringService()
    
    # Register account and workflow
    account = Account(
        account_id="TEST",
        account_name="Test Account",
        service_tier=ServiceTier.PREMIUM,
        billing_email="test@test.com",
        contract_start=datetime.utcnow()
    )
    service.register_account(account)
    
    workflow = WorkflowDefinition(
        workflow_id="WF_TEST",
        workflow_name="Test Workflow",
        description="Test",
        service_tier=ServiceTier.STANDARD,
        base_price=10.0,
        estimated_duration_seconds=300
    )
    service.register_workflow(workflow)
    
    # Create successful run
    run = WorkflowRun(
        account_id="TEST",
        workflow_id="WF_TEST",
        status=WorkflowStatus.COMPLETED,
        result_code=ResultCode.SUCCESS_1900,
        completed_at=datetime.utcnow(),
        duration_seconds=250.0
    )
    
    # Process completion
    event = service.process_workflow_completion(run)
    
    assert event is not None
    assert event.account_id == "TEST"
    assert event.workflow_id == "WF_TEST"
    assert event.base_price == 10.0
    assert event.final_price == 15.0  # PREMIUM tier = 1.5x multiplier


def test_event_signature():
    """Test event signature generation and verification"""
    chain = Blockchain(difficulty=1)
    
    event = UsageEvent(
        run_id="550e8400-e29b-41d4-a716-446655440000",
        account_id="A",
        workflow_id="WF001",
        service_tier=ServiceTier.STANDARD,
        result_code=ResultCode.SUCCESS_1900,
        completed_at=datetime.utcnow(),
        duration_seconds=100.0,
        base_price=5.0,
        final_price=5.0
    )
    
    # Add event (which signs it)
    chain.add_event(event)
    
    # Signature should be set
    assert event.signature is not None
    assert len(event.signature) == 64  # SHA-256 hex digest
    
    # Verify signature
    assert chain.verify_event_signature(event) == True
    
    # Tamper with event
    event.final_price = 9999.0
    
    # Signature should no longer match
    assert chain.verify_event_signature(event) == False


if __name__ == "__main__":
    print("Running tests...")
    
    test_billable_success_codes()
    print("✓ Billable success codes test passed")
    
    test_workflow_run_is_billable()
    print("✓ Workflow run billable criteria test passed")
    
    test_pricing_engine_tier_multiplier()
    print("✓ Pricing engine tier multiplier test passed")
    
    test_pricing_engine_volume_discount()
    print("✓ Pricing engine volume discount test passed")
    
    test_blockchain_genesis_block()
    print("✓ Blockchain genesis block test passed")
    
    test_blockchain_add_event()
    print("✓ Blockchain add event test passed")
    
    test_blockchain_mining()
    print("✓ Blockchain mining test passed")
    
    test_blockchain_validation()
    print("✓ Blockchain validation test passed")
    
    test_metering_service_process_completion()
    print("✓ Metering service test passed")
    
    test_event_signature()
    print("✓ Event signature test passed")
    
    print("\n✅ All tests passed!")
