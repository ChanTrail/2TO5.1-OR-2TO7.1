# -*- coding: utf-8 -*-

# Release 前端构建函数 / Release frontend build functions

# 该文件提供 Vue 前端构建与构建产物复制函数，由 build_release_package.ps1 加载。

# This file provides Vue frontend build and build-output copy functions loaded by build_release_package.ps1.



function Build-Frontend {
    <#
    .SYNOPSIS
        安装前端依赖并构建 Vue 静态产物 / Install frontend dependencies and build Vue static assets.

    .DESCRIPTION
        使用 pnpm 的锁定文件进行可复现安装，随后执行 vue-tsc 与 Vite 构建。
        Use the pnpm lockfile for reproducible installation, then run vue-tsc and the Vite build.

    Params：
        [string] $FrontendRoot - 前端源码目录 / Frontend source directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$FrontendRoot
    )

    Invoke-NativeCommand `
        -FilePath "pnpm" `
        -Arguments @("-C", $FrontendRoot, "install", "--frozen-lockfile") `
        -FailureMessage "前端依赖安装失败 / Frontend dependency installation failed"

    Invoke-NativeCommand `
        -FilePath "pnpm" `
        -Arguments @("-C", $FrontendRoot, "build") `
        -FailureMessage "前端构建失败 / Frontend build failed"
}

function Copy-FrontendBuild {
    <#
    .SYNOPSIS
        将前端构建产物复制到便携包 / Copy frontend build output into the portable package.

    .DESCRIPTION
        复制前检查 index.html，确保失败构建不会进入 Release。
        Check index.html before copying so a failed build cannot enter the Release.

    Params：
        [string] $FrontendRoot - 前端源码目录 / Frontend source directory.
        [string] $PackageRoot - 打包根目录 / Package root directory.

    .OUTPUTS
        无 / None
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$FrontendRoot,

        [Parameter(Mandatory = $true)]
        [string]$PackageRoot
    )

    $distSource = Join-Path $FrontendRoot "dist"
    $indexFile = Join-Path $distSource "index.html"
    if (-not (Test-Path $indexFile)) {
        throw "缺少前端构建产物 / Missing frontend build output: $indexFile"
    }

    $distDestination = Join-Path $PackageRoot "frontend/dist"
    if (Test-Path $distDestination) {
        Remove-Item -LiteralPath $distDestination -Recurse -Force
    }
    Copy-ReleaseDirectory -Source $distSource -Destination $distDestination
}
