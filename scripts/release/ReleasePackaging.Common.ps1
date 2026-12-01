# -*- coding: utf-8 -*-

# Release 打包公共函数 / Release packaging common functions

# 该文件提供日志、外部命令、版本解析与源码复制函数，由 build_release_package.ps1 加载。

# This file provides logging, native-command, version-resolution, and source-copy functions loaded by build_release_package.ps1.



function Write-Step {
    <#
    .SYNOPSIS
        输出醒目的构建阶段标题 / Write a visible build-step title.

    .DESCRIPTION
        仅用于日志展示，不改变构建状态。
        Used only for log presentation; it does not change build state.

    Params：
        [string] $Message - 阶段标题 / Step title.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Message
    )

    Write-Host ""
    Write-Host "==> $Message"
}

function Invoke-NativeCommand {
    <#
    .SYNOPSIS
        调用外部命令并检查退出码 / Invoke a native command and validate its exit code.

    .DESCRIPTION
        外部命令输出会直接写入当前日志流；非零退出码会抛出异常。
        Native command output is written to the current log stream; a non-zero exit code throws.

    Params：
        [string] $FilePath - 命令或可执行文件路径 / Command or executable path.
        [string[]] $Arguments - 参数数组 / Argument array.
        [string] $FailureMessage - 失败时的中英双语错误说明 / Bilingual error message for failure.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,

        [Parameter(Mandatory = $true)]
        [string]$FailureMessage
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$FailureMessage（退出码 / exit code: $LASTEXITCODE）"
    }
}

function Find-Conda {
    <#
    .SYNOPSIS
        查找可用的 Conda 可执行文件 / Find an available Conda executable.

    .DESCRIPTION
        优先使用显式参数，其次使用 PATH，最后检查常见 Miniconda 安装路径。
        Prefer the explicit parameter, then PATH, then common Miniconda installation paths.

    Params：
        [string] $ExplicitPath - 显式 Conda 路径 / Explicit Conda path.

    .OUTPUTS
        System.String: Conda 可执行文件路径 / Path to the Conda executable.
    #>
    param(
        [string]$ExplicitPath = ""
    )

    if (-not [string]::IsNullOrWhiteSpace($ExplicitPath)) {
        if (-not (Test-Path $ExplicitPath)) {
            throw "指定的 Conda 不存在 / The specified Conda executable does not exist: $ExplicitPath"
        }
        return (Resolve-Path $ExplicitPath).Path
    }

    $command = Get-Command conda.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        $env:CONDA_EXE,
        "C:\Miniconda\Scripts\conda.exe",
        "C:\ProgramData\miniconda3\Scripts\conda.exe",
        "$env:USERPROFILE\miniconda3\Scripts\conda.exe"
    ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }

    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return (Resolve-Path $candidate).Path
        }
    }

    throw "未找到 Conda / Conda was not found"
}

function Resolve-PackageVersion {
    <#
    .SYNOPSIS
        解析并规范化 Release 版本号 / Resolve and normalize the Release version.

    .DESCRIPTION
        优先使用参数值；为空时从 main.py 文档字符串中的 vX.Y.Z 提取，并始终校验两者一致。
        Prefer the parameter value; when empty, extract vX.Y.Z from the main.py docstring,
        and always verify that both versions match.

    Params：
        [string] $RequestedVersion - 用户指定版本号 / User-specified version.
        [string] $SourceRoot - 源码根目录 / Source root directory.

    .OUTPUTS
        System.String: 以 v 开头的版本号 / Version string prefixed with v.
    #>
    param(
        [string]$RequestedVersion,

        [Parameter(Mandatory = $true)]
        [string]$SourceRoot
    )

    $mainPath = Join-Path $SourceRoot "main.py"
    $mainText = [System.IO.File]::ReadAllText($mainPath, [System.Text.Encoding]::UTF8)
    $versionMatch = [regex]::Match($mainText, "v(\d+\.\d+\.\d+)")
    if (-not $versionMatch.Success) {
        throw "无法从 main.py 解析版本号 / Unable to parse the version from main.py"
    }
    $projectVersion = "v$($versionMatch.Groups[1].Value)"

    $resolved = $RequestedVersion
    if ([string]::IsNullOrWhiteSpace($resolved)) {
        $resolved = $projectVersion
    }
    if (-not $resolved.StartsWith("v")) {
        $resolved = "v$resolved"
    }
    if ($resolved -notmatch "^v\d+\.\d+\.\d+$") {
        throw "版本号格式必须为 vX.Y.Z / The version must use the vX.Y.Z format: $resolved"
    }
    if ($resolved -ne $projectVersion) {
        throw "Release 标签版本与 main.py 版本不一致 / Release tag version does not match main.py: $resolved vs $projectVersion"
    }
    return $resolved
}

