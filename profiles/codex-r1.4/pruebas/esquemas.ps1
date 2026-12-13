# PowerShell 7.4+. Los nueve esquemas de OpenAI rust-v0.172.0 se leen sin conexión.
param([Parameter(Mandatory)][string]$Directorio)
$ErrorActionPreference = 'Stop'
$wire = (Resolve-Path -LiteralPath $Directorio).Path
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
function Confirm-Vector([string]$Name,[string]$Body) {
    $file = Join-Path $wire $Name
    if (-not (Test-Json -Json $Body -SchemaFile $file)) {throw "Esquema rechazado $Name"}
}
Confirm-Vector 'config.schema.json' (Get-Content .codex/hooks.json -Raw -Encoding UTF8)
$raw = python -I -B pruebas/test_adaptador.py --vectors
if ($LASTEXITCODE -ne 0) {throw 'No se pudieron obtener los vectores'}
$vectors = ConvertFrom-Json -InputObject $raw
$events = @{SessionStart='session-start';SubagentStart='subagent-start';Stop='stop';PreToolUse='pre-tool-use'}
if ($vectors.Count -ne 7) {throw 'Cobertura incompleta'}
foreach ($v in $vectors) {
    $prefix = $events[$v.event]
    Confirm-Vector "$prefix.command.input.schema.json" (ConvertTo-Json -InputObject $v.entrada -Depth 10 -Compress)
    Confirm-Vector "$prefix.command.output.schema.json" (ConvertTo-Json -InputObject $v.salida -Depth 10 -Compress)
}
$wrong = Test-Json -Json '{"decision":"stop","status":"verified"}' -SchemaFile (Join-Path $wire 'stop.command.output.schema.json') -ErrorAction SilentlyContinue
if ($wrong) {throw 'El negativo del contrato Stop fue aceptado'}
Write-Output 'VERIFICADO · configuración, siete pares de entrada y salida y un negativo de Stop.'
