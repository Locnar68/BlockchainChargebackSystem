Write-Host "Running Automic Blockchain Billing System Tests..." -ForegroundColor Cyan
Write-Host ""

Set-Location C:\LAB\BlockchainChargebackSystem

Write-Host "Step 1: Running unit tests..." -ForegroundColor Yellow
python test_system.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ ALL TESTS PASSED!" -ForegroundColor Green
    Write-Host ""
    Write-Host "System Status:" -ForegroundColor Cyan
    Write-Host "  ✓ Result codes updated to 1900 (ENDED_OK) and 1904 (ENDED_ROLLBACKED)" -ForegroundColor Green
    Write-Host "  ✓ All 10 unit tests passing" -ForegroundColor Green
    Write-Host "  ✓ Blockchain validation working" -ForegroundColor Green
    Write-Host "  ✓ Tamper detection functional" -ForegroundColor Green
    Write-Host "  ✓ Billing calculations correct" -ForegroundColor Green
    Write-Host ""
    Write-Host "Ready to use! Try:" -ForegroundColor Cyan
    Write-Host "  python demo.py    # Run full demonstration" -ForegroundColor White
    Write-Host "  python api.py     # Start REST API server" -ForegroundColor White
} else {
    Write-Host ""
    Write-Host "❌ TESTS FAILED" -ForegroundColor Red
    Write-Host "Please review the errors above." -ForegroundColor Yellow
}
