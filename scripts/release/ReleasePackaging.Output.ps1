# -*- coding: utf-8 -*-

# Release 输出函数 / Release output functions

# 该文件提供便携说明、冒烟验证、7z 分卷压缩与体积统计函数，由 build_release_package.ps1 加载。

# This file provides portable instructions, smoke validation, 7z volume compression, and size-reporting functions loaded by build_release_package.ps1.



function Write-PortableReadme {
    <#
    .SYNOPSIS
        在便携包根目录写入使用说明 / Write usage instructions into the portable package root.

    .DESCRIPTION
        说明分卷解压、启动方式、Intel GPU 驱动要求与模型许可注意事项。
        Explain multi-volume extraction, startup, Intel GPU driver requirements, and model license notes.

    Params：
        [string] $PackageRoot - 打包根目录 / Package root directory.
        [string] $Version - Release 版本号 / Release version.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PackageRoot,

        [Parameter(Mandatory = $true)]
        [string]$Version
    )

    $readmeText = @"
2TO5.1-OR-2TO7.1 Windows 便携包 / Windows portable package
版本 / Version: $Version

一、解压 / Extraction
1. 本压缩包因 GitHub Release 单文件 2 GiB 限制而分为多个 7z 分卷。
   This archive is split into multiple 7z volumes because GitHub Release assets are limited to 2 GiB each.
2. 请将 *.7z.001、*.7z.002 等全部分卷放在同一目录，再用 7-Zip 解压 *.7z.001。
   Place *.7z.001, *.7z.002, and all other volumes in the same directory, then extract *.7z.001 with 7-Zip.
3. 建议解压到较短且不含特殊字符的路径，例如 D:\2TO5.1-OR-2TO7.1。
   Extract to a short path without special characters, for example D:\2TO5.1-OR-2TO7.1.

二、启动 / Startup
1. 解压完成后直接运行 start.bat。
   Run start.bat directly after extraction.
2. 不需要另行安装 Python、Conda、Node.js、pnpm、FFmpeg 或模型权重。
   You do not need to install Python, Conda, Node.js, pnpm, FFmpeg, or model weights separately.
3. input、output、temp、config 目录用于用户音频与本地配置。
   The input, output, temp, and config directories are used for user audio and local configuration.

三、Intel GPU 加速 / Intel GPU acceleration
1. 本便携包包含 PyTorch 2.8.0+xpu 与随 wheel 依赖提供的 Intel XPU 运行库；请安装受支持的 Intel Arc / Core Ultra 显卡驱动。
   This package contains PyTorch 2.8.0+xpu and the Intel XPU runtime supplied by its wheel dependencies; install a supported Intel Arc / Core Ultra graphics driver.
2. 无需单独安装完整 Intel oneAPI 工具包，也不需要 NVIDIA CUDA Toolkit。
   The full Intel oneAPI toolkit and the NVIDIA CUDA Toolkit are not required.
3. 如果系统没有可用的 Intel XPU 设备或驱动，程序会回退到 CPU；分离速度可能明显降低。
   If no usable Intel XPU device or driver is available, the application falls back to CPU and separation may be substantially slower.

四、模型许可 / Model licenses
1. SFC-LoCoformer 权重为 CC BY-NC-SA 4.0 非商业许可，严禁商业用途。
   SFC-LoCoformer weights use the non-commercial CC BY-NC-SA 4.0 license; commercial use is prohibited.
2. DnR/Bandit 权重为 CC BY-SA 4.0；DBS-TIGER 代码与权重为 Apache-2.0。
   DnR/Bandit weights use CC BY-SA 4.0; DBS-TIGER code and weights use Apache-2.0.
3. 详细许可与上游来源见 README.md、README.en.md 及 separator/models/ 下的许可文件。
   See README.md, README.en.md, and license files under separator/models/ for details.
"@

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $PackageRoot "README-PORTABLE.txt"), $readmeText, $utf8NoBom)
}

