"""
Metering Service - Validates workflow completions and creates billable events
"""
from datetime import datetime
from typing import Optional, Dict
from uuid import UUID
import logging

from models import (
    WorkflowRun, UsageEvent, Account, WorkflowDefinition,
    ServiceTier, WorkflowStatus, BILLABLE_SUCCESS_CODES
)
from blockchain import blockchain

logger = logging.getLogger(__name__)


class PricingEngine:
    """
    Handles pricing calculation with tier-based multipliers and volume discounts
    """
    
    # Tier-based pricing multipliers
    TIER_MULTIPLIERS = {
        ServiceTier.BASIC: 1.0,
        ServiceTier.STANDARD: 1.0,
        ServiceTier.PREMIUM: 1.5,
        ServiceTier.ENTERPRISE: 2.0
    }
    
    # Volume discount thresholds (executions per month)
    VOLUME_DISCOUNTS = [
        (1000, 0.0),    # 0-999: no discount
        (5000, 0.05),   # 1000-4999: 5% discount
        (10000, 0.10),  # 5000-9999: 10% discount
        (float('inf'), 0.15)  # 10000+: 15% discount
    ]
    
    def calculate_price(
        self, 
        base_price: float,
        service_tier: ServiceTier,
        account_monthly_volume: int = 0,
        duration_seconds: Optional[float] = None,
        workflow_sla_seconds: Optional[int] = None
    ) -> tuple[float, dict]:
        """
        Calculate final price with multipliers and discounts
        
        Args:
            base_price: Base price per execution
            service_tier: Account's service tier
            account_monthly_volume: Number of executions this month (for volume discount)
            duration_seconds: Actual execution time
            workflow_sla_seconds: Expected execution time (for SLA penalty/bonus)
            
        Returns:
            Tuple of (final_price, pricing_metadata)
        """
        metadata = {
            "base_price": base_price,
            "tier": service_tier.value,
            "multipliers_applied": []
        }
        
        # Start with base price
        final_price = base_price
        
        # Apply tier multiplier
        tier_multiplier = self.TIER_MULTIPLIERS.get(service_tier, 1.0)
        if tier_multiplier != 1.0:
            final_price *= tier_multiplier
            metadata["multipliers_applied"].append({
                "type": "tier",
                "value": tier_multiplier,
                "reason": f"{service_tier.value}_tier"
            })
        
        # Apply volume discount
        discount_rate = 0.0
        for threshold, rate in self.VOLUME_DISCOUNTS:
            if account_monthly_volume < threshold:
                discount_rate = rate
                break
        
        if discount_rate > 0:
            discount_amount = final_price * discount_rate
            final_price -= discount_amount
            metadata["multipliers_applied"].append({
                "type": "volume_discount",
                "value": -discount_rate,
                "reason": f"{account_monthly_volume}_executions_this_month"
            })
        
        # Apply SLA adjustment (optional)
        if duration_seconds and workflow_sla_seconds:
            if duration_seconds > workflow_sla_seconds * 1.5:
                # Workflow took 50% longer than expected - no charge
                final_price = 0
                metadata["multipliers_applied"].append({
                    "type": "sla_credit",
                    "value": 0,
                    "reason": "exceeded_sla_by_50_percent"
                })
            elif duration_seconds < workflow_sla_seconds * 0.5:
                # Workflow completed in half the time - 10% bonus charge
                final_price *= 1.1
                metadata["multipliers_applied"].append({
                    "type": "efficiency_bonus",
                    "value": 1.1,
                    "reason": "completed_under_half_sla"
                })
        
        metadata["final_price"] = round(final_price, 2)
        return round(final_price, 2), metadata


