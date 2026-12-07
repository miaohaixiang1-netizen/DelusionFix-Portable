# Downloads the Agility SDK, SDL3 and optional upscalers from their publishers
# when the user agrees. Each download is checked against a pinned SHA-256.
#
# configure.ps1 calls Install-Libraries: a set whose files are all there is not asked about, one
# with a file missing is asked about, and yes downloads what is missing. Running configure.cmd again
# asks again about a set that is not there. Without a set the game runs without it: without DLSS and
# FSR on its own upscaler, without Streamline with no DLSS frame generation; launch.ps1 names the
# sets that are not there (Get-MissingFiles) and starts the game. A download that fails (no network)
# says so.
#
# DLSS's and FSR's files are taken one by one at a fixed commit of their repository, each kept only
# if its SHA-256 is the one here. The other sets are downloaded as archives: the
# archive is downloaded, checked by its SHA-256, the files named here are taken out of it and the
# archive is deleted.

# The base runtime is fetched by configure.cmd if it isn't beside the locally built launcher.
function Get-RuntimeLibrarySets {
    @(
        @{
            name    = 'D3D12'
            what    = 'Microsoft DirectX 12 Agility SDK 1.620.2'
            from    = 'nuget.org (Microsoft.Direct3D.D3D12)'
            size    = 'about 33 MB'
            archive = 'https://api.nuget.org/v3-flatcontainer/microsoft.direct3d.d3d12/1.620.2/microsoft.direct3d.d3d12.1.620.2.nupkg'
            sha256  = '70489669c2bbeaf318b62d72b0ac3e753d521387bfc848c9763791c4e920bfcc'
            inside  = 'build/native/bin/x64/'
            files   = [ordered]@{ 'D3D12Core.dll' = ''; 'd3d12SDKLayers.dll' = '' }
        },
        @{
            name    = '.'
            what    = 'SDL 3.4.0 (controller support)'
            from    = 'github.com/libsdl-org/SDL'
            size    = 'about 1 MB'
            archive = 'https://github.com/libsdl-org/SDL/releases/download/release-3.4.0/SDL3-3.4.0-win32-x64.zip'
            sha256  = 'fdb00563e2a17e7125681da0e8b06afcc7e0ef7ab73b7edcd8f2f7bd0ae73d3e'
            inside  = ''
            files   = [ordered]@{ 'SDL3.dll' = '' }
        }
    )
}

# The optional sets: for each its folder's name in bin\, what it is, and where its files come from.
function Get-LibrarySets {
    @(
        @{
            name  = 'dlss'
            what  = 'NVIDIA DLSS 310.9.16 (upscaling on RTX cards)'
            from  = 'github.com/NVIDIA/DLSS'
            size  = 'about 59 MB'
            base  = 'https://github.com/NVIDIA/DLSS/raw/9981c6350dc58c0ce21f024fd65e31e851c31689/lib/Windows_x86_64/rel'
            files = [ordered]@{
                'nvngx_dlss.dll' = 'd00b5b0ab29c3ca101b70c3a5ecb3a01b7ef33766a3383a28a18623083e6123e'
            }
        },
        @{
            name    = 'streamline'
            what    = 'NVIDIA Streamline 2.14.16 (DLSS frame generation on RTX 40 and 50 cards)'
            from    = 'github.com/NVIDIA-RTX/Streamline'
            size    = 'a 276 MB archive, of which 10 MB is kept'
            archive = 'https://github.com/NVIDIA-RTX/Streamline/releases/download/v2.14.16/streamline-sdk-v2.14.16.zip'
            sha256  = '32041e51db0cab709a271b72a352281b690c2abbd669a827809401a5dd23956b'
            inside  = 'bin/x64/'
            files   = [ordered]@{
                'sl.interposer.dll' = ''
                'sl.common.dll'     = ''
                'sl.dlss_g.dll'     = ''
                'sl.reflex.dll'     = ''
                'sl.pcl.dll'        = ''
                'nvngx_dlssg.dll'   = ''
            }
        },
        @{
            name  = 'fsr'
            what  = 'AMD FidelityFX 2.4.0 (FSR upscaling and frame generation on any card)'
            from  = 'github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK'
            size  = 'about 84 MB'
            base  = 'https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/raw/7539ae8b6568ad29ed78a753404351daf3b5cca7/Kits/FidelityFX/signedbin'
            files = [ordered]@{
                'amd_fidelityfx_loader_dx12.dll'          = 'e2191d3c0828be45eb8affd4e3ec0378f2293adc345b772a7170edcf3b021ecb'
                'amd_fidelityfx_upscaler_dx12.dll'        = 'aad4fccccb29084a655f9a4f9f613bd22c8c03fb4a0f8840148cc6543b4ccace'
                'amd_fidelityfx_framegeneration_dx12.dll' = 'e6843252f58b0341a0d80f6a20bc0d840643ee95bc48c22cac08745344577bb6'
            }
        }
    )
}

