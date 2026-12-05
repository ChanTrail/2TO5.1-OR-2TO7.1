# -*- coding: utf-8 -*-
# Windows Release 便携包构建脚本 / Windows Release portable package build script
# 该脚本组装源码、Vue 前端构建产物、Intel XPU Python 运行环境与全部模型权重，并生成分卷 7z 压缩包。
# This script assembles source code, Vue frontend build output, the Intel XPU Python runtime,
# and all model weights, then creates a multi-volume 7z archive.

[CmdletBinding()]
param(
    # Release 版本号；为空时从 main.py 中的版本字符串自动解析。
    # Release version; when empty, it is parsed automatically from the version string in main.py.
    [string]$Version = "",

    # 源码根目录；默认为该脚本所在仓库根目录。
    # Source root directory; defaults to the repository root containing this script.
    [string]$SourceRoot = "",

    # 临时工作目录；打包目录会在其中重建。
    # Temporary work directory; the package directory is rebuilt inside it.
    [string]$WorkRoot = "",

    # 压缩产物输出目录。
    # Output directory for compressed artifacts.
    [string]$OutputRoot = "",

    # Hugging Face 模型镜像仓库。
    # Hugging Face model mirror repository.
    [string]$ModelRepository = "ChanTrail/Separator",

    # Conda 可执行文件；为空时自动查找。
    # Conda executable; auto-detected when empty.
    [string]$CondaExe = "",

    # 单个 7z 分卷大小（MiB）；必须低于 GitHub Release 的 2 GiB 资产限制。
    # Size of one 7z volume in MiB; must stay below the GitHub Release 2 GiB asset limit.
    [int]$VolumeSizeMB = 1900,

    # 跳过 Python 环境安装，仅用于本地调试打包流程。
    # Skip Python environment installation; intended only for local packaging-flow debugging.
    [switch]$SkipEnvironment,

    # 跳过模型权重下载，仅用于本地调试打包流程。
    # Skip model weight downloads; intended only for local packaging-flow debugging.
    [switch]$SkipModels,

    # 跳过 7z 压缩，仅保留解压后的打包目录。
    # Skip 7z compression and keep only the uncompressed package directory.
    [switch]$SkipCompression,

    # 压缩成功后仍保留未压缩的打包目录。
    # Keep the uncompressed package directory even after successful compression.
    [switch]$KeepWork
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# 统一使用 UTF-8，避免中英双语文件在 Windows 控制台中出现编码问题。
# Use UTF-8 consistently to avoid encoding problems with bilingual files in Windows consoles.
$env:PYTHONUTF8 = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$env:PIP_NO_CACHE_DIR = "1"
# CI 以非交互方式运行；显式声明自动接受 Conda 默认仓库服务条款，避免新建环境被阻塞。
# CI runs non-interactively; explicitly allow automatic acceptance of Conda default-channel terms
# so environment creation is not blocked.
$env:CONDA_PLUGINS_AUTO_ACCEPT_TOS = "yes"

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
}
catch {
    Write-Verbose "无法修改控制台编码 / Unable to change console encoding"
}


# 按职责加载 Release 打包模块；外层脚本只负责流程编排。
# Load Release packaging modules by responsibility; the outer script only orchestrates the flow.
$releaseModuleRoot = Join-Path $PSScriptRoot "release"
$releaseModules = @(
    "ReleasePackaging.Common.ps1",
    "ReleasePackaging.Frontend.ps1",
    "ReleasePackaging.Environment.ps1",
    "ReleasePackaging.Models.ps1",
    "ReleasePackaging.Output.ps1"
)
foreach ($releaseModule in $releaseModules) {
    $releaseModulePath = Join-Path $releaseModuleRoot $releaseModule
    if (-not (Test-Path $releaseModulePath)) {
        throw "缺少 Release 打包模块 / Missing Release packaging module: $releaseModulePath"
    }
    . $releaseModulePath
}

