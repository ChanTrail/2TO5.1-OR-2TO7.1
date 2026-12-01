# -*- coding: utf-8 -*-
# 项目 Conda 环境安装脚本 / Project Conda environment setup script
# 该脚本创建或更新项目内 .conda 环境，并安装运行时与开发依赖。
# This script creates or updates the project-local .conda environment and installs runtime and development dependencies.

[CmdletBinding()]
param(
    # Conda 环境目录；默认为项目根目录下的 .conda。
    # Conda environment prefix; defaults to .conda under the repository root.
    [string]$EnvPrefix = "",

    # 删除并重新创建已有环境。
    # Remove and recreate an existing environment.
    [switch]$Recreate,

    # 跳过 pytest、black、isort、flake8 等开发依赖。
    # Skip development dependencies such as pytest, black, isort, and flake8.
    [switch]$SkipDev,

    # 要求 CUDA 可用；无 CUDA 时环境检查失败。
    # Require CUDA to be available; validation fails without CUDA.
    [switch]$StrictCuda,

    # 为 conda/pip 网络请求启用代理。
    # Enable a proxy for conda/pip network requests.
    [switch]$UseProxy,

    # 代理地址，可使用 HTTP 或 SOCKS5  scheme。
    # Proxy address; HTTP or SOCKS5 schemes are supported.
    [string]$ProxyAddress = "http://192.168.1.5:10808"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# 强制 Conda 使用 UTF-8 读取含中英双语注释的配置文件。
# Force Conda to read configuration files containing bilingual comments as UTF-8.
$env:PYTHONUTF8 = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"

# 尽量将控制台切换为 UTF-8，避免中文日志在 Windows PowerShell 中乱码。
# Best-effort UTF-8 console configuration to prevent garbled Chinese logs in Windows PowerShell.
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
}
catch {
    Write-Verbose "无法修改控制台编码，将继续使用默认编码 / Unable to change console encoding; continuing with the default encoding"
}

function Find-Conda {
    <#
    .SYNOPSIS
        查找可用的 Conda 可执行文件 / Find an available Conda executable.

    .DESCRIPTION
        优先使用 PATH 中的 conda，其次检查常见 Miniconda/Anaconda 安装路径。
        Prefer conda from PATH, then check common Miniconda/Anaconda installation paths.

    Params：
        无 / None

    .OUTPUTS
        System.String: Conda 可执行文件路径 / Path to the Conda executable.
    #>
    param()

    $command = Get-Command conda.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        $env:CONDA_EXE,
        "C:\ProgramData\miniconda3\Scripts\conda.exe",
        "C:\ProgramData\anaconda3\Scripts\conda.exe",
        "$env:USERPROFILE\miniconda3\Scripts\conda.exe",
        "$env:USERPROFILE\anaconda3\Scripts\conda.exe"
    ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }

    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return (Resolve-Path $candidate).Path
        }
    }

    throw "未找到 Conda，请先安装 Miniconda 或 Anaconda / Conda was not found; install Miniconda or Anaconda first"
}

function Get-PythonExecutable {
    <#
    .SYNOPSIS
        获取指定 Conda 环境中的 Python 路径 / Get the Python executable path for a Conda prefix.

    .DESCRIPTION
        Windows 使用 python.exe；其他平台使用 bin/python。
        Windows uses python.exe; other platforms use bin/python.

    Params：
        [string] $Prefix - Conda 环境目录 / Conda environment prefix.

    .OUTPUTS
        System.String: Python 可执行文件路径 / Path to the Python executable.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Prefix
    )

    # 兼容 Windows PowerShell 5.1 与 PowerShell 7+。
    # Stay compatible with both Windows PowerShell 5.1 and PowerShell 7+.
    if ($env:OS -eq "Windows_NT" -or [System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT) {
        return (Join-Path $Prefix "python.exe")
    }
    return (Join-Path $Prefix "bin/python")
}

function Test-CondaEnvironment {
    <#
    .SYNOPSIS
        检查 Conda 环境是否已存在 / Check whether a Conda environment already exists.

    .DESCRIPTION
        通过检查 Python 可执行文件判断环境目录是否可用。
        Determine usability of the environment prefix by checking for a Python executable.

    Params：
        [string] $Prefix - Conda 环境目录 / Conda environment prefix.

    .OUTPUTS
        System.Boolean: 环境存在时为 True / True when the environment exists.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Prefix
    )

    return (Test-Path (Get-PythonExecutable -Prefix $Prefix))
}

