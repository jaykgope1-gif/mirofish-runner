<#
Runs the MT5 Strategy Tester from the command line for Session Breakout EA, then prints the key results.

What it does, on the Windows PC where MetaTrader 5 is installed:
  1. Finds the terminal's data folder (File > Open Data Folder in MT5).
  2. Puts SessionBreakoutEA.ex5 in MQL5\Experts. It copies build\SessionBreakoutEA.ex5 if that file exists,
     otherwise it compiles MQL5\Experts\SessionBreakoutEA.mq5 with the MetaEditor next to terminal64.exe.
  3. Copies presets\*.set to MQL5\Profiles\Tester.
  4. Runs one test per symbol: H1, "Every tick based on real ticks" (Model=4), the last 2 years,
     10,000 USD deposit, 1:100 leverage, using the matching preset.
  5. Reads each HTML report and prints net profit, profit factor, drawdown, trades and history quality.

Before running: close MetaTrader 5, and make sure it was last logged in to a broker account (a demo is fine)
that offers XAUUSD and EURUSD. The tester downloads real tick history from that broker.
The first run can take a long time while it downloads two years of ticks.

Run from the repository folder:
  powershell -ExecutionPolicy Bypass -File session-breakout-ea\tools\backtest\run_backtests.ps1
Options:
  -Terminal "D:\MT5\terminal64.exe"   if MT5 is not installed in the default folder
  -DataDir  "C:\...\Terminal\ABC123"  if the data folder is not found automatically
  -SymbolSuffix ".m"                  if your broker names symbols like XAUUSD.m
#>
param(
  [string]$Terminal = "C:\Program Files\MetaTrader 5\terminal64.exe",
  [string]$DataDir = "",
  [int]$Years = 2,
  [int]$Deposit = 10000,
  [string]$Currency = "USD",
  [int]$Leverage = 100,
  [string]$SymbolSuffix = ""
)
$ErrorActionPreference = "Stop"

$EaRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)   # ...\session-breakout-ea
$EaName = "SessionBreakoutEA"
$Jobs = @(
  @{ Symbol = "XAUUSD"; Preset = "SessionBreakout_XAUUSD.set" },
  @{ Symbol = "EURUSD"; Preset = "SessionBreakout_EURUSD.set" }
)

# --- terminal and data folder -------------------------------------------------
if (-not (Test-Path $Terminal)) { throw "terminal64.exe not found at '$Terminal'. Pass -Terminal with its full path." }
$InstallDir = Split-Path -Parent $Terminal

$running = Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $Terminal }
if ($running) { throw "MetaTrader 5 is running from '$InstallDir'. Close it, then run this script again." }

