"""
API Demo Script - Populates the API with data via HTTP requests
This creates real data in the running API that the dashboard can see
"""
import requests
import time
import random
from datetime import datetime

API_BASE = "http://localhost:8000"

def create_account(account_id, name, tier):
    """Create an account via API"""
    data = {
        "account_id": account_id,
        "account_name": name,
        "service_tier": tier,
        "billing_email": f"billing@{name.lower().replace(' ', '')}.com",
        "contract_start": "2025-01-01T00:00:00Z",
        "is_active": True
    }
    response = requests.post(f"{API_BASE}/accounts", json=data)
    if response.status_code in [200, 201]:
        print(f"✓ Created account {account_id} - {name}")
    else:
        print(f"✗ Failed to create account {account_id}: {response.text}")

def create_workflow(workflow_id, name, tier, price):
    """Create a workflow via API"""
    data = {
        "workflow_id": workflow_id,
        "workflow_name": name,
        "description": f"Demo workflow: {name}",
        "service_tier": tier,
        "base_price": price,
        "estimated_duration_seconds": 600
    }
    response = requests.post(f"{API_BASE}/workflows", json=data)
    if response.status_code in [200, 201]:
        print(f"✓ Created workflow {workflow_id} - {name}")
    else:
        print(f"✗ Failed to create workflow {workflow_id}: {response.text}")

def execute_workflow(account_id, workflow_id, run_number):
    """Execute a workflow via API"""
    data = {
        "account_id": account_id,
        "workflow_id": workflow_id,
        "parameters": {
            "run_number": run_number,
            "demo": True
        }
    }
    response = requests.post(f"{API_BASE}/workflows/{workflow_id}/execute", json=data)
    if response.status_code in [200, 201]:
        result = response.json()
        if result.get("billable"):
            price = result["billing"]["final_price"]
            print(f"  ✓ Billable: ${price:.2f} - Account {account_id}, Workflow {workflow_id}")
        else:
            print(f"  ○ Failed: Account {account_id}, Workflow {workflow_id}")
        return result
    else:
        print(f"  ✗ Error executing workflow: {response.text}")
        return None

def main():
    print("="*60)
    print("AUTOMIC BLOCKCHAIN BILLING - API DEMO")
    print("="*60)
    print()
    
    # Check if API is running
    try:
        response = requests.get(f"{API_BASE}/blockchain/info", timeout=5)
        info = response.json()
        print(f"✓ Connected to API")
        print(f"  Current blockchain: {info['total_blocks']} blocks, {info['total_events']} events")
        print()
    except Exception as e:
        print(f"✗ Cannot connect to API at {API_BASE}")
        print(f"  Make sure to run: python api.py")
        print(f"  Error: {e}")
        return
    
    # Step 1: Create Accounts
    print("[1/4] Creating accounts...")
    create_account("A", "Alpha Corporation", "ENTERPRISE")
    create_account("B", "Beta Industries", "PREMIUM")
    create_account("C", "Gamma Solutions", "STANDARD")
    create_account("D", "Delta Services", "BASIC")
    print()
    
    # Step 2: Create Workflows
    print("[2/4] Creating workflows...")
    create_workflow("WF001", "Daily ETL Pipeline", "STANDARD", 5.00)
    create_workflow("WF002", "Backup & Archive", "BASIC", 2.00)
    create_workflow("WF003", "Real-time Analytics", "PREMIUM", 10.00)
    create_workflow("WF004", "ML Model Training", "ENTERPRISE", 25.00)
    print()
    
    # Step 3: Execute Workflows
    print("[3/4] Executing workflows (50 runs)...")
    accounts = ["A", "B", "C", "D"]
    workflows = ["WF001", "WF002", "WF003", "WF004"]
    
    successful = 0
    failed = 0
    
    for i in range(50):
        account = random.choice(accounts)
        workflow = random.choice(workflows)
        
        result = execute_workflow(account, workflow, i+1)
        if result and result.get("billable"):
            successful += 1
        else:
            failed += 1
        
        # Small delay to avoid overwhelming the API
        time.sleep(0.1)
    
    print()
    print(f"Execution summary: {successful} successful, {failed} failed")
    print()
    
    # Step 4: Show Results
    print("[4/4] Fetching results...")
    
    # Get blockchain info
    response = requests.get(f"{API_BASE}/blockchain/info")
    info = response.json()
    print(f"✓ Blockchain: {info['total_blocks']} blocks, {info['total_events']} events")
    
    # Get account statistics
    print()
    print("Account Summary:")
    total_revenue = 0
    for account_id in accounts:
        try:
            response = requests.get(f"{API_BASE}/accounts/{account_id}/statistics")
            stats = response.json()
            print(f"  Account {account_id}: {stats['total_executions']} executions, ${stats['total_amount']:.2f}")
            total_revenue += stats['total_amount']
        except:
            pass
    
    print()
    print(f"Total Revenue: ${total_revenue:.2f}")
    print()
    
    print("="*60)
    print("✅ DEMO COMPLETE!")
    print("="*60)
    print()
    print("Now refresh your dashboard to see the data!")
    print("Dashboard: file:///C:/LAB/BlockchainChargebackSystem/ledger_dashboard.html")
    print("API Docs: http://localhost:8000/docs")
    print()

if __name__ == "__main__":
    main()