function Test-PortablePackage {
    <#
    .SYNOPSIS
        对便携包执行导入与环境冒烟验证 / Run import and environment smoke validation on the portable package.

    .DESCRIPTION
        使用便携环境中的 Python 执行 scripts/check_env.py，验证依赖、FFmpeg、项目文件与 PyTorch 可导入。
        Use Python from the portable environment to run scripts/check_env.py, validating dependencies,
        FFmpeg, project files, and PyTorch imports.

    Params：
        [string] $PackageRoot - 打包根目录 / Package root directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PackageRoot
    )

    $envPrefix = Join-Path $PackageRoot ".conda-xpu"
    $pythonExe = Join-Path $envPrefix "python.exe"
    $checkScript = Join-Path (Join-Path $PackageRoot "scripts") "check_env.py"
    $originalPath = $env:PATH
    try {
        $env:PATH = "$envPrefix;$envPrefix\Library\bin;$envPrefix\Scripts;$env:PATH"
        Invoke-NativeCommand `
            -FilePath $pythonExe `
            -Arguments @("-X", "utf8", $checkScript, "--repo-root", $PackageRoot, "--require-xpu-build") `
            -FailureMessage "便携包环境冒烟验证失败 / Portable package environment smoke validation failed"
    }
    finally {
        $env:PATH = $originalPath
    }
}

function Find-SevenZip {
    <#
    .SYNOPSIS
        查找 7-Zip 命令行可执行文件 / Find the 7-Zip command-line executable.

    .DESCRIPTION
        GitHub Windows 运行器预装 7z.exe；本机使用时可安装 7-Zip 或将其加入 PATH。
        GitHub Windows runners preinstall 7z.exe; local users can install 7-Zip or add it to PATH.

    Params：
        无 / None

    .OUTPUTS
        System.String: 7z.exe 路径 / Path to 7z.exe.
    #>
    param()

    $command = Get-Command 7z.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        "C:\Program Files\7-Zip\7z.exe",
        "C:\Program Files (x86)\7-Zip\7z.exe"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    throw "未找到 7z.exe，请安装 7-Zip / 7z.exe was not found; install 7-Zip"
}

function Compress-PortablePackage {
    <#
    .SYNOPSIS
        将便携包压缩为 GitHub Release 兼容的 7z 分卷 / Compress the portable package into GitHub Release compatible 7z volumes.

    .DESCRIPTION
        使用 LZMA2 与实模式压缩，并生成每个分卷的 SHA256 校验文件。
        Use LZMA2 and solid compression, then generate SHA256 checksums for every volume.

    Params：
        [string] $PackageRoot - 打包根目录 / Package root directory.
        [string] $OutputRoot - 压缩产物输出目录 / Compressed artifact output directory.
        [string] $ArchiveBaseName - 不含扩展名的压缩包名称 / Archive base name without extension.
        [int] $VolumeSizeMB - 单个分卷大小（MiB） / Size of one volume in MiB.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PackageRoot,

        [Parameter(Mandatory = $true)]
        [string]$OutputRoot,

        [Parameter(Mandatory = $true)]
        [string]$ArchiveBaseName,

        [Parameter(Mandatory = $true)]
        [int]$VolumeSizeMB
    )

    if ($VolumeSizeMB -lt 100 -or $VolumeSizeMB -ge 2048) {
        throw "分卷大小必须位于 100-2047 MiB / Volume size must be between 100 and 2047 MiB"
    }

    [void](New-Item -ItemType Directory -Path $OutputRoot -Force)
    Get-ChildItem -LiteralPath $OutputRoot -Filter "$ArchiveBaseName.7z*" -File -ErrorAction SilentlyContinue |
        Remove-Item -Force

    $sevenZipExe = Find-SevenZip
    $archivePath = Join-Path $OutputRoot "$ArchiveBaseName.7z"
    $packageParent = Split-Path -Path $PackageRoot -Parent
    $packageLeaf = Split-Path -Path $PackageRoot -Leaf

    Push-Location $packageParent
    try {
        $sevenZipArguments = @(
            "a",
            "-t7z",
            "-mx=5",
            "-m0=lzma2",
            "-mmt=on",
            "-ms=on",
            "-v${VolumeSizeMB}m",
            $archivePath,
            $packageLeaf
        )
        # 直接流向 Host 以保留长时间压缩过程中的实时日志，避免 GitHub Actions 看起来无输出。
        # Stream directly to the host to preserve live logs during long compression,
        # avoiding the appearance of a stalled GitHub Actions job.
        & $sevenZipExe @sevenZipArguments | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw "7z 压缩失败 / 7z compression failed（退出码 / exit code: $LASTEXITCODE）"
        }
    }
    finally {
        Pop-Location
    }

    $volumes = @(Get-ChildItem -LiteralPath $OutputRoot -Filter "$ArchiveBaseName.7z.*" -File | Sort-Object Name)
    if ($volumes.Count -eq 0) {
        throw "未生成任何 7z 分卷 / No 7z volumes were generated"
    }

    $checksumPath = Join-Path $OutputRoot "$ArchiveBaseName.7z.sha256"
    $checksumLines = foreach ($volume in $volumes) {
        $hash = (Get-FileHash -LiteralPath $volume.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        "$hash  $($volume.Name)"
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllLines($checksumPath, $checksumLines, $utf8NoBom)

    foreach ($volume in $volumes) {
        Write-Host ("生成分卷 / Generated volume: {0} ({1:N1} MiB)" -f $volume.Name, ($volume.Length / 1MB))
    }
    Write-Host "SHA256 校验文件 / SHA256 checksum file: $checksumPath"
}

function Get-DirectorySizeBytes {
    <#
    .SYNOPSIS
        计算目录内全部文件的总字节数 / Calculate the total byte count of all files in a directory.

    .DESCRIPTION
        用于日志汇报，不影响打包结果。
        Used for log reporting only; it does not affect the package result.

    Params：
        [string] $Path - 待统计目录 / Directory to measure.

    .OUTPUTS
        System.Int64: 总字节数 / Total byte count.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $sum = (Get-ChildItem -LiteralPath $Path -File -Recurse -Force -ErrorAction SilentlyContinue |
        Measure-Object -Property Length -Sum).Sum
    if ($null -eq $sum) {
        return [int64]0
    }
    return [int64]$sum
}