function Copy-ReleaseDirectory {
    <#
    .SYNOPSIS
        使用 robocopy 复制目录并排除构建垃圾 / Copy a directory with robocopy while excluding build clutter.

    .DESCRIPTION
        robocopy 返回码 0-7 均视为成功；排除规则适用于所有子目录。
        Robocopy exit codes 0-7 are treated as success; exclusion rules apply recursively.

    Params：
        [string] $Source - 源目录 / Source directory.
        [string] $Destination - 目标目录 / Destination directory.
        [string[]] $ExcludeFiles - 排除文件通配符 / Excluded file wildcard patterns.
        [string[]] $ExcludeDirectories - 排除目录名 / Excluded directory names.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Source,

        [Parameter(Mandatory = $true)]
        [string]$Destination,

        [string[]]$ExcludeFiles = @(),

        [string[]]$ExcludeDirectories = @()
    )

    $arguments = @(
        $Source,
        $Destination,
        "/E",
        "/COPY:DAT",
        "/DCOPY:T",
        "/R:1",
        "/W:1",
        "/NFL",
        "/NDL",
        "/NJH",
        "/NJS",
        "/NP"
    )
    if ($ExcludeFiles.Count -gt 0) {
        $arguments += "/XF"
        $arguments += $ExcludeFiles
    }
    if ($ExcludeDirectories.Count -gt 0) {
        $arguments += "/XD"
        $arguments += $ExcludeDirectories
    }

    & robocopy.exe @arguments | Out-Null
    if ($LASTEXITCODE -gt 7) {
        throw "目录复制失败 / Directory copy failed: $Source -> $Destination（robocopy exit code: $LASTEXITCODE）"
    }
}

function Copy-SourceTree {
    <#
    .SYNOPSIS
        复制 Release 所需源码与文档 / Copy source files and documentation required for the Release.

    .DESCRIPTION
        复制应用源码、前端源码、模型代码与许可文本；排除本地环境、依赖缓存、构建产物和模型权重。
        Copy application, frontend, and model code plus license text; exclude local environments,
        dependency caches, build outputs, and model weights.

    Params：
        [string] $SourceRoot - 源码根目录 / Source root directory.
        [string] $PackageRoot - 打包根目录 / Package root directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$SourceRoot,

        [Parameter(Mandatory = $true)]
        [string]$PackageRoot
    )

    if (Test-Path $PackageRoot) {
        Remove-Item -LiteralPath $PackageRoot -Recurse -Force
    }
    [void](New-Item -ItemType Directory -Path $PackageRoot -Force)

    $topLevelFiles = @(
        ".flake8",
        "envInstall.bat",
        "environment.yml",
        "LICENSE",
        "main.py",
        "models.yaml",
        "pyproject.toml",
        "README.en.md",
        "README.md",
        "requirements-dev.txt",
        "requirements.txt",
        "start.bat",
        "web_mixer.py"
    )

    foreach ($relativeFile in $topLevelFiles) {
        $sourceFile = Join-Path $SourceRoot $relativeFile
        if (Test-Path $sourceFile) {
            Copy-Item -LiteralPath $sourceFile -Destination (Join-Path $PackageRoot $relativeFile) -Force
        }
    }

    $copyDirectories = @("scripts", "separator", "web_core", "frontend")
    $excludedDirectories = @(
        ".git",
        ".pytest_cache",
        ".ruff_cache",
        ".vite",
        "__pycache__",
        "dist",
        "node_modules"
    )
    $excludedFiles = @("*.tsbuildinfo")

    foreach ($relativeDirectory in $copyDirectories) {
        $sourceDirectory = Join-Path $SourceRoot $relativeDirectory
        $destinationDirectory = Join-Path $PackageRoot $relativeDirectory
        if (-not (Test-Path $sourceDirectory)) {
            throw "缺少源码目录 / Missing source directory: $sourceDirectory"
        }

        $directoryFileExclusions = @($excludedFiles)
        if ($relativeDirectory -eq "separator") {
            # 模型权重会在后续步骤从统一镜像重新下载，避免复制本地或上游残留文件。
            # Model weights are downloaded later from the unified mirror to avoid copying local or stale files.
            $directoryFileExclusions += @("*.bin", "*.ckpt", "*.pt", "*.pth", "*.safetensors")
        }

        Copy-ReleaseDirectory `
            -Source $sourceDirectory `
            -Destination $destinationDirectory `
            -ExcludeFiles $directoryFileExclusions `
            -ExcludeDirectories $excludedDirectories
    }

    foreach ($runtimeDirectory in @("config", "input", "output", "temp")) {
        [void](New-Item -ItemType Directory -Path (Join-Path $PackageRoot $runtimeDirectory) -Force)
    }
}