if (-not $DataDir) {
  $root = Join-Path $env:APPDATA "MetaQuotes\Terminal"
  foreach ($origin in Get-ChildItem -Path $root -Filter origin.txt -Recurse -Depth 1 -ErrorAction SilentlyContinue) {
    $path = (Get-Content -Raw $origin.FullName).Trim()
    if ($path.TrimEnd('\') -ieq $InstallDir.TrimEnd('\')) { $DataDir = $origin.DirectoryName; break }
  }
  if (-not $DataDir -and (Test-Path (Join-Path $InstallDir "MQL5\Experts"))) { $DataDir = $InstallDir }  # portable install
  if (-not $DataDir) { throw "Could not find the data folder. In MT5 use File > Open Data Folder and pass that path with -DataDir." }
}
Write-Host "Terminal:    $Terminal"
Write-Host "Data folder: $DataDir"

# --- EA -------------------------------------------------------------------------
$Experts = Join-Path $DataDir "MQL5\Experts"
$BuiltEx5 = Join-Path $EaRoot "build\$EaName.ex5"
if (Test-Path $BuiltEx5) {
  Copy-Item $BuiltEx5 $Experts -Force
  Write-Host "Copied build\$EaName.ex5 to MQL5\Experts"
} else {
  $MetaEditor = Join-Path $InstallDir "MetaEditor64.exe"
  if (-not (Test-Path $MetaEditor)) { throw "build\$EaName.ex5 is missing and MetaEditor64.exe was not found in '$InstallDir'." }
  $src = Join-Path $Experts "$EaName.mq5"
  $log = Join-Path $Experts "$EaName.compile.log"
  Copy-Item (Join-Path $EaRoot "MQL5\Experts\$EaName.mq5") $src -Force
  Remove-Item (Join-Path $Experts "$EaName.ex5"), $log -ErrorAction SilentlyContinue
  Write-Host "build\$EaName.ex5 is not in the repository, compiling the .mq5 with MetaEditor..."
  Start-Process -FilePath $MetaEditor -ArgumentList "/compile:`"$src`"", "/log:`"$log`"" -Wait
  $result = (Get-Content $log -ErrorAction SilentlyContinue | Select-String "Result:") -join ""
  Write-Host "  $result"
  if (-not (Test-Path (Join-Path $Experts "$EaName.ex5"))) { throw "Compile failed. See $log" }
}

# --- presets --------------------------------------------------------------------
$TesterProfiles = Join-Path $DataDir "MQL5\Profiles\Tester"
New-Item -ItemType Directory -Force $TesterProfiles | Out-Null
Copy-Item (Join-Path $EaRoot "presets\*.set") $TesterProfiles -Force
Write-Host "Copied presets to MQL5\Profiles\Tester"

# --- tests ----------------------------------------------------------------------
$To = (Get-Date).Date
$From = $To.AddYears(-$Years)
$ReportDir = Join-Path $DataDir "SessionBreakoutReports"
New-Item -ItemType Directory -Force $ReportDir | Out-Null

$Labels = @(
  "Initial Deposit", "Total Net Profit", "Gross Profit", "Gross Loss", "Profit Factor", "Expected Payoff",
  "Recovery Factor", "Sharpe Ratio", "Balance Drawdown Maximal", "Equity Drawdown Maximal",
  "Equity Drawdown Relative", "Total Trades", "Profit Trades (% of total)", "Loss Trades (% of total)",
  "Largest loss trade", "Maximum consecutive losses ($)", "History Quality", "Bars", "Ticks"
)

function Read-Report([string]$file) {
  $html = [IO.File]::ReadAllText($file)   # MT5 writes UTF-16 with a BOM; ReadAllText detects it
  $lines = ($html -replace '<[^>]+>', "`n" -replace '&nbsp;', ' ' -split "`n") |
           ForEach-Object { $_.Trim() } | Where-Object { $_ }
  $out = [ordered]@{}
  foreach ($label in $Labels) {
    $i = [Array]::IndexOf($lines, "$($label):")
    if ($i -ge 0 -and $i + 1 -lt $lines.Count) { $out[$label] = $lines[$i + 1] }
  }
  return $out
}

$Summary = @()
foreach ($job in $Jobs) {
  $symbol = $job.Symbol + $SymbolSuffix
  $name = "SessionBreakout_$($job.Symbol)"
  $ini = Join-Path $ReportDir "$name.ini"
  @(
    "[Tester]",
    "Expert=$EaName",
    "ExpertParameters=$($job.Preset)",
    "Symbol=$symbol",
    "Period=H1",
    "Optimization=0",
    "Model=4",
    "FromDate=$($From.ToString('yyyy.MM.dd'))",
    "ToDate=$($To.ToString('yyyy.MM.dd'))",
    "ForwardMode=0",
    "Deposit=$Deposit",
    "Currency=$Currency",
    "ProfitInPips=0",
    "Leverage=$Leverage",
    "ExecutionMode=0",
    "Visual=0",
    "Report=SessionBreakoutReports\$name",
    "ReplaceReport=1",
    "ShutdownTerminal=1"
  ) | Set-Content -Path $ini -Encoding ASCII

  Get-ChildItem $ReportDir -Filter "$name.htm*" -ErrorAction SilentlyContinue | Remove-Item
  Write-Host ""
  Write-Host "Testing $symbol H1, real ticks, $($From.ToString('yyyy-MM-dd')) to $($To.ToString('yyyy-MM-dd')), preset $($job.Preset) ..."
  $t0 = Get-Date
  Start-Process -FilePath $Terminal -ArgumentList "/config:`"$ini`"" -Wait
  Write-Host ("  finished in {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

  $report = Get-ChildItem $ReportDir, $InstallDir -Filter "$name.htm*" -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $report) {
    Write-Warning "No report for $symbol. Check the Journal in $DataDir\Tester\logs and $DataDir\logs (symbol name, login, history download)."
    continue
  }
  $row = [ordered]@{ Symbol = $symbol }
  $r = Read-Report $report.FullName
  foreach ($k in $r.Keys) { $row[$k] = $r[$k] }
  $Summary += [pscustomobject]$row
  Write-Host "  report: $($report.FullName)"
}

# --- results --------------------------------------------------------------------
Write-Host ""
Write-Host "===== Session Breakout EA, H1, every tick based on real ticks, $Deposit $Currency ====="
foreach ($row in $Summary) {
  Write-Host ""
  Write-Host "[$($row.Symbol)]"
  $row.PSObject.Properties | Where-Object { $_.Name -ne "Symbol" } |
    ForEach-Object { Write-Host ("  {0,-32} {1}" -f $_.Name, $_.Value) }
}
$csv = Join-Path $ReportDir "summary.csv"
if ($Summary) { $Summary | Export-Csv -NoTypeInformation -Path $csv; Write-Host ""; Write-Host "Summary saved to $csv" }
