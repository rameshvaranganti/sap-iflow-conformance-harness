# One-time setup: run from this folder in PowerShell:  .\setup-git.ps1
# Initializes Git with the GitHub noreply identity and makes the first commit.
# Delete this file afterwards if you do not want it in the repository.
$ErrorActionPreference = "Stop"
if (-not (Test-Path .git)) { git init -b main }
git config user.name  "Ramesh Varanganti"
git config user.email "246743030+rameshvaranganti@users.noreply.github.com"
Write-Host "Author:" (git config user.name) "<$(git config user.email)>"
git add .
git status
Write-Host "`nReview the list above, then run:"
Write-Host '  git commit -m "Initial scaffold: README, license, citation, CI, specifications"'
