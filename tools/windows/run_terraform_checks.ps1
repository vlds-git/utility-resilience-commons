# AR-01 / AR-01-LR - Terraform offline checks on Windows (no cloud account, no credentials).
#
# Uso (PowerShell, nesta pasta):
#   powershell -ExecutionPolicy Bypass -File .\run_terraform_checks.ps1
#   powershell -ExecutionPolicy Bypass -File .\run_terraform_checks.ps1 -Terraform "C:\caminho\terraform.exe"
#   powershell -ExecutionPolicy Bypass -File .\run_terraform_checks.ps1 -TerraformDir "C:\pasta" [-Version 1.13.5] [-ListOnly]
#
# Etapas por raiz (6 raizes):
#   1. fmt -check
#   2. providers lock -platform=windows_amd64 -platform=linux_amd64

#      oficiais, confere assinatura/hashes do registry e acrescenta os hashes h1 de Windows e Linux.
#      Nao muda versoes de provider. Use -SkipLock para pular.
#   3. init -backend=false -lockfile=readonly   (falha se o pacote nao bater com o lockfile)
#   4. verificacao: lockfile precisa ter >= 2 hashes h1 (senao validate falharia de novo)
#   5. validate
#   6. test (mock providers: nenhuma API de nuvem chamada, nenhum recurso criado)
# Resultados: .\terraform-results-<UTC>\ (um log por etapa + summary.csv). Nao altera nenhum .tf.
param(
  [string]$Terraform = "terraform",
  [string]$TerraformDir = "",
  [string]$Version = "1.13.5",
  [switch]$ListOnly,
  [switch]$SkipLock
)
$ErrorActionPreference = "Continue"
Write-Host "run_terraform_checks.ps1 v1.0.0"

if ($TerraformDir) {
  if (-not (Test-Path $TerraformDir)) { Write-Error "Pasta nao encontrada: $TerraformDir"; exit 2 }
  $found = @()
  foreach ($exe in Get-ChildItem -Path $TerraformDir -Recurse -File -Filter "terraform*.exe" -ErrorAction SilentlyContinue) {
    $first = ((& $exe.FullName version) 2>&1 | Select-Object -First 1 | Out-String).Trim()
    $v = if ($first -match "Terraform v(\d+\.\d+\.\d+)") { $Matches[1] } else { "desconhecida" }
    $found += [pscustomobject]@{ versao = $v; caminho = $exe.FullName }
  }
  if ($found.Count -eq 0) { Write-Error "Nenhum terraform*.exe em $TerraformDir"; exit 2 }
  $found | Sort-Object versao | Format-Table -AutoSize | Out-String | Write-Host
  if ($ListOnly) { exit 0 }
  $pick = $found | Where-Object { $_.versao -eq $Version } | Select-Object -First 1
  if (-not $pick) { Write-Error "Nenhum binario com a versao $Version."; exit 3 }
  $Terraform = $pick.caminho
}

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Join-Path $here "utility-resilience-commons"
foreach ($cand in @($here, (Split-Path -Parent $here), (Split-Path -Parent (Split-Path -Parent $here)))) {
  if (Test-Path (Join-Path $cand "packages\AR-01")) { $repo = $cand; break }
}
if (-not (Test-Path (Join-Path $repo "packages\AR-01"))) { Write-Error "Repositorio nao encontrado (procure packages\AR-01 ao lado ou acima do script)."; exit 2 }
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$out = Join-Path $repo "terraform-results-$stamp"
New-Item -ItemType Directory -Path $out | Out-Null

$verText = (& $Terraform version) 2>&1 | Out-String
$verText | Set-Content -Encoding utf8 (Join-Path $out "terraform-version.txt")
Write-Host $verText
if ($verText -notmatch "Terraform v1\.13\.5") { Write-Warning "As raizes exigem required_version = 1.13.5." }

function Run-Step($dir, $tag, $name, $tfArgs) {
  $log = Join-Path $out "$tag-$name.log"
  Push-Location $dir
  $start = Get-Date
  & $Terraform @tfArgs *> $log
  $code = $LASTEXITCODE
  Pop-Location
  $status = if ($code -eq 0) { "PASS" } else { "FAIL" }
  $secs = [math]::Round(((Get-Date) - $start).TotalSeconds, 1)
  Write-Host ("  {0,-10} {1} (exit {2}, {3}s)" -f $name, $status, $code, $secs)
  return [pscustomobject]@{ step = $name; status = $status; exit_code = $code; seconds = $secs; log = (Split-Path -Leaf $log) }
}

$roots = @(
  "packages\AR-01\iac\azure", "packages\AR-01\iac\aws", "packages\AR-01\iac\google",
  "packages\AR-01-LR\iac\azure", "packages\AR-01-LR\iac\aws", "packages\AR-01-LR\iac\google"
)
$rows = @()
foreach ($r in $roots) {
  $dir = Join-Path $repo $r
  $tag = ($r -replace "packages\\", "" -replace "\\iac\\", "-" -replace "\\", "-")
  Write-Host "=== $r"
  $res = @()
  $res += Run-Step $dir $tag "fmt" @("fmt", "-check", "-recursive", "-no-color")
  $blocked = $null
  if (-not $SkipLock) {
    $lock = Run-Step $dir $tag "lock" @("providers", "lock", "-platform=windows_amd64", "-platform=linux_amd64", "-no-color")
    $res += $lock
    if ($lock.status -ne "PASS") { $blocked = "lock failed" }
  }
  if (-not $blocked) {
    $init = Run-Step $dir $tag "init" @("init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color")
    $res += $init
    if ($init.status -ne "PASS") { $blocked = "init failed" }
  }
  if (-not $blocked) {
    $h1 = (Select-String -Path (Join-Path $dir ".terraform.lock.hcl") -Pattern '"h1:' -AllMatches).Count
    $ok = $h1 -ge 2
    Write-Host ("  {0,-10} {1} ({2} hashes h1 no lockfile)" -f "lockcheck", $(if ($ok) { "PASS" } else { "FAIL" }), $h1)
    $res += [pscustomobject]@{ step = "lockcheck"; status = $(if ($ok) { "PASS" } else { "FAIL" }); exit_code = ""; seconds = ""; log = "$h1 h1 hashes" }
    if (-not $ok) { $blocked = "lockfile still lacks Windows hash" }
  }
  if ($blocked) {
    Write-Host "  validate/test SKIPPED ($blocked) - ver logs acima"
    $res += [pscustomobject]@{ step = "validate"; status = "SKIPPED ($blocked)"; exit_code = ""; seconds = ""; log = "" }
    $res += [pscustomobject]@{ step = "test"; status = "SKIPPED ($blocked)"; exit_code = ""; seconds = ""; log = "" }
  } else {
    $res += Run-Step $dir $tag "validate" @("validate", "-no-color")
    $res += Run-Step $dir $tag "test" @("test", "-no-color")
  }
  foreach ($x in $res) { $x | Add-Member -NotePropertyName root -NotePropertyValue $r; $rows += $x }
}
$rows | Select-Object root, step, status, exit_code, seconds, log | Export-Csv -NoTypeInformation -Encoding utf8 (Join-Path $out "summary.csv")
Write-Host ""
Write-Host "Resumo: $(Join-Path $out 'summary.csv')"