try {
    if ([string]::IsNullOrWhiteSpace($SourceRoot)) {
        $SourceRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    }
    else {
        $SourceRoot = [System.IO.Path]::GetFullPath($SourceRoot)
    }

    if (-not (Test-Path (Join-Path $SourceRoot "main.py"))) {
        throw "源码根目录无效 / Invalid source root: $SourceRoot"
    }

    $Version = Resolve-PackageVersion -RequestedVersion $Version -SourceRoot $SourceRoot

    if ([string]::IsNullOrWhiteSpace($WorkRoot)) {
        $WorkRoot = Join-Path $SourceRoot "release-work"
    }
    if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
        $OutputRoot = Join-Path $SourceRoot "release-artifacts"
    }

    $WorkRoot = [System.IO.Path]::GetFullPath($WorkRoot)
    $OutputRoot = [System.IO.Path]::GetFullPath($OutputRoot)
    $PackageRoot = Join-Path $WorkRoot "package"
    $archiveBaseName = "2TO5.1-OR-2TO7.1-$Version-windows-x64-portable"

    [void](New-Item -ItemType Directory -Path $WorkRoot -Force)
    [void](New-Item -ItemType Directory -Path $OutputRoot -Force)

    Write-Step "构建配置 / Build configuration"
    Write-Host "源码目录 / Source root: $SourceRoot"
    Write-Host "工作目录 / Work root: $WorkRoot"
    Write-Host "输出目录 / Output root: $OutputRoot"
    Write-Host "版本 / Version: $Version"
    Write-Host "模型仓库 / Model repository: $ModelRepository"

    Write-Step "复制源码 / Copying source tree"
    Copy-SourceTree -SourceRoot $SourceRoot -PackageRoot $PackageRoot

    Write-Step "构建前端 / Building frontend"
    $frontendSource = Join-Path $SourceRoot "frontend"
    Build-Frontend -FrontendRoot $frontendSource
    Copy-FrontendBuild -FrontendRoot $frontendSource -PackageRoot $PackageRoot

    if ($SkipEnvironment) {
        Write-Step "跳过 Python 环境 / Skipping Python environment"
    }
    else {
        Write-Step "安装 Intel XPU Python 运行环境 / Installing the Intel XPU Python runtime"
        $resolvedCondaExe = Find-Conda -ExplicitPath $CondaExe
        Write-Host "使用 Conda / Using Conda: $resolvedCondaExe"
        Install-PortableXpuPythonEnvironment -CondaExe $resolvedCondaExe -PackageRoot $PackageRoot -WorkRoot $WorkRoot

        Write-Step "删除开发专用运行库文件 / Removing development-only runtime files"
        Remove-PackagingArtifacts -PackageRoot $PackageRoot
    }

    if ($SkipModels) {
        Write-Step "跳过模型下载 / Skipping model downloads"
    }
    else {
        Write-Step "下载模型权重 / Downloading model weights"
        Install-ModelWeights -PackageRoot $PackageRoot -Repository $ModelRepository
    }

    Write-Step "写入便携包说明 / Writing portable package instructions"
    Write-PortableReadme -PackageRoot $PackageRoot -Version $Version

    if (-not $SkipEnvironment) {
        Write-Step "冒烟验证 / Running smoke validation"
        Test-PortablePackage -PackageRoot $PackageRoot
    }

    $packageSizeBytes = Get-DirectorySizeBytes -Path $PackageRoot
    Write-Host ("未压缩打包目录大小 / Uncompressed package size: {0:N2} GiB" -f ($packageSizeBytes / 1GB))

    if ($SkipCompression) {
        Write-Step "跳过压缩 / Skipping compression"
        Write-Host "打包目录 / Package directory: $PackageRoot"
    }
    else {
        Write-Step "压缩 7z 分卷 / Compressing 7z volumes"
        Compress-PortablePackage `
            -PackageRoot $PackageRoot `
            -OutputRoot $OutputRoot `
            -ArchiveBaseName $archiveBaseName `
            -VolumeSizeMB $VolumeSizeMB

        if (-not $KeepWork) {
            Write-Step "清理未压缩打包目录 / Cleaning the uncompressed package directory"
            try {
                Remove-Item -LiteralPath $PackageRoot -Recurse -Force
            }
            catch {
                # 压缩产物已经生成；Windows 文件锁导致的清理失败不应使 Release 构建失败。
                # The compressed artifacts already exist; cleanup failure caused by a Windows file lock
                # must not fail the Release build.
                Write-Host "警告：未压缩目录清理失败，可手动删除 / WARNING: failed to clean the uncompressed directory; remove it manually: $PackageRoot"
                Write-Host "清理错误 / Cleanup error: $_"
            }
        }
    }

    Write-Step "Release 便携包构建完成 / Release portable package build completed"
    Write-Host "产物目录 / Artifact directory: $OutputRoot"
    exit 0
}
catch {
    Write-Error $_
    exit 1
}
