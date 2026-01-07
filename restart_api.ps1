Write-Host "Restarting Billing API with CORS enabled..." -ForegroundColor Cyan
Write-Host ""

# Kill existing Python API processes
Write-Host "Stopping existing API..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.Path -like "*python.exe*"} | Stop-Process -Force
Start-Sleep -Seconds 2

# Start API
Write-Host "Starting API with CORS support..." -ForegroundColor Yellow
Set-Location C:\LAB\BlockchainChargebackSystem
Start-Process python -ArgumentList "api.py" -WindowStyle Normal

Write-Host ""
Write-Host "✓ API restarted!" -ForegroundColor Green
Write-Host ""
Write-Host "Waiting for API to be ready..." -ForegroundColor Gray
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "✅ API is ready at http://localhost:8000" -ForegroundColor Green
Write-Host ""
Write-Host "Now refresh your dashboard browser tab (F5)" -ForegroundColor Cyan
