"""
Blockchain Ledger for Tamper-Evident Billable Events
"""
import hashlib
import json
from datetime import datetime
from typing import List, Optional
from models import BlockchainBlock, UsageEvent
import threading


class Blockchain:
    """
    Append-only blockchain ledger for storing billable usage events.
    Each block contains multiple events and is cryptographically linked to previous blocks.
    """
    
    def __init__(self, difficulty: int = 2):
        """
        Initialize blockchain with genesis block
        
        Args:
            difficulty: Number of leading zeros required in block hash (proof-of-work)
        """
        self.chain: List[BlockchainBlock] = []
        self.difficulty = difficulty
        self.pending_events: List[UsageEvent] = []
        self.lock = threading.Lock()
        
        # Create genesis block
        genesis_block = self._create_genesis_block()
        self.chain.append(genesis_block)
    
    def _create_genesis_block(self) -> BlockchainBlock:
        """Create the first block in the chain"""
        genesis = BlockchainBlock(
            block_number=0,
            timestamp=datetime.utcnow(),
            previous_hash="0" * 64,
            events=[],
            block_hash="",
            nonce=0
        )
        genesis.block_hash = self._calculate_hash(genesis)
        return genesis
    
    def _calculate_hash(self, block: BlockchainBlock) -> str:
        """
        Calculate SHA-256 hash of a block
        
        Args:
            block: The block to hash
            
        Returns:
            Hexadecimal hash string
        """
        # Create a deterministic representation of the block
        block_data = {
            "block_number": block.block_number,
            "timestamp": block.timestamp.isoformat(),
            "previous_hash": block.previous_hash,
            "events": [evt.model_dump(mode='json') for evt in block.events],
            "nonce": block.nonce
        }
        
        block_string = json.dumps(block_data, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def _mine_block(self, block: BlockchainBlock) -> BlockchainBlock:
        """
        Proof-of-work: Find a nonce that produces a hash with required difficulty
        
        Args:
            block: Block to mine
            
        Returns:
            Block with valid hash and nonce
        """
        target = "0" * self.difficulty
        
        while not block.block_hash.startswith(target):
            block.nonce += 1
            block.block_hash = self._calculate_hash(block)
        
        return block
    
    def add_event(self, event: UsageEvent) -> bool:
        """
        Add a billable event to pending events
        
        Args:
            event: UsageEvent to add
            
        Returns:
            True if event was added successfully
        """
        with self.lock:
            # Sign the event (in production, use proper digital signatures)
            event.signature = self._sign_event(event)
            self.pending_events.append(event)
            return True
    
    def _sign_event(self, event: UsageEvent) -> str:
        """
        Create a signature for an event (simplified - use proper PKI in production)
        
        Args:
            event: Event to sign
            
        Returns:
            Signature string
        """
        event_data = event.model_dump(mode='json', exclude={'signature'})
        event_string = json.dumps(event_data, sort_keys=True)
        return hashlib.sha256(event_string.encode()).hexdigest()
    
    def mine_pending_events(self, max_events_per_block: int = 100) -> Optional[BlockchainBlock]:
        """
        Create a new block from pending events
        
        Args:
            max_events_per_block: Maximum events to include in one block
            
        Returns:
            The newly mined block, or None if no pending events
        """
        with self.lock:
            if not self.pending_events:
                return None
            
            # Take up to max_events_per_block from pending
            events_to_mine = self.pending_events[:max_events_per_block]
            
            # Create new block
            new_block = BlockchainBlock(
                block_number=len(self.chain),
                timestamp=datetime.utcnow(),
                previous_hash=self.chain[-1].block_hash,
                events=events_to_mine,
                block_hash="",
                nonce=0
            )
            
            # Mine the block (proof-of-work)
            mined_block = self._mine_block(new_block)
            
            # Add to chain
            self.chain.append(mined_block)
            
            # Remove mined events from pending
            self.pending_events = self.pending_events[max_events_per_block:]
            
            return mined_block
    
    def get_latest_block(self) -> BlockchainBlock:
        """Get the most recent block in the chain"""
        return self.chain[-1]
    
    def get_block(self, block_number: int) -> Optional[BlockchainBlock]:
        """
        Get a specific block by number
        
        Args:
            block_number: Block index
            
        Returns:
            Block if found, None otherwise
        """
        if 0 <= block_number < len(self.chain):
            return self.chain[block_number]
        return None
    
    def is_valid(self) -> bool:
        """
        Validate the entire blockchain for tampering
        
        Returns:
            True if chain is valid, False if tampered
        """
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if current block's hash is correct
            recalculated_hash = self._calculate_hash(current_block)
            if current_block.block_hash != recalculated_hash:
                print(f"Block {i} has been tampered with! Hash mismatch.")
                return False
            
            # Check if current block points to previous block
            if current_block.previous_hash != previous_block.block_hash:
                print(f"Block {i} has invalid previous_hash link!")
                return False
            
            # Check proof-of-work
            if not current_block.block_hash.startswith("0" * self.difficulty):
                print(f"Block {i} has invalid proof-of-work!")
                return False
        
        return True
    
    def get_events_for_account(self, account_id: str) -> List[UsageEvent]:
        """
        Retrieve all billable events for a specific account
        
        Args:
            account_id: Account identifier
            
        Returns:
            List of usage events for that account
        """
        events = []
        for block in self.chain:
            for event in block.events:
                if event.account_id == account_id:
                    events.append(event)
        return events
    
    def get_events_in_period(self, account_id: str, start: datetime, end: datetime) -> List[UsageEvent]:
        """
        Get events for an account within a specific time period
        
        Args:
            account_id: Account identifier
            start: Period start datetime
            end: Period end datetime
            
        Returns:
            List of usage events in the period
        """
        events = []
        for block in self.chain:
            for event in block.events:
                if (event.account_id == account_id and 
                    start <= event.completed_at <= end):
                    events.append(event)
        return events
    
    def get_total_events(self) -> int:
        """Get total number of events in the blockchain"""
        return sum(len(block.events) for block in self.chain)
    
    def get_chain_info(self) -> dict:
        """
        Get summary information about the blockchain
        
        Returns:
            Dictionary with chain statistics
        """
        return {
            "total_blocks": len(self.chain),
            "total_events": self.get_total_events(),
            "pending_events": len(self.pending_events),
            "latest_block_hash": self.chain[-1].block_hash,
            "is_valid": self.is_valid(),
            "difficulty": self.difficulty
        }
    
    def export_chain(self) -> List[dict]:
        """
        Export the entire blockchain as JSON-serializable data
        
        Returns:
            List of block dictionaries
        """
        return [block.model_dump(mode='json') for block in self.chain]
    
    def verify_event_signature(self, event: UsageEvent) -> bool:
        """
        Verify that an event's signature is valid
        
        Args:
            event: Event to verify
            
        Returns:
            True if signature is valid
        """
        expected_signature = self._sign_event(event)
        return event.signature == expected_signature


# Global blockchain instance (in production, use proper singleton or DI)
blockchain = Blockchain(difficulty=2)
