<#
.SYNOPSIS
    Install the unslop-write skill into one or more local agent skill directories.

.DESCRIPTION
    Windows PowerShell 5.1+ compatible offline installer for unslop-write.
    Copies skills/unslop-write into the requested agent skill roots, optionally
    renames the installed folder and SKILL.md frontmatter name via -Alias, and
    verifies that the installed scripts/audit.py --help executes cleanly.

.PARAMETER Target
    Target agent skill root(s): all, agents, claude, codex, antigravity, cursor,
    windsurf, opencode, or cline. Defaults to 'all'.

.PARAMETER Alias
    Optional local command alias (for example, 'unslop'). Installs into
    <target-root>\<Alias> and rewrites only the frontmatter 'name:' field in the
    installed SKILL.md copy so /<Alias> triggers directly.

.PARAMETER SourceDir
    Path to the source skill directory. Defaults to <repo>\skills\unslop-write.
#>
[CmdletBinding()]
param(
    [ValidateSet('all', 'agents', 'claude', 'codex', 'antigravity', 'cursor', 'windsurf', 'opencode', 'cline')]
    [string]$Target = 'all',

    [string]$Alias = '',

    [string]$SourceDir = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Resolve-PythonCommand {
    $candidates = @(
        @{ Exe = 'python';  Prefix = @() },
        @{ Exe = 'python3'; Prefix = @() },
        @{ Exe = 'py';      Prefix = @('-3') }
    )

    foreach ($cand in $candidates) {
        $cmd = Get-Command -Name $cand.Exe -ErrorAction SilentlyContinue
        if ($null -eq $cmd) {
            continue
        }
        $prefixArgs = $cand.Prefix
        try {
            $null = & $cmd.Source @prefixArgs -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) {
                return @{
                    Exe    = $cmd.Source
                    Prefix = $prefixArgs
                }
            }
        }
        catch {
            continue
        }
    }

    throw "Python 3.9+ was not found on PATH (tried python, python3, py -3)."
}

function Update-SkillFrontmatterName {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SkillMdPath,

        [Parameter(Mandatory = $true)]
        [string]$NewName
    )

    $raw = [System.IO.File]::ReadAllText($SkillMdPath, [System.Text.Encoding]::UTF8)
    $newline = "`n"
    if ($raw.Contains("`r`n")) {
        $newline = "`r`n"
    }

    $lines = $raw -split "\r?\n", -1
    if ($lines.Count -lt 3 -or $lines[0].Trim() -ne '---') {
        throw "SKILL.md at '$SkillMdPath' does not start with valid YAML frontmatter ('---')."
    }

    $endFrontmatterIdx = -1
    for ($i = 1; $i -lt $lines.Count; $i++) {
        if ($lines[$i].Trim() -eq '---') {
            $endFrontmatterIdx = $i
            break
        }
    }

    if ($endFrontmatterIdx -lt 0) {
        throw "SKILL.md at '$SkillMdPath' is missing closing YAML frontmatter delimiter ('---')."
    }

    $replaced = $false
    for ($i = 1; $i -lt $endFrontmatterIdx; $i++) {
        if ($lines[$i] -match '^\s*name\s*:') {
            $lines[$i] = "name: $NewName"
            $replaced = $true
            break
        }
    }

    if (-not $replaced) {
        throw "SKILL.md at '$SkillMdPath' has no 'name:' line inside YAML frontmatter."
    }

    $updated = [string]::Join($newline, $lines)
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($SkillMdPath, $updated, $utf8NoBom)
}

$repoRoot = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($SourceDir)) {
    $SourceDir = Join-Path $repoRoot 'skills\unslop-write'
}

if (-not (Test-Path -Path $SourceDir -PathType Container)) {
    throw "Source skill directory not found: $SourceDir"
}

$resolvedSource = (Resolve-Path -Path $SourceDir).Path
$sourceSkillMd = Join-Path $resolvedSource 'SKILL.md'
$sourceAuditPy = Join-Path $resolvedSource 'scripts\audit.py'

if (-not (Test-Path -Path $sourceSkillMd -PathType Leaf)) {
    throw "Required file missing from SourceDir: $sourceSkillMd"
}
if (-not (Test-Path -Path $sourceAuditPy -PathType Leaf)) {
    throw "Required file missing from SourceDir: $sourceAuditPy"
}

$hasAlias = -not [string]::IsNullOrWhiteSpace($Alias)
if ($hasAlias) {
    $installName = $Alias.Trim()
}
else {
    $installName = Split-Path -Leaf $resolvedSource
}

if ($installName -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$') {
    throw "Invalid install/alias name '$installName'. Use letters, digits, dots, underscores, or hyphens."
}

$targetRoots = [ordered]@{
    agents      = (Join-Path $HOME '.agents\skills')
    claude      = (Join-Path $HOME '.claude\skills')
    codex       = (Join-Path $HOME '.codex\skills')
    antigravity = (Join-Path $HOME '.gemini\config\skills')
    cursor      = (Join-Path $HOME '.cursor\skills')
    windsurf    = (Join-Path $HOME '.codeium\windsurf\skills')
    opencode    = (Join-Path $HOME '.config\opencode\skills')
    cline       = (Join-Path $HOME '.cline\skills')
}

if ($Target -eq 'all') {
    $selectedTargets = @($targetRoots.Keys)
}
else {
    $selectedTargets = @($Target)
}

$pythonCmd = Resolve-PythonCommand
$pyExe = $pythonCmd.Exe
$pyPrefix = $pythonCmd.Prefix

foreach ($targetKey in $selectedTargets) {
    $rootPath = $targetRoots[$targetKey]
    if (-not (Test-Path -Path $rootPath -PathType Container)) {
        New-Item -ItemType Directory -Path $rootPath -Force | Out-Null
    }

    $destDir = Join-Path $rootPath $installName
    if (Test-Path -Path $destDir) {
        Remove-Item -Path $destDir -Recurse -Force
    }

    Copy-Item -Path $resolvedSource -Destination $destDir -Recurse -Force

    Get-ChildItem -Path $destDir -Recurse -Force -ErrorAction SilentlyContinue | Where-Object {
        ($_.PSIsContainer -and $_.Name -eq '__pycache__') -or (-not $_.PSIsContainer -and $_.Extension -in @('.pyc', '.pyo'))
    } | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

    if ($hasAlias) {
        $destSkillMd = Join-Path $destDir 'SKILL.md'
        Update-SkillFrontmatterName -SkillMdPath $destSkillMd -NewName $installName
    }

    $installedAudit = Join-Path $destDir 'scripts\audit.py'
    $null = & $pyExe @pyPrefix $installedAudit --help 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Verification failed for '$installedAudit --help' (exit code $LASTEXITCODE)."
    }

    $installedVerify = Join-Path $destDir 'scripts\verify_edit.py'
    if (Test-Path -Path $installedVerify -PathType Leaf) {
        $null = & $pyExe @pyPrefix $installedVerify --help 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "Verification failed for '$installedVerify --help' (exit code $LASTEXITCODE)."
        }
        Write-Host "[OK] $targetKey -> $destDir (verified scripts/audit.py & scripts/verify_edit.py --help)"
    }
    else {
        Write-Host "[OK] $targetKey -> $destDir (verified scripts/audit.py --help)"
    }
}
