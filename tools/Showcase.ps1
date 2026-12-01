[CmdletBinding()]
param(
    [switch] $GameOnly,
    [switch] $EditorsOnly
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$releaseTag = 'v0.2.0'
$archiveName = 'BirdFamily-Windows-Edition.zip'
$archiveSha256 = 'AD59C1B015004AB46571903820EFD18EF920C78DC1F6E54CC0FF6FBB1C9AEA21'

if ($GameOnly -and $EditorsOnly) {
    throw 'Choose either -GameOnly or -EditorsOnly.'
}

function Test-GameFolder($folder) {
    (Test-Path -LiteralPath (Join-Path $folder 'BirdFamily-AR.exe') -PathType Leaf) -and
    (Test-Path -LiteralPath (Join-Path $folder '_internal') -PathType Container)
}

function Open-WindowsGame {
    $builds = Join-Path $root 'Builds'
    $folder = Join-Path $builds "Showcase-$releaseTag"
    if (-not (Test-GameFolder $folder)) {
        # This layout is also used by the local build and the standalone ZIP.
        $local = Join-Path $builds 'Windows Edition\BirdFamily-AR'
        if (Test-GameFolder $local) {
            $folder = $local
        } else {
            $download = Join-Path $builds $archiveName
            if (-not (Test-Path -LiteralPath $download -PathType Leaf)) {
                New-Item -ItemType Directory -Path $builds -Force | Out-Null
                $url = "https://github.com/shubanck2006/BirdFamily/releases/download/$releaseTag/$archiveName"
                $partial = Join-Path $builds "$([guid]::NewGuid()).download"
                try {
                    Write-Host "Downloading Bird Family Windows Edition $releaseTag..."
                    $ProgressPreference = 'SilentlyContinue'
                    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $partial
                    if ((Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash -ne $archiveSha256) {
                        throw "The download did not match $releaseTag. Try again from the GitHub release."
                    }
                    Move-Item -LiteralPath $partial -Destination $download
                } finally {
                    if (Test-Path -LiteralPath $partial -PathType Leaf) {
                        Remove-Item -LiteralPath $partial
                    }
                }
            }
            if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $archiveSha256) {
                throw "The existing ZIP at $download does not match $releaseTag. Move it aside, then run Showcase again."
            }

            $scratch = Join-Path $builds ('showcase-extract-' + [guid]::NewGuid())
            try {
                Expand-Archive -LiteralPath $download -DestinationPath $scratch
                $extracted = Join-Path $scratch 'BirdFamily-AR'
                if (-not (Test-GameFolder $extracted)) {
                    throw 'The Windows ZIP is missing its executable or _internal folder.'
                }
                if (Test-Path -LiteralPath $folder) {
                    throw "Move the incomplete folder $folder aside, then run Showcase again."
                }
                Move-Item -LiteralPath $extracted -Destination $folder
            } finally {
                if (Test-Path -LiteralPath $scratch -PathType Container) {
                    $resolvedScratch = (Resolve-Path -LiteralPath $scratch).Path
                    $resolvedBuilds = (Resolve-Path -LiteralPath $builds).Path
                    if ((Split-Path -Parent $resolvedScratch) -eq $resolvedBuilds -and
                        (Split-Path -Leaf $resolvedScratch) -like 'showcase-extract-*') {
                        Remove-Item -LiteralPath $resolvedScratch -Recurse -Force
                    }
                }
            }
        }
    }

    $exe = Join-Path $folder 'BirdFamily-AR.exe'
    Start-Process -FilePath $exe -WorkingDirectory $folder
    Write-Host "Game opened. Printable marker: $(Join-Path $folder 'Print AR Marker.pdf')"
}

function Open-UnityScene {
    $versionLine = Get-Content -LiteralPath (Join-Path $root 'ProjectSettings\ProjectVersion.txt') -TotalCount 1
    $version = ($versionLine -replace '^m_EditorVersion:\s*', '').Trim()
    $unity = $env:BIRDFAMILY_UNITY_EXE
    if (-not $unity) {
        $unity = Join-Path $env:ProgramFiles "Unity\Hub\Editor\$version\Editor\Unity.exe"
    }
    if (-not (Test-Path -LiteralPath $unity -PathType Leaf)) {
        Write-Warning "Unity $version was not found. Add this folder in Unity Hub and choose Bird Family > Open Showcase Scene, or set BIRDFAMILY_UNITY_EXE to your editor path."
        return
    }

    $instancePath = Join-Path $root 'Library\EditorInstance.json'
    if (Test-Path -LiteralPath $instancePath -PathType Leaf) {
        try {
            $instance = Get-Content -Raw -LiteralPath $instancePath | ConvertFrom-Json
            $editorProcess = Get-Process -Id $instance.process_id -ErrorAction SilentlyContinue
            if ($editorProcess -and $editorProcess.ProcessName -eq 'Unity') {
                Write-Host 'Project already open in Unity. Choose Bird Family > Open Showcase Scene in that window.'
                return
            }
        } catch {
            Write-Warning 'Unity is updating its editor lock. Open the scene from the Bird Family menu once the editor is ready.'
            return
        }
    }

    Start-Process -FilePath $unity -ArgumentList @(
        '-projectPath', ('"{0}"' -f $root), '-executeMethod', 'BirdFamilyShowcase.OpenScene'
    ) -WorkingDirectory $root
}

function Open-CodeWalkthrough {
    $command = Get-Command code -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $code = if ($command) { $command.Source } else {
        @(
            (Join-Path $env:LOCALAPPDATA 'Programs\Microsoft VS Code\Code.exe')
            (Join-Path $env:ProgramFiles 'Microsoft VS Code\Code.exe')
        ) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    }
    if (-not $code) {
        Write-Warning 'VS Code was not found. The walkthrough files are listed in README.md.'
        return
    }

    $files = @(
        'Assets\Scripts\ContentManager.cs'
        'Assets\Scripts\BabyBird.cs'
        'windows_ar\main.py'
        'windows_ar\tracking.py'
    ) | ForEach-Object { '"{0}"' -f (Join-Path $root $_) }
    Start-Process -FilePath $code -ArgumentList (@('--new-window', ('"{0}"' -f $root)) + $files) -WorkingDirectory $root
}

if (-not $EditorsOnly) { Open-WindowsGame }
if (-not $GameOnly) {
    foreach ($step in @('Open-UnityScene', 'Open-CodeWalkthrough')) {
        try {
            & $step
        } catch {
            Write-Warning $_.Exception.Message
        }
    }
}
