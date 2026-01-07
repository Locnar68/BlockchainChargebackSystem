Write-Host "Starting Blockchain Billing Dashboard..." -ForegroundColor Cyan
Write-Host ""

Set-Location C:\LAB\BlockchainChargebackSystem

# Check if API is already running
$apiRunning = Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -like "*api.py*"}

if (-not $apiRunning) {
    Write-Host "Starting Billing API..." -ForegroundColor Yellow
    Start-Process python -ArgumentList "api.py" -WindowStyle Minimized
    Write-Host "  Waiting for API to start..." -ForegroundColor Gray
    Start-Sleep -Seconds 3
} else {
    Write-Host "✓ API already running" -ForegroundColor Green
}

# Open the dashboard in default browser
Write-Host ""
Write-Host "Opening Ledger Dashboard..." -ForegroundColor Yellow
Start-Process "C:\LAB\BlockchainChargebackSystem\ledger_dashboard.html"

Write-Host ""
Write-Host "✅ Dashboard Launched!" -ForegroundColor Green
Write-Host ""
Write-Host "Dashboard URL: file:///C:/LAB/BlockchainChargebackSystem/ledger_dashboard.html" -ForegroundColor White
Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "The dashboard will auto-refresh every 30 seconds." -ForegroundColor Gray
Write-Host ""
Write-Host "To run demo and populate data:" -ForegroundColor Cyan
Write-Host "  python demo.py" -ForegroundColor White
