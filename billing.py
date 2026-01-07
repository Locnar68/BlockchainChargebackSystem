"""
Billing Service - Generates invoices and chargeback records from blockchain events
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
import logging

from models import BillingPeriod, ChargebackRecord, UsageEvent
from blockchain import blockchain

logger = logging.getLogger(__name__)


class BillingService:
    """
    Service for aggregating billable events and creating finance records
    """
    
    def __init__(self):
        self.chargebacks: List[ChargebackRecord] = []
    
    def generate_billing_period(
        self,
        account_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Optional[BillingPeriod]:
        """
        Generate a billing summary for an account over a time period
        
        Args:
            account_id: Account to bill
            period_start: Start of billing period
            period_end: End of billing period
            
        Returns:
            BillingPeriod with aggregated charges, or None if no events
        """
        logger.info(
            f"Generating billing for account {account_id} "
            f"from {period_start} to {period_end}"
        )
        
        # Get all events for this account in the period from blockchain
        events = blockchain.get_events_in_period(account_id, period_start, period_end)
        
        if not events:
            logger.info(f"No events found for account {account_id} in period")
            return None
        
        # Calculate totals
        total_amount = sum(evt.final_price for evt in events)
        event_ids = [evt.event_id for evt in events]
        
        billing_period = BillingPeriod(
            account_id=account_id,
            period_start=period_start,
            period_end=period_end,
            total_executions=len(events),
            billable_executions=len(events),  # All events in blockchain are billable
            total_amount=round(total_amount, 2),
            events=event_ids
        )
        
        logger.info(
            f"Generated billing for {account_id}: "
            f"{billing_period.billable_executions} executions, "
            f"${billing_period.total_amount}"
        )
        
        return billing_period
    
    def create_chargeback(
        self,
        account_id: str,
        period_start: datetime,
        period_end: datetime,
        invoice_number: Optional[str] = None,
        auto_approve: bool = False
    ) -> Optional[ChargebackRecord]:
        """
        Create an internal chargeback record for finance
        
        Args:
            account_id: Account to chargeback
            period_start: Start of billing period
            period_end: End of billing period
            invoice_number: Optional invoice reference
            auto_approve: Whether to auto-approve the chargeback
            
        Returns:
            ChargebackRecord, or None if no billable events
        """
        # Generate billing period first
        billing_period = self.generate_billing_period(
            account_id, period_start, period_end
        )
        
        if not billing_period:
            return None
        
        # Create chargeback record
        chargeback = ChargebackRecord(
            account_id=account_id,
            billing_period=billing_period,
            invoice_number=invoice_number,
            status="APPROVED" if auto_approve else "PENDING"
        )
        
        self.chargebacks.append(chargeback)
        
        logger.info(
            f"Created chargeback {chargeback.chargeback_id} for account {account_id}: "
            f"${billing_period.total_amount} ({chargeback.status})"
        )
        
        return chargeback
    
    def get_chargeback(self, chargeback_id: UUID) -> Optional[ChargebackRecord]:
        """Get a chargeback record by ID"""
        for cb in self.chargebacks:
            if cb.chargeback_id == chargeback_id:
                return cb
        return None
    
    def approve_chargeback(self, chargeback_id: UUID) -> bool:
        """Approve a pending chargeback"""
        chargeback = self.get_chargeback(chargeback_id)
        if not chargeback:
            return False
        
        if chargeback.status == "PENDING":
            chargeback.status = "APPROVED"
            logger.info(f"Approved chargeback {chargeback_id}")
            return True
        
        return False
    
    def dispute_chargeback(self, chargeback_id: UUID, reason: str) -> bool:
        """Mark a chargeback as disputed"""
        chargeback = self.get_chargeback(chargeback_id)
        if not chargeback:
            return False
        
        chargeback.status = "DISPUTED"
        logger.warning(f"Chargeback {chargeback_id} disputed: {reason}")
        return True
    
    def get_all_chargebacks(self, account_id: Optional[str] = None) -> List[ChargebackRecord]:
        """Get all chargebacks, optionally filtered by account"""
        if account_id:
            return [cb for cb in self.chargebacks if cb.account_id == account_id]
        return self.chargebacks
    
    def generate_invoice_data(self, billing_period: BillingPeriod) -> dict:
        """
        Generate detailed invoice data from a billing period
        
        Args:
            billing_period: Billing period to invoice
            
        Returns:
            Dictionary with invoice details
        """
        # Get the actual events from blockchain
        events = []
        for block in blockchain.chain:
            for event in block.events:
                if event.event_id in billing_period.events:
                    events.append(event)
        
        # Group by workflow for line items
        line_items = {}
        for event in events:
            if event.workflow_id not in line_items:
                line_items[event.workflow_id] = {
                    "workflow_id": event.workflow_id,
                    "description": f"Workflow {event.workflow_id} executions",
                    "quantity": 0,
                    "unit_price": event.base_price,
                    "subtotal": 0.0,
                    "executions": []
                }
            
            line_items[event.workflow_id]["quantity"] += 1
            line_items[event.workflow_id]["subtotal"] += event.final_price
            line_items[event.workflow_id]["executions"].append({
                "event_id": str(event.event_id),
                "run_id": str(event.run_id),
                "completed_at": event.completed_at.isoformat(),
                "price": event.final_price,
                "result_code": event.result_code.value
            })
        
        # Round subtotals
        for item in line_items.values():
            item["subtotal"] = round(item["subtotal"], 2)
        
        return {
            "account_id": billing_period.account_id,
            "billing_period": {
                "start": billing_period.period_start.isoformat(),
                "end": billing_period.period_end.isoformat()
            },
            "summary": {
                "total_executions": billing_period.total_executions,
                "billable_executions": billing_period.billable_executions,
                "total_amount": billing_period.total_amount
            },
            "line_items": list(line_items.values()),
            "generated_at": billing_period.generated_at.isoformat()
        }
    
    def export_audit_report(
        self,
        account_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> dict:
        """
        Generate a detailed audit report with blockchain proof
        
        This can be used for dispute resolution or external audits
        
        Args:
            account_id: Account to audit
            period_start: Audit period start
            period_end: Audit period end
            
        Returns:
            Dictionary with full audit trail
        """
        events = blockchain.get_events_in_period(account_id, period_start, period_end)
        
        # Build audit trail with blockchain proof
        event_details = []
        for event in events:
            # Find which block contains this event
            block_number = None
            block_hash = None
            for block in blockchain.chain:
                if any(e.event_id == event.event_id for e in block.events):
                    block_number = block.block_number
                    block_hash = block.block_hash
                    break
            
            event_details.append({
                "event_id": str(event.event_id),
                "run_id": str(event.run_id),
                "workflow_id": event.workflow_id,
                "completed_at": event.completed_at.isoformat(),
                "result_code": event.result_code.value,
                "duration_seconds": event.duration_seconds,
                "base_price": event.base_price,
                "final_price": event.final_price,
                "pricing_metadata": event.pricing_metadata,
                "event_signature": event.signature,
                "blockchain_proof": {
                    "block_number": block_number,
                    "block_hash": block_hash,
                    "verified": blockchain.verify_event_signature(event)
                }
            })
        
        total_amount = sum(evt.final_price for evt in events)
        
        return {
            "audit_report": {
                "account_id": account_id,
                "period": {
                    "start": period_start.isoformat(),
                    "end": period_end.isoformat()
                },
                "summary": {
                    "total_events": len(events),
                    "total_amount": round(total_amount, 2),
                    "blockchain_validated": blockchain.is_valid()
                },
                "events": event_details,
                "blockchain_info": {
                    "total_blocks": len(blockchain.chain),
                    "chain_valid": blockchain.is_valid(),
                    "latest_block_hash": blockchain.get_latest_block().block_hash
                },
                "generated_at": datetime.utcnow().isoformat()
            }
        }


# Global billing service instance
billing_service = BillingService()
