# -*- coding: utf-8 -*-

# Release 模型下载函数 / Release model download functions

# 该文件提供 Hugging Face 元数据读取、权重下载与完整性校验函数，由 build_release_package.ps1 加载。

# This file provides Hugging Face metadata loading, weight download, and integrity-validation functions loaded by build_release_package.ps1.



function Get-ModelDownloads {
    <#
    .SYNOPSIS
        返回 Release 需要包含的模型权重清单 / Return the model weight manifest required for the Release.

    .DESCRIPTION
        文件路径相对于 separator/models；下载地址基于统一 Hugging Face 镜像仓库。
        File paths are relative to separator/models; download URLs are based on the unified Hugging Face mirror.

    Params：
        [string] $Repository - Hugging Face 仓库名 / Hugging Face repository name.

    .OUTPUTS
        System.Object[]: 包含 RelativePath、Url、ExpectedSize 与 ExpectedSha256 的对象数组 / Object array containing RelativePath, Url, ExpectedSize, and ExpectedSha256.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Repository
    )

    $baseUrl = "https://huggingface.co/$Repository/resolve/main"
    # 使用 ${Repository} 显式限定变量名，避免 PowerShell 将 ?blobs 解析进变量名。
    # Use ${Repository} to delimit the variable name so PowerShell does not include ?blobs in it.
    $apiUrl = "https://huggingface.co/api/models/${Repository}?blobs=true"
    $files = @(
        "BS-Rofo-SW-Fixed.ckpt",
        "logic_bs_roformer.ckpt",
        "logic_roformer.pt",
        "bandit_v2_multi.ckpt",
        "dbs_tiger_dnr.safetensors",
        "sfc_locoformer_medium_dnr.pth"
    )

    # Hugging Face API 会返回 Git LFS 指针中的 SHA256 与字节数，用于下载后的强完整性校验。
    # The Hugging Face API returns the SHA256 and byte count from each Git LFS pointer,
    # enabling strong integrity validation after download.
    $apiResponse = $null
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            $apiResponse = Invoke-RestMethod `
                -Uri $apiUrl `
                -Method Get `
                -Headers @{ "User-Agent" = "2TO5.1-OR-2TO7.1-release-builder" } `
                -TimeoutSec 60
            break
        }
        catch {
            if ($attempt -eq 3) {
                throw "读取 Hugging Face 模型元数据失败 / Failed to read Hugging Face model metadata: $_"
            }
            Write-Host "读取模型元数据失败，准备重试 / Failed to read model metadata; retrying ($attempt/3): $_"
            Start-Sleep -Seconds 5
        }
    }
    if ($null -eq $apiResponse) {
        throw "Hugging Face 模型元数据为空 / Hugging Face model metadata is empty"
    }

    $metadataByName = @{}
    foreach ($sibling in @($apiResponse.siblings)) {
        $nameProperty = $sibling.PSObject.Properties["rfilename"]
        if ($null -eq $nameProperty -or [string]::IsNullOrWhiteSpace([string]$nameProperty.Value)) {
            continue
        }
        $metadataByName[[string]$nameProperty.Value] = $sibling
    }

    return @($files | ForEach-Object {
        $fileName = $_
        if (-not $metadataByName.ContainsKey($fileName)) {
            throw "Hugging Face 仓库缺少模型文件 / Model file is missing from the Hugging Face repository: $fileName"
        }

        $metadata = $metadataByName[$fileName]
        $lfsProperty = $metadata.PSObject.Properties["lfs"]
        if ($null -eq $lfsProperty -or $null -eq $lfsProperty.Value) {
            throw "模型文件缺少 Git LFS 元数据 / Model file lacks Git LFS metadata: $fileName"
        }
        $expectedSize = [int64]$lfsProperty.Value.size
        $expectedSha256 = [string]$lfsProperty.Value.sha256
        if ($expectedSize -le 0 -or [string]::IsNullOrWhiteSpace($expectedSha256)) {
            throw "模型文件 Git LFS 元数据无效 / Invalid Git LFS metadata for model file: $fileName"
        }

        [PSCustomObject]@{
            RelativePath = $fileName
            Url = "$baseUrl/$fileName"
            ExpectedSize = $expectedSize
            ExpectedSha256 = $expectedSha256.ToLowerInvariant()
        }
    })
}