function Set-ProxyEnvironment {
    <#
    .SYNOPSIS
        设置当前进程内的代理环境变量 / Set proxy environment variables for the current process.

    .DESCRIPTION
        同时设置 HTTP/HTTPS/ALL_PROXY 与对应小写变量，兼容 conda、pip 与 curl。
        Set uppercase and lowercase HTTP/HTTPS/ALL_PROXY variables for conda, pip, and curl compatibility.

    Params：
        [string] $ProxyAddress - 代理地址 / Proxy address.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$ProxyAddress
    )

    $env:HTTP_PROXY = $ProxyAddress
    $env:HTTPS_PROXY = $ProxyAddress
    $env:ALL_PROXY = $ProxyAddress
    $env:http_proxy = $ProxyAddress
    $env:https_proxy = $ProxyAddress
    $env:all_proxy = $ProxyAddress
}

function Install-CondaEnvironment {
    <#
    .SYNOPSIS
        创建或更新 Conda 基础环境 / Create or update the base Conda environment.

    .DESCRIPTION
        使用仓库根目录的 environment.yml；环境已存在时执行更新，不存在时执行创建。
        Use environment.yml from the repository root; update an existing environment or create it when missing.

    Params：
        [string] $CondaExe - Conda 可执行文件路径 / Path to the Conda executable.
        [string] $Prefix - Conda 环境目录 / Conda environment prefix.
        [string] $EnvironmentFile - environment.yml 路径 / Path to environment.yml.
        [bool] $RecreateEnvironment - 是否先删除重建 / Whether to remove and recreate first.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$CondaExe,

        [Parameter(Mandatory = $true)]
        [string]$Prefix,

        [Parameter(Mandatory = $true)]
        [string]$EnvironmentFile,

        [Parameter(Mandatory = $true)]
        [bool]$RecreateEnvironment
    )

    if ((Test-CondaEnvironment -Prefix $Prefix) -and $RecreateEnvironment) {
        Write-Host "删除已有 Conda 环境 / Removing existing Conda environment: $Prefix"
        & $CondaExe env remove --prefix $Prefix --yes
        if ($LASTEXITCODE -ne 0) {
            throw "删除旧环境失败 / Failed to remove the existing environment"
        }
    }

    if (Test-CondaEnvironment -Prefix $Prefix) {
        Write-Host "更新 Conda 基础环境 / Updating base Conda environment: $Prefix"
        & $CondaExe env update --prefix $Prefix --file $EnvironmentFile
    }
    else {
        Write-Host "创建 Conda 基础环境 / Creating base Conda environment: $Prefix"
        & $CondaExe env create --prefix $Prefix --file $EnvironmentFile --yes
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Conda 基础环境创建或更新失败 / Failed to create or update the base Conda environment"
    }
}

function Install-PythonDependencies {
    <#
    .SYNOPSIS
        安装 Python 运行时与开发依赖 / Install Python runtime and development dependencies.

    .DESCRIPTION
        先升级 pip，再安装 requirements.txt；未跳过开发依赖时继续安装 requirements-dev.txt。
        Upgrade pip, install requirements.txt, then install requirements-dev.txt unless development dependencies are skipped.

    Params：
        [string] $PythonExe - Python 可执行文件路径 / Path to the Python executable.
        [string] $RequirementsFile - 运行时依赖文件 / Runtime dependency file.
        [string] $DevRequirementsFile - 开发依赖文件 / Development dependency file.
        [bool] $SkipDevelopment - 是否跳过开发依赖 / Whether to skip development dependencies.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PythonExe,

        [Parameter(Mandatory = $true)]
        [string]$RequirementsFile,

        [Parameter(Mandatory = $true)]
        [string]$DevRequirementsFile,

        [Parameter(Mandatory = $true)]
        [bool]$SkipDevelopment
    )

    Write-Host "升级 pip / Upgrading pip"
    & $PythonExe -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) {
        throw "pip 升级失败 / Failed to upgrade pip"
    }

    Write-Host "安装运行时依赖 / Installing runtime dependencies: $RequirementsFile"
    $runtimeArgs = @(
        "-m", "pip", "install",
        "--progress-bar", "off",
        "--retries", "5",
        "--timeout", "60",
        "-r", $RequirementsFile
    )
    & $PythonExe @runtimeArgs
    if ($LASTEXITCODE -ne 0) {
        throw "运行时依赖安装失败 / Failed to install runtime dependencies"
    }

    if ((-not $SkipDevelopment) -and (Test-Path $DevRequirementsFile)) {
        Write-Host "安装开发依赖 / Installing development dependencies: $DevRequirementsFile"
        $devArgs = @(
            "-m", "pip", "install",
            "--progress-bar", "off",
            "--retries", "5",
            "--timeout", "60",
            "-r", $DevRequirementsFile
        )
        & $PythonExe @devArgs
        if ($LASTEXITCODE -ne 0) {
            throw "开发依赖安装失败 / Failed to install development dependencies"
        }
    }
}

