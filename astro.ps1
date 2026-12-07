# Entry point for local project stages; arguments are passed without shell evaluation.
Push-Location $PSScriptRoot
try {
    & wsl -- python3 work/astro-inspection/projeto.py @args
    if ($LASTEXITCODE -ne 0) { throw "A etapa do projeto terminou com erro ($LASTEXITCODE)." }
} finally {
    Pop-Location
}
