# Script de démarrage du serveur KPMG Backend
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   KPMG Market Analysis - Backend Server" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "🚀 Démarrage du serveur FastAPI..." -ForegroundColor Green
Write-Host ""

# Utiliser la commande qui fonctionne
Set-Location "C:\Users\admin\OneDrive\Documents\S9\PROJET_ENGINEERING\PROJET\kpmg-maquette\backend"
& ".\env_market\Scripts\python.exe" main.py
