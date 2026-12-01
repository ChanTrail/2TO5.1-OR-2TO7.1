# -*- coding: utf-8 -*-

# Release Python 环境函数 / Release Python environment functions

# 该文件提供依赖改写、便携 Conda 环境安装与运行时瘦身函数，由 build_release_package.ps1 加载。

# This file provides dependency rewriting, portable Conda installation, and runtime-pruning functions loaded by build_release_package.ps1.



function New-ReleaseRequirementsFile {
    <#
    .SYNOPSIS
        生成 Release 构建使用的依赖文件 / Generate the dependency file used for Release builds.

    .DESCRIPTION
        将面向中国网络的镜像地址替换为官方源；GitHub Actions 位于海外网络时官方源通常更稳定。
        Replace China-oriented mirror URLs with official indexes; official indexes are usually
        more stable from GitHub Actions runners outside China.

    Params：
        [string] $SourceRequirements - 原始 requirements.txt 路径 / Path to the original requirements.txt.
        [string] $DestinationRequirements - 生成的依赖文件路径 / Path of the generated dependency file.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$SourceRequirements,

        [Parameter(Mandatory = $true)]
        [string]$DestinationRequirements
    )

    $requirementsText = [System.IO.File]::ReadAllText($SourceRequirements, [System.Text.Encoding]::UTF8)
    $requirementsText = $requirementsText.Replace(
        "https://mirrors.tuna.tsinghua.edu.cn/pypi/web/simple",
        "https://pypi.org/simple"
    )
    $requirementsText = $requirementsText.Replace(
        "https://mirror.nju.edu.cn/pytorch/whl/cu129",
        "https://download.pytorch.org/whl/cu129"
    )
    $requirementsText = $requirementsText.Replace(
        "https://hf-mirror.com",
        "https://huggingface.co"
    )
    # 同步修正生成文件中的索引说明，避免构建日志误解为仍使用镜像。
    # Fix index comments in the generated file so build logs do not imply mirrors are still used.
    $requirementsText = $requirementsText.Replace(
        "# 通用 Python 包优先使用清华镜像 / General Python packages prefer the Tsinghua mirror",
        "# Release 构建使用官方 PyPI 源 / Release builds use the official PyPI index"
    )
    $requirementsText = $requirementsText.Replace(
        "# CUDA 12.9 PyTorch 轮子优先使用南京大学镜像，官方源作为备份。",
        "# Release 构建使用官方 PyTorch CUDA 12.9 索引。"
    )
    $requirementsText = $requirementsText.Replace(
        "# CUDA 12.9 PyTorch wheels prefer the Nanjing University mirror, with the official index as fallback.",
        "# Release builds use the official PyTorch CUDA 12.9 index."
    )

    # 南京大学 PyTorch 镜像替换为官方源后可能与原有官方行重复；去重以避免 pip 重复索引警告。
    # Replacing the Nanjing PyTorch mirror with the official index can duplicate the existing
    # official line; deduplicate index lines to avoid repeated-index warnings from pip.
    $seenIndexLines = @{}
    $releaseLines = New-Object System.Collections.Generic.List[string]
    foreach ($line in ($requirementsText -split "`r?`n")) {
        $isIndexLine = $line.StartsWith("--index-url ") -or $line.StartsWith("--extra-index-url ")
        if ($isIndexLine) {
            if ($seenIndexLines.ContainsKey($line)) {
                continue
            }
            $seenIndexLines[$line] = $true
        }
        [void]$releaseLines.Add($line)
    }
    $requirementsText = [string]::Join([Environment]::NewLine, $releaseLines) + [Environment]::NewLine

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($DestinationRequirements, $requirementsText, $utf8NoBom)
}

