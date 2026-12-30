# Run all MCP experiments, then build the Word report (mcp_experiments_report.docx).
#
# From the mcp-experiments folder, with the venv active:
#   powershell -ExecutionPolicy Bypass -File .\run_all_mcp.ps1 -Qwen25 "C:\path\to\qwen2.5-1.5b-instruct-q4_k_m.gguf" -Threads 2
#
# Options:
#   -ModelsDir   folder with the other three GGUF files (default C:\Users\mulla\ISI\toolcall_lab\models)
#   -Parts       which parts to run, e.g. -Parts lab,time   (default lab,time,fetch,mospi)
#   -MospiLocal  also run MoSPI's server locally (start it first on port 8002, see README)
#   -MospiAllModels  run MoSPI with all 4 models (default: Qwen2.5 and Qwen3 only, because it is slow)
#
# Rough time on a laptop CPU: lab 1-2 h, time + fetch 1 h, MoSPI 1-3 h. Keep the laptop plugged in.

param(
    [Parameter(Mandatory = $true)][string]$Qwen25,
    [string]$ModelsDir = "C:\Users\mulla\ISI\toolcall_lab\models",
    [int]$Threads = 2,
    [string[]]$Parts = @("lab", "time", "fetch", "mospi"),
    [switch]$MospiLocal,
    [switch]$MospiAllModels
)

$ErrorActionPreference = "Stop"
$Qwen3 = Join-Path $ModelsDir "Qwen3-1.7B-Q4_K_M.gguf"
$Llama = Join-Path $ModelsDir "Llama-3.2-3B-Instruct-Q4_K_M.gguf"
$Xlam  = Join-Path $ModelsDir "xLAM-2-1B-fc-r-Q4_K_M.gguf"
foreach ($m in @($Qwen25, $Qwen3, $Llama, $Xlam)) {
    if (-not (Test-Path $m)) { throw "model file not found: $m" }
}
if ($Parts.Count -eq 1) { $Parts = $Parts[0] -split "," }
$ErrorActionPreference = "Continue"   # python prints log lines on stderr; failures are checked by exit code

function Run($server, $prompts, $models, $extra) {
    Write-Host "`n=== $server : $prompts : $($models.Count) model(s) $extra" -ForegroundColor Cyan
    $cmd = @("run_mcp_experiments.py", "--server", $server, "--prompts", $prompts, "--threads", "$Threads",
             "--modes", "native", "router", "--models") + @($models)
    if ($extra) { $cmd += @($extra) }
    python @cmd
    if ($LASTEXITCODE -ne 0) { Write-Host "run failed for $server (continuing)" -ForegroundColor Yellow }
}

# Qwen3 runs separately with /no_think so it does not spend its tokens thinking
if ($Parts -contains "lab") {
    Run "lab" "prompts\lab.json" @($Qwen25, $Llama, $Xlam) @()
    Run "lab" "prompts\lab.json" @($Qwen3) @("--no-think")
}
if ($Parts -contains "time") {
    Run "time" "prompts\time.json" @($Qwen25, $Llama, $Xlam) @()
    Run "time" "prompts\time.json" @($Qwen3) @("--no-think")
}
if ($Parts -contains "fetch") {
    Run "fetch" "prompts\fetch.json" @($Qwen25, $Llama, $Xlam) @("--n-ctx", "16384")
    Run "fetch" "prompts\fetch.json" @($Qwen3) @("--n-ctx", "16384", "--no-think")
}
$mospiModels = if ($MospiAllModels) { @($Qwen25, $Llama, $Xlam) } else { @($Qwen25) }
$mospiServers = @()
if ($Parts -contains "mospi") { $mospiServers += "mospi" }
if ($MospiLocal) { $mospiServers += "mospi_local" }
foreach ($s in $mospiServers) {
    Run $s "prompts\mospi.json" $mospiModels @("--n-ctx", "16384")
    Run $s "prompts\mospi.json" @($Qwen3) @("--n-ctx", "16384", "--no-think")
}

python make_mcp_report.py