function Confirm-ModelFileIntegrity {
    <#
    .SYNOPSIS
        校验模型权重的字节数与 SHA256 / Validate the byte count and SHA256 of a model weight.

    .DESCRIPTION
        使用 Hugging Face Git LFS 元数据进行强校验；任何不匹配都会抛出异常。
        Perform strong validation against Hugging Face Git LFS metadata; any mismatch throws.

    Params：
        [string] $Path - 待校验文件路径 / File path to validate.
        [long] $ExpectedSize - 预期字节数 / Expected byte count.
        [string] $ExpectedSha256 - 预期 SHA256（小写十六进制） / Expected SHA256 as lowercase hexadecimal.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [long]$ExpectedSize,

        [Parameter(Mandatory = $true)]
        [string]$ExpectedSha256
    )

    if (-not (Test-Path $Path)) {
        throw "模型文件不存在 / Model file does not exist: $Path"
    }

    $actualSize = (Get-Item -LiteralPath $Path).Length
    if ($actualSize -ne $ExpectedSize) {
        throw "模型文件大小不匹配 / Model file size mismatch: $Path（实际 / actual: $actualSize，预期 / expected: $ExpectedSize）"
    }

    $actualSha256 = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualSha256 -ne $ExpectedSha256.ToLowerInvariant()) {
        throw "模型文件 SHA256 不匹配 / Model file SHA256 mismatch: $Path（实际 / actual: $actualSha256，预期 / expected: $ExpectedSha256）"
    }
}

function Save-ModelFile {
    <#
    .SYNOPSIS
        下载单个模型权重并做基本完整性检查 / Download one model weight and perform a basic integrity check.

    .DESCRIPTION
        使用 curl 的断点续传写入临时文件，下载成功后再移动到最终位置。
        Use curl resumable download into a temporary file, then move it to the final location after success.

    Params：
        [string] $Url - 权重下载地址 / Model weight download URL.
        [string] $Destination - 最终文件路径 / Final file path.
        [long] $ExpectedSize - 预期字节数 / Expected byte count.
        [string] $ExpectedSha256 - 预期 SHA256 / Expected SHA256.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Url,

        [Parameter(Mandatory = $true)]
        [string]$Destination,

        [Parameter(Mandatory = $true)]
        [long]$ExpectedSize,

        [Parameter(Mandatory = $true)]
        [string]$ExpectedSha256
    )

    $destinationDirectory = Split-Path -Path $Destination -Parent
    [void](New-Item -ItemType Directory -Path $destinationDirectory -Force)

    if ((Test-Path $Destination) -and ((Get-Item -LiteralPath $Destination).Length -gt 0)) {
        Confirm-ModelFileIntegrity -Path $Destination -ExpectedSize $ExpectedSize -ExpectedSha256 $ExpectedSha256
        Write-Host "模型已存在且校验通过，跳过下载 / Model already exists and passed validation; skipping download: $Destination"
        return
    }

    $partialPath = "$Destination.part"
    Write-Host "下载模型 / Downloading model: $Url"
    $curlArguments = @(
        "--fail",
        "--location",
        "--retry", "5",
        "--retry-all-errors",
        "--connect-timeout", "30",
        "--continue-at", "-",
        "--output", $partialPath,
        $Url
    )
    Invoke-NativeCommand `
        -FilePath "curl.exe" `
        -Arguments $curlArguments `
        -FailureMessage "模型下载失败 / Model download failed: $Url"

    if (-not (Test-Path $partialPath)) {
        throw "模型下载后未找到临时文件 / Temporary model file was not found after download: $partialPath"
    }

    Move-Item -LiteralPath $partialPath -Destination $Destination -Force
    Confirm-ModelFileIntegrity -Path $Destination -ExpectedSize $ExpectedSize -ExpectedSha256 $ExpectedSha256
    $downloadedLength = (Get-Item -LiteralPath $Destination).Length
    Write-Host ("模型下载并校验完成 / Model downloaded and validated: {0} ({1:N1} MiB)" -f $Destination, ($downloadedLength / 1MB))
}

function Install-ModelWeights {
    <#
    .SYNOPSIS
        下载全部模型权重到便携包 / Download all model weights into the portable package.

    .DESCRIPTION
        按模型注册表中的六个权重文件逐项下载，并用 Hugging Face Git LFS 元数据验证大小与 SHA256。
        Download the six weight files from the model registry one by one, then validate size
        and SHA256 against Hugging Face Git LFS metadata.

    Params：
        [string] $PackageRoot - 打包根目录 / Package root directory.
        [string] $Repository - Hugging Face 模型仓库 / Hugging Face model repository.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PackageRoot,

        [Parameter(Mandatory = $true)]
        [string]$Repository
    )

    $modelRoot = Join-Path (Join-Path $PackageRoot "separator") "models"
    $downloads = Get-ModelDownloads -Repository $Repository
    foreach ($download in $downloads) {
        Save-ModelFile `
            -Url $download.Url `
            -Destination (Join-Path $modelRoot $download.RelativePath) `
            -ExpectedSize $download.ExpectedSize `
            -ExpectedSha256 $download.ExpectedSha256
    }

    foreach ($download in $downloads) {
        $modelPath = Join-Path $modelRoot $download.RelativePath
        if ((-not (Test-Path $modelPath)) -or ((Get-Item -LiteralPath $modelPath).Length -eq 0)) {
            throw "模型权重缺失或为空 / Model weight is missing or empty: $modelPath"
        }
    }
}