# The files of a set that are not in its folder under $Bin.
function Get-MissingFiles([string]$Bin, $Set) {
    $dir = Join-Path $Bin $Set.name
    @($Set.files.Keys | Where-Object { -not (Test-Path -LiteralPath (Join-Path $dir $_) -PathType Leaf) })
}

# Stream large archives through .NET so setup also works on Windows installs
# where the PowerShell Get-FileHash module is unavailable.
function Get-LibrarySha256([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $stream = [IO.File]::OpenRead($Path)
        try {
            [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '')
        } finally {
            $stream.Dispose()
        }
    } finally {
        $sha.Dispose()
    }
}

# Asks about each set with a file missing and downloads what is missing of those agreed to.
function Install-Libraries([string]$Bin, [object[]]$Sets) {
    foreach ($s in $Sets) {
        $dir = Join-Path $Bin $s.name
        $missing = @(Get-MissingFiles $Bin $s)
        Write-Host ''
        if ($missing.Count -eq 0) {
            Write-Host "$($s.what): in $dir"
            continue
        }
        Write-Host "$($s.what) is not in this folder."
        $answer = Read-Host "Download it now from $($s.from) ($($s.size))? [Y/n]"
        if ($answer -match '^\s*n') {
            Write-Host 'not downloaded; configure.cmd asks again'
            continue
        }
        try {
            # Windows PowerShell 5.1: TLS 1.2 is not on by default there, and its progress display makes
            # a download many times slower.
            [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            $ProgressPreference = 'SilentlyContinue'
            New-Item -ItemType Directory -Force $dir | Out-Null
            if ($s.archive) {
                $part = Join-Path $dir ("archive-" + [guid]::NewGuid().ToString('N') + '.part')
                $zip = $null
                try {
                    Write-Host '  the archive ...'
                    Invoke-WebRequest -Uri $s.archive -OutFile $part -UseBasicParsing
                    $hash = Get-LibrarySha256 $part
                    if ($hash -ne $s.sha256) {
                        throw "the archive is not the file expected (its SHA-256 is $hash)"
                    }
                    Add-Type -AssemblyName System.IO.Compression.FileSystem
                    $zip = [IO.Compression.ZipFile]::OpenRead($part)
                    foreach ($f in $missing) {
                        $entry = $zip.GetEntry("$($s.inside)$f")
                        if (-not $entry) { throw "the archive has no $($s.inside)$f" }
                        $destination = Join-Path $dir $f
                        $extracted = "$part.dll"
                        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $extracted, $true)
                        Move-Item -LiteralPath $extracted -Destination $destination -Force
                    }
                } finally {
                    if ($zip) { $zip.Dispose() }
                    Remove-Item -LiteralPath $part, "$part.dll" -ErrorAction SilentlyContinue
                }
            } else {
                foreach ($f in $missing) {
                    $part = Join-Path $dir "$f.part"
                    Write-Host "  $f ..."
                    Invoke-WebRequest -Uri "$($s.base)/$f" -OutFile $part -UseBasicParsing
                    $hash = Get-LibrarySha256 $part
                    if ($hash -ne $s.files[$f]) {
                        Remove-Item -LiteralPath $part
                        throw "$f is not the file expected (its SHA-256 is $hash)"
                    }
                    Move-Item -LiteralPath $part -Destination (Join-Path $dir $f) -Force
                }
            }
            Write-Host "  in $dir"
        } catch {
            Write-Warning "$($s.what) was not installed: $($_.Exception.Message). Retry configure.cmd."
        }
    }
}