function Invoke-EnvironmentCheck {
    <#
    .SYNOPSIS
        运行环境验证脚本 / Run the environment validation script.

    .DESCRIPTION
        调用 scripts/check_env.py；可通过 StrictCuda 参数要求 CUDA 必须可用。
        Invoke scripts/check_env.py; StrictCuda can require CUDA availability.

    Params：
        [string] $PythonExe - Python 可执行文件路径 / Path to the Python executable.
        [string] $CheckScript - 环境验证脚本路径 / Path to the validation script.
        [bool] $RequireCuda - 是否要求 CUDA / Whether CUDA is required.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PythonExe,

        [Parameter(Mandatory = $true)]
        [string]$CheckScript,

        [Parameter(Mandatory = $true)]
        [bool]$RequireCuda
    )

    Write-Host "验证环境 / Validating environment"
    $checkArgs = @($CheckScript)
    if ($RequireCuda) {
        $checkArgs += "--strict-cuda"
    }

    & $PythonExe @checkArgs
    if ($LASTEXITCODE -ne 0) {
        throw "环境验证失败 / Environment validation failed"
    }
}

try {
    $repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    if ([string]::IsNullOrWhiteSpace($EnvPrefix)) {
        $EnvPrefix = Join-Path $repoRoot ".conda"
    }
    $EnvPrefix = [System.IO.Path]::GetFullPath($EnvPrefix)

    $environmentFile = Join-Path $repoRoot "environment.yml"
    $requirementsFile = Join-Path $repoRoot "requirements.txt"
    $devRequirementsFile = Join-Path $repoRoot "requirements-dev.txt"
    $checkScript = Join-Path $repoRoot "scripts/check_env.py"

    if (-not (Test-Path $environmentFile)) {
        throw "缺少 environment.yml / Missing environment.yml: $environmentFile"
    }
    if (-not (Test-Path $requirementsFile)) {
        throw "缺少 requirements.txt / Missing requirements.txt: $requirementsFile"
    }

    if ($UseProxy) {
        Set-ProxyEnvironment -ProxyAddress $ProxyAddress
        Write-Host "已启用代理 / Proxy enabled: $ProxyAddress"
    }

    $condaExe = Find-Conda
    Write-Host "使用 Conda / Using Conda: $condaExe"

    Install-CondaEnvironment `
        -CondaExe $condaExe `
        -Prefix $EnvPrefix `
        -EnvironmentFile $environmentFile `
        -RecreateEnvironment ([bool]$Recreate)

    $pythonExe = Get-PythonExecutable -Prefix $EnvPrefix
    if (-not (Test-Path $pythonExe)) {
        throw "未找到环境 Python / Python was not found in the environment: $pythonExe"
    }

    Install-PythonDependencies `
        -PythonExe $pythonExe `
        -RequirementsFile $requirementsFile `
        -DevRequirementsFile $devRequirementsFile `
        -SkipDevelopment ([bool]$SkipDev)

    Invoke-EnvironmentCheck `
        -PythonExe $pythonExe `
        -CheckScript $checkScript `
        -RequireCuda ([bool]$StrictCuda)

    Write-Host ""
    Write-Host "环境安装完成 / Environment setup completed"
    Write-Host "激活环境 / Activate the environment:"
    Write-Host "  conda activate `"$EnvPrefix`""
    Write-Host "若激活前提示 conda init，请执行 conda init powershell 后重启终端；日常使用也可直接运行 start.bat。"
    Write-Host "If activation asks for conda init, run conda init powershell and restart the terminal; start.bat also works without manual activation."
    Write-Host "启动程序 / Start the application:"
    Write-Host "  .\start.bat"
    exit 0
}
catch {
    Write-Error $_
    exit 1
}
