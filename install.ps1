Write-Host "Installing Automic Blockchain Billing System Dependencies..." -ForegroundColor Cyan
Write-Host ""

Set-Location C:\LAB\BlockchainChargebackSystem

Write-Host "Installing Python packages..." -ForegroundColor Yellow
pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ INSTALLATION COMPLETE!" -ForegroundColor Green
    Write-Host ""
    Write-Host "System is ready! You can now:" -ForegroundColor Cyan
    Write-Host "  1. python test_system.py   # Run tests" -ForegroundColor White
    Write-Host "  2. python demo.py          # Run demo" -ForegroundColor White
    Write-Host "  3. python api.py           # Start API server" -ForegroundColor White
    Write-Host ""
    Write-Host "API will be available at: http://localhost:8000" -ForegroundColor Green
    Write-Host "Interactive docs at: http://localhost:8000/docs" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "❌ INSTALLATION FAILED" -ForegroundColor Red
    Write-Host "Please check the errors above." -ForegroundColor Yellow
}