class MeteringService:
    """
    Core metering service that processes workflow completions and creates billable events
    """
    
    def __init__(self):
        self.pricing_engine = PricingEngine()
        # In production, these would be in a database
        self.accounts_cache: Dict[str, Account] = {}
        self.workflows_cache: Dict[str, WorkflowDefinition] = {}
        self.monthly_volumes: Dict[str, int] = {}  # account_id -> count this month
    
    def register_account(self, account: Account):
        """Register a customer account"""
        self.accounts_cache[account.account_id] = account
        logger.info(f"Registered account: {account.account_id} - {account.account_name}")
    
    def register_workflow(self, workflow: WorkflowDefinition):
        """Register a workflow definition"""
        self.workflows_cache[workflow.workflow_id] = workflow
        logger.info(f"Registered workflow: {workflow.workflow_id} - {workflow.workflow_name}")
    
    def get_account(self, account_id: str) -> Optional[Account]:
        """Get account by ID"""
        return self.accounts_cache.get(account_id)
    
    def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        """Get workflow definition by ID"""
        return self.workflows_cache.get(workflow_id)
    
    def process_workflow_completion(self, run: WorkflowRun) -> Optional[UsageEvent]:
        """
        Process a completed workflow run and create a billable event if eligible
        
        Args:
            run: The completed workflow run
            
        Returns:
            UsageEvent if billable, None otherwise
        """
        logger.info(f"Processing workflow run {run.run_id} for account {run.account_id}")
        
        # Validate account exists
        account = self.get_account(run.account_id)
        if not account:
            logger.error(f"Account {run.account_id} not found")
            return None
        
        if not account.is_active:
            logger.warning(f"Account {run.account_id} is inactive - not billing")
            return None
        
        # Validate workflow exists
        workflow = self.get_workflow(run.workflow_id)
        if not workflow:
            logger.error(f"Workflow {run.workflow_id} not found")
            return None
        
        # Check if this run is billable
        if not run.is_billable():
            logger.info(
                f"Run {run.run_id} is not billable: "
                f"status={run.status}, result_code={run.result_code}"
            )
            return None
        
        # Get monthly volume for this account (for volume discounting)
        monthly_volume = self.monthly_volumes.get(run.account_id, 0)
        
        # Calculate pricing
        final_price, pricing_metadata = self.pricing_engine.calculate_price(
            base_price=workflow.base_price,
            service_tier=account.service_tier,
            account_monthly_volume=monthly_volume,
            duration_seconds=run.duration_seconds,
            workflow_sla_seconds=workflow.estimated_duration_seconds
        )
        
        # Create billable usage event
        event = UsageEvent(
            run_id=run.run_id,
            account_id=run.account_id,
            workflow_id=run.workflow_id,
            service_tier=account.service_tier,
            result_code=run.result_code,
            completed_at=run.completed_at,
            duration_seconds=run.duration_seconds,
            base_price=workflow.base_price,
            final_price=final_price,
            pricing_metadata=pricing_metadata
        )
        
        # Add to blockchain
        blockchain.add_event(event)
        
        # Update monthly volume
        self.monthly_volumes[run.account_id] = monthly_volume + 1
        
        logger.info(
            f"Created billable event {event.event_id} for account {run.account_id}: "
            f"${final_price} (base: ${workflow.base_price})"
        )
        
        return event
    
    def get_account_statistics(self, account_id: str) -> dict:
        """
        Get usage statistics for an account from the blockchain
        
        Args:
            account_id: Account identifier
            
        Returns:
            Dictionary with statistics
        """
        events = blockchain.get_events_for_account(account_id)
        
        if not events:
            return {
                "account_id": account_id,
                "total_executions": 0,
                "total_amount": 0.0,
                "events": []
            }
        
        total_amount = sum(evt.final_price for evt in events)
        
        # Group by workflow
        workflow_breakdown = {}
        for evt in events:
            if evt.workflow_id not in workflow_breakdown:
                workflow_breakdown[evt.workflow_id] = {
                    "workflow_id": evt.workflow_id,
                    "executions": 0,
                    "total_amount": 0.0
                }
            workflow_breakdown[evt.workflow_id]["executions"] += 1
            workflow_breakdown[evt.workflow_id]["total_amount"] += evt.final_price
        
        return {
            "account_id": account_id,
            "total_executions": len(events),
            "total_amount": round(total_amount, 2),
            "workflow_breakdown": list(workflow_breakdown.values()),
            "earliest_event": min(evt.completed_at for evt in events).isoformat(),
            "latest_event": max(evt.completed_at for evt in events).isoformat()
        }
    
    def reset_monthly_volumes(self):
        """Reset monthly volume counters (call at start of each billing period)"""
        self.monthly_volumes.clear()
        logger.info("Reset monthly volume counters")


# Global metering service instance
metering_service = MeteringService()