function Install-PortablePythonEnvironment {
    <#
    .SYNOPSIS
        在便携包内创建完整 CUDA Python 环境 / Create the complete CUDA Python environment inside the package.

    .DESCRIPTION
        使用 Conda 创建 .conda 前缀环境，再用 pip 安装 CUDA 12.9 PyTorch 与全部运行时依赖。
        Use Conda to create the .conda prefix environment, then install CUDA 12.9 PyTorch
        and all runtime dependencies with pip.

    Params：
        [string] $CondaExe - Conda 可执行文件路径 / Path to the Conda executable.
        [string] $PackageRoot - 打包根目录 / Package root directory.
        [string] $WorkRoot - 临时工作目录 / Temporary work directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$CondaExe,

        [Parameter(Mandatory = $true)]
        [string]$PackageRoot,

        [Parameter(Mandatory = $true)]
        [string]$WorkRoot
    )

    $environmentFile = Join-Path $PackageRoot "environment.yml"
    $requirementsFile = Join-Path $PackageRoot "requirements.txt"
    $releaseRequirements = Join-Path $WorkRoot "requirements-release.txt"
    $envPrefix = Join-Path $PackageRoot ".conda"

    New-ReleaseRequirementsFile -SourceRequirements $requirementsFile -DestinationRequirements $releaseRequirements

    Invoke-NativeCommand `
        -FilePath $CondaExe `
        -Arguments @("env", "create", "--prefix", $envPrefix, "--file", $environmentFile, "--yes") `
        -FailureMessage "便携 Conda 环境创建失败 / Portable Conda environment creation failed"

    $pythonExe = Join-Path $envPrefix "python.exe"
    if (-not (Test-Path $pythonExe)) {
        throw "便携环境中未找到 Python / Python was not found in the portable environment: $pythonExe"
    }

    Invoke-NativeCommand `
        -FilePath $pythonExe `
        -Arguments @("-m", "pip", "install", "--upgrade", "pip") `
        -FailureMessage "便携环境 pip 升级失败 / Failed to upgrade pip in the portable environment"

    Invoke-NativeCommand `
        -FilePath $pythonExe `
        -Arguments @(
            "-m", "pip", "install",
            "--progress-bar", "off",
            "--retries", "5",
            "--timeout", "120",
            "-r", $releaseRequirements
        ) `
        -FailureMessage "便携环境 Python 依赖安装失败 / Portable environment Python dependency installation failed"

    # 清理 conda 包缓存；缓存不属于便携环境，删除后可降低磁盘峰值占用。
    # Clean conda package caches; they are not part of the portable environment and deleting them lowers peak disk usage.
    & $CondaExe clean --all --yes | Out-Host
}

function Remove-PackagingArtifacts {
    <#
    .SYNOPSIS
        删除运行时不需要的开发文件 / Remove development-only files not needed at runtime.

    .DESCRIPTION
        PyTorch Windows 轮子包含数 GB 静态/导入库与 C++ 头文件；运行 Python 应用只需 DLL。
        PyTorch Windows wheels contain several GB of static/import libraries and C++ headers;
        running the Python application requires only DLLs.

    Params：
        [string] $PackageRoot - 打包根目录 / Package root directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PackageRoot
    )

    $envPrefix = Join-Path $PackageRoot ".conda"
    $torchLib = Join-Path $envPrefix "Lib/site-packages/torch/lib"
    if (Test-Path $torchLib) {
        Get-ChildItem -LiteralPath $torchLib -Filter "*.lib" -File -ErrorAction SilentlyContinue |
            Remove-Item -Force
    }

    $torchInclude = Join-Path $envPrefix "Lib/site-packages/torch/include"
    if (Test-Path $torchInclude) {
        Remove-Item -LiteralPath $torchInclude -Recurse -Force
    }

    # Python 会在首次运行时自动重新生成字节码缓存；删除它们可减少体积与文件数。
    # Python regenerates bytecode caches on first run; removing them reduces size and file count.
    Get-ChildItem -LiteralPath $PackageRoot -Directory -Recurse -Filter "__pycache__" -Force -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
}
