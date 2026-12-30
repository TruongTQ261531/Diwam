[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:RG_PRIVATE = Join-Path $env:LOCALAPPDATA 'DiWaM21'
$primary = Join-Path $env:RG_PRIVATE 'python'
$paddle = Join-Path $env:RG_PRIVATE 'paddle'
$python = Join-Path $primary 'Scripts\python.exe'
$reader = Join-Path $paddle 'Scripts\python.exe'
function Invoke-CheckedProcess {
    param([string] $Executable, [string[]] $Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Process failed ($LASTEXITCODE): $Executable" }
}
if (Test-Path (Join-Path $env:RG_PRIVATE 'lean\ONCE.json')) {
    throw "Official TEST already opened. No re-evaluation is allowed."
}
if (-not (Test-Path $python)) { Invoke-CheckedProcess 'py' @('-3.12','-m','venv',$primary) }
if (-not (Test-Path $reader)) { Invoke-CheckedProcess 'py' @('-3.12','-m','venv',$paddle) }
$stamp = Join-Path $env:RG_PRIVATE 'environment-21.txt'
if (-not (Test-Path $stamp)) {
    Invoke-CheckedProcess $python @('-m','pip','install','--index-url','https://download.pytorch.org/whl/cu128','torch==2.9.1','torchvision==0.24.1')
    Invoke-CheckedProcess $python @('-m','pip','install','-r','advance_v2/replay_requirements.txt','lpips==0.1.4','einops==0.8.1')
    Invoke-CheckedProcess $reader @('-m','pip','install','paddlepaddle==3.2.2','paddleocr==3.7.0','numpy==2.3.5')
    Invoke-CheckedProcess $reader @('-c','import paddle, cv2')
    Set-Content -Path $stamp -Value '2.1'
}
$env:PATH = (Join-Path $primary 'Scripts') + ';' + $env:PATH
Invoke-CheckedProcess $python @('-u','src/run_local_rtx3050.py')
