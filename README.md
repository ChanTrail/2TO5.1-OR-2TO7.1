# 🎵 立体声转 5.1 & 7.1 声道混音工具

[简体中文](README.md) | [English](README.en.md)

<p align="center">
  <strong>Web GUI 版本 v4.1.0</strong><br>
  <em>将普通立体声音频转换为沉浸式环绕声体验</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-4.1.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/python-3.12-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-GPL--3.0-orange.svg" alt="License">
  <img src="https://img.shields.io/badge/platform-Windows-lightgrey.svg" alt="Platform">
</p>

---

## 📖 简介

立体声转 5.1 & 7.1 声道混音工具是一款音频转换应用，可将普通立体声（2.0）音频转换为家庭影院级别的 **5.1** 或 **7.1** 环绕声格式。

本工具支持两类音频源分离模型：**BS-RoFormer** 音乐六轨模型可将音乐分解为人声、低音、鼓声、吉他、钢琴、其他等独立音轨；影视剧方向提供 **Bandit v2 DnR**、**DBS-TIGER** 与 **SFC-LoCoformer** 三个三分离模型，可将影视音频分解为对白、音乐、音效。Web GUI 会根据所选模型自动使用对应的声道布局并标注权重许可，最终输出 FLAC 多声道音频。

**开发者**: ChanTrail

## ✨ 功能特点

### 🎛️ Vue Web GUI 可视化界面

- **Vue 3 + shadcn-vue**：组件化设置页与混音页
- **响应式布局**：桌面、平板与窄屏窗口自适应排列
- 实时预览混音效果
- **逐声道电平表桥**：环绕示意图与声道卡片均带实时电平显示（post-fader 峰值，dB 刻度色区与峰值保持），静音、独奏与音量调整即时反映在表桥上
- 可视化环绕声声道布局
- 支持独奏/静音单个声道

### 🔊 智能音频处理

- **双模式转换**：支持 5.1 和 7.1 环绕声格式
- **多模型支持**：可在设置页面切换 BS-RoFormer 与三个影视剧模型（Bandit v2 / DBS-TIGER / SFC-LoCoformer），卡片直接标注推荐、特点标签与权重许可
- **音乐布局**：前方完整保留立体声伴奏，人声以中置为锚并以去相关宽度分量进入左右前恢复自然宽度（非干声复制），低音前方全频保留，环绕为引擎去相关派生的伴奏氛围
- **影视剧布局**：对白 100% 只进中置（SMPTE/Dolby 影院标准），音乐/音效前置，环绕为引擎去相关派生的包围感，LFE 低通处理
- **智能音频分离**：将音频分离为多个独立音轨
- **参考级采样率链**：分离按模型原生采样率进行（音乐/DBS/SFC 44.1 kHz、Bandit v2 48 kHz），混音与导出统一 48 kHz（多声道行业标准）；采样率转换使用 soxr 参考级重采样（阻带抑制约 -145 dB），非普通线性插值
- **自定义声道配置**：自由调整每个声道的音源和音量
- **配置槽功能**：自由添加、重命名、覆盖和删除混音预设，音乐与影视剧完全独立、再按声道模式隔离并保存到本地 `config/` 目录

### 📦 批量处理

- 支持多文件批量处理
- 一键应用配置到所有文件
- 智能跳过已处理文件
- 实时显示分离进度

### 🚀 高性能

- **GPU 加速**：支持 NVIDIA CUDA 与 Intel Arc / Core Ultra XPU 加速
- **CPU 模式**：没有兼容的 CUDA 或 Intel XPU 设备时仍可使用
- **高质量输出**：FLAC 无损格式

## 💻 系统要求

| 项目     | 最低要求          | 推荐配置                      |
| -------- | ----------------- | ----------------------------- |
| 操作系统 | Windows 10        | Windows 10/11                 |
| Python   | 3.12              | 3.12（Conda 自动安装）        |
| Node.js  | 20                | 24 LTS（用于构建 Vue 前端）   |
| pnpm     | 12                | 12.23.x（前端包管理器）        |
| 显卡     | -                 | NVIDIA CUDA GPU 或 Intel Arc / Core Ultra XPU |
| 内存     | 8GB               | 16GB+                         |
| 磁盘空间 | 15GB              | 25GB+                         |

> **注意**：当前 Windows Triton 轮子为 `cp312`，因此开发环境固定使用 **Python 3.12**。
>
> **便携包说明**：Release 便携包已内置 Python、FFmpeg、Intel XPU 版 PyTorch、前端构建产物与全部模型权重；普通用户无需安装 Python、Node.js、pnpm 或 Conda。表中 Python/Node.js/pnpm 要求仅适用于源码运行与开发。

## 📦 Release 便携包（普通用户推荐）

[GitHub Releases](https://github.com/dfdfsdf-hub/2TO5.1-OR-2TO7.1/releases) 提供 Windows x64 解压即用便携包，包含 PyTorch 2.8.0+xpu 运行环境、FFmpeg、Vue 前端构建产物与全部 6 个模型权重：

1. 下载最新版本中的全部 `2TO5.1-OR-2TO7.1-v*-windows-x64-portable.7z.*` 分卷；`*.sha256` 文件可用于校验完整性。
2. 将所有分卷放在同一目录，用 7-Zip 解压 `.7z.001`；其余分卷会自动连续读取。
3. 建议解压到较短路径（例如 `D:\2TO5.1-OR-2TO7.1`），然后直接运行 `start.bat`。
4. 使用 Intel Arc / Core Ultra GPU 时请安装受支持的最新 Intel 显卡驱动；没有可用 XPU 时程序会回退到 CPU。

> ⚠️ 便携包包含 SFC-LoCoformer 权重，其许可证为 **CC BY-NC-SA 4.0 非商业许可**；公开发布处理结果或再分发权重前，请确认各模型许可要求。

## 🛠️ 源码运行与开发环境安装

### 方式一：一键安装（推荐）

在项目根目录双击或执行：

```bat
envInstall.bat
```

该脚本会依次完成：

1. 查找本机 Conda；
2. 在项目内创建 `.conda` 环境；
3. 安装 Python 3.12、pip 与 FFmpeg；
4. 安装 CUDA 12.9 版 PyTorch 与其他 Python 依赖；
5. 安装开发工具（pytest、black、isort、flake8）；
6. 运行环境验证。

如果网络不稳定，可以尝试使用本地代理：

```bat
envInstall.bat -UseProxy
```

也可以显式指定代理协议和地址：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -UseProxy -ProxyAddress "http://192.168.1.5:10808"
```

SOCKS5 代理示例：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -UseProxy -ProxyAddress "socks5://192.168.1.5:10808"
```

### 方式二：手动安装

```powershell
# 克隆仓库
git clone https://github.com/ChanTrail/2TO5.1-OR-2TO7.1.git
cd 2TO5.1-OR-2TO7.1

# Windows 中文环境下建议启用 UTF-8，避免 Conda 读取中英双语注释时出现编码警告
$env:PYTHONUTF8 = "1"

# 创建项目内 Conda 环境
conda env create --prefix .\.conda --file .\environment.yml --yes

# 激活环境（Conda 需要完整前缀路径）
conda activate "$PWD\.conda"

# 如果提示 Run 'conda init' before 'conda activate'，请先执行：
# conda init powershell
# 然后重启终端；日常使用也可以直接双击 start.bat，无需手动激活。

# 安装运行时依赖
python -m pip install -r requirements.txt

# 可选：安装开发依赖
python -m pip install -r requirements-dev.txt

# 验证环境
python -X utf8 scripts/check_env.py
```

### Intel XPU 开发环境（Intel Arc / Core Ultra）

```powershell
$env:PYTHONUTF8 = "1"
conda env create --prefix .\.conda-xpu --file .\environment-xpu.yml --yes
& ".\.conda-xpu\python.exe" -m pip install -r .\requirements-xpu.txt
$env:PATH = "$PWD\.conda-xpu;$PWD\.conda-xpu\Library\bin;$PWD\.conda-xpu\Scripts;$env:PATH"
& ".\.conda-xpu\python.exe" -X utf8 .\scripts\check_env.py --require-xpu-device
```

`start.bat` 会优先选择 `.conda-xpu`，因此创建并验证该环境后，直接运行启动脚本即可使用 Intel XPU。

### 仅安装运行时依赖

如果不需要测试和格式化工具：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -SkipDev
```

### 重建环境

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -Recreate
```

### 🖥️ Vue 前端依赖

前端位于 `frontend/`，统一使用 **pnpm**，不要使用 npm 安装项目依赖。Node.js 20+ 推荐通过 Corepack 启用 pnpm：

```powershell
corepack enable
corepack prepare pnpm@12.23.0 --activate

cd frontend
pnpm install
pnpm build
```

`start.bat` 会在缺少 `frontend/dist/` 时自动执行 `pnpm build`，随后由 Flask 托管构建产物。开发联调时可运行：

```powershell
# 终端 1：Flask API
python -X utf8 web_mixer.py

# 终端 2：Vite 开发服务器，/api 已代理到 127.0.0.1:5000
cd frontend
pnpm dev
```

## 🤖 模型文件

模型权重体积较大，不随仓库分发。所有模型权重与配套 YAML 配置均已统一托管在 [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator)；请根据要使用的模型下载对应权重：

| 模型 | 输出 stem | 推荐权重 | 权重下载 |
| ---- | --------- | -------- | -------- |
| BS-RoFormer SW Fixed / Logic | `vocals`, `bass`, `drums`, `guitar`, `piano`, `other` | `BS-Rofo-SW-Fixed.ckpt` 等 | [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator) |
| Bandit v2 DnR | `speech`, `music`, `sfx` | `bandit_v2_multi.ckpt`（约 149 MB） | [ChanTrail/Separator 直链](https://huggingface.co/ChanTrail/Separator/resolve/main/bandit_v2_multi.ckpt) |
| DBS-TIGER DnR | `music`, `sfx`, `speech` | `dbs_tiger_dnr.safetensors`（约 4 MB，仅 1M 参数） | [ChanTrail/Separator 直链](https://huggingface.co/ChanTrail/Separator/resolve/main/dbs_tiger_dnr.safetensors) |
| SFC-LoCoformer Medium DnR | `speech`, `music`, `sfx` | `sfc_locoformer_medium_dnr.pth`（约 128 MB） | [ChanTrail/Separator 直链](https://huggingface.co/ChanTrail/Separator/resolve/main/sfc_locoformer_medium_dnr.pth) |

下载后放置规则：

| 文件类型       | 目录                  |
| -------------- | --------------------- |
| 模型权重       | `separator/models/`  |
| 模型 YAML 配置 | `separator/configs/` |

Bandit v2 的 YAML 配置 `bandit_v2_multi_config.yaml` 已随仓库提供，只需从统一镜像下载 `bandit_v2_multi.ckpt` 并放入 `separator/models/`。精简权重 MD5 为 `295052a5d8743b1a48c1bbd1b211fa5e`。加载器会自动剥离 Lightning 的 `model.` 键名前缀，并过滤训练系统的额外状态。

> **声道说明**：官方 DnR 多语言 checkpoint 的底层网络输入为单声道。本适配层不会先把立体声折叠成单声道，而是分别处理左、右声道后再组成立体声 stem，从而保留影视音频原有的空间差异。

> **推理说明**：Bandit v2 使用上游推荐的 8 秒窗口、1 秒 hop 与 Hann 窗重叠相加，以降低长音频块边界接缝；实现会跳过不影响最终裁剪区的帧，因此不会执行参考实现中的无效边缘帧。默认 `batch_size=1` 优先保证 3-4 GB 显存显卡可用，RTX 4060 Laptop 实测峰值约 1.2 GB；高端显卡可在 `bandit_v2_multi_config.yaml` 中谨慎提高到 2-4。

> **许可提示**：DnR/Bandit 模型权重按原始发布方要求遵循 **CC BY-SA 4.0**。再分发权重或公开发布处理结果前，请确认署名与相同方式共享要求。

**DBS-TIGER**（清华，2026）是动态频带切分影视剧分离模型，仅约 1M 参数。从统一镜像下载 `dbs_tiger_dnr.safetensors` 后放入 `separator/models/`，无需重命名（YAML 配置 `dbs_tiger_dnr_config.yaml` 已随仓库提供）。模型为单声道 44.1 kHz，输出顺序固定为 `music/sfx/speech`；推理使用 6 秒窗口、1.5 秒 hop 与 Hann 窗重叠相加，RTX 4060 Laptop 实测立体声峰值约 2.3 GB。代码与权重均为 **Apache-2.0**，许可最为宽松。

**SFC-LoCoformer**（AIST/MERL，IEEE TASLP 2026）是频谱特征压缩影视剧分离模型，medium 约 16M 参数，是已发表基准中分离质量最强的影视剧模型之一。从统一镜像下载 `sfc_locoformer_medium_dnr.pth` 后放入 `separator/models/`，无需重命名（YAML 配置 `sfc_locoformer_dnr_config.yaml` 已随仓库提供）。模型为单声道 44.1 kHz，输出顺序固定为 `speech/music/sfx`；checkpoint 同时包含原始与 EMA 权重，默认使用 EMA 权重（可在配置中切换）；推理使用 8 秒窗口、2 秒 hop 与 Hann 窗重叠相加，RTX 4060 Laptop 实测立体声峰值约 3.8 GB（显存充足的显卡可在配置中恢复上游 12 秒窗口）。

> ⚠️ **许可警示**：SFC-LoCoformer 的代码为 MIT，但**权重为 CC BY-NC-SA 4.0 非商业许可**——严禁商业用途，公开发布处理结果前请确认署名与相同方式共享要求。设置页模型卡片会以红色徽章标注非商业许可。

> **影视剧模型选择建议**：Bandit v2 是唯一在 DnR v3（多语言）上训练的开放模型，非英语影视内容优先考虑；DBS-TIGER 许可最干净、显存占用最低（约 2.2 GB），适合商用与低显存设备，但其 LSTM 路由架构使推理速度为三者最慢（RTX 4060 实测约 1.4x 实时）；SFC-LoCoformer 基准质量最强、速度最快（约 3x 实时），但仅限非商业用途。三者均在 DnR v2/v3 英语为主的语料上训练，实际效果建议按内容试听选择。

默认模型注册文件为 `models.yaml`，按音源模式分组、以结构化字段描述每个模型：

```yaml
music:        # 音源模式分组：music（音乐六轨）或 cinematic（影视三分离）
  - name: BS-RoFormer SW Fixed          # 展示名称
    separator: bs_roformer              # 推理后端类型
    model_files: [BS-Rofo-SW-Fixed.ckpt]  # 权重候选，第一个已下载的生效
    config_file: BS-Rofo-SW-Fixed.yaml  # separator/configs/ 中的 YAML 配置
    description: 模型介绍               # 展示在设置页卡片上
    recommended: true                   # 该模式推荐模型（每组应唯一）
    feature_tag: 质量最强               # 特点标签
```

`model_files` 可声明多个等价候选文件，程序按顺序使用第一个已下载的文件；许可徽章按 `separator` 类型自动附加，无需在 YAML 中声明。组内列表顺序即设置页展示顺序。

常用布局：

| 音源布局 | 适用模型 | stem |
| -------- | -------- | ---- |
| `music` | BS-RoFormer | `vocals / bass / drums / guitar / piano / other` |
| `cinematic` | Bandit v2 DnR、DBS-TIGER、SFC-LoCoformer | `speech / music / sfx` |

模型列表只在 Web GUI 启动时扫描；下载新权重后请重启程序。

## 🚀 快速开始

### 方式一：双击启动

```text
双击 start.bat
```

### 方式二：命令行启动

```powershell
conda activate "$PWD\.conda"
python -X utf8 main.py
```

`start.bat` 会优先使用 `.conda-xpu`，其次使用 `.conda` 环境，并自动把对应环境中的 FFmpeg 加入 `PATH`，并在缺少前端构建产物时调用 `pnpm build`；同时兼容旧版整合包中的 `Python/` 目录。

### 使用流程

1. **启动程序** → 自动打开浏览器访问 Web GUI；
2. **选择处理模式** → GPU（推荐）或 CPU；
3. **选择分离模型** → 使用已下载的模型；
4. **选择声道模式** → 5.1 或 7.1；
5. **选择输入/输出目录** → 开始处理；
6. **调整混音** → 实时预览并保存配置（如需更换模型或目录，可点击状态栏「返回设置」回到设置页，分离缓存会保留复用）；
7. **导出文件** → 获得 FLAC 多声道音频。
8. **退出程序** → 全部导出完成后不会自动关闭，点击页面右上角「退出」按钮手动结束，并可选择是否清理临时文件。

## 🧪 语法检查与验证

当前 CI **仅执行语法检查，不运行功能测试**；检查范围包括 Python、YAML、PowerShell、TypeScript 与 Vue 模板。工作流定义见 `.github/workflows/ci.yml`。

```bat
REM Python 与 YAML 语法检查
python -X utf8 scripts/check_syntax.py

REM 运行环境验证
python -X utf8 scripts/check_env.py

REM 严格要求 NVIDIA CUDA 可用
python -X utf8 scripts/check_env.py --strict-cuda

REM 检查 Intel XPU wheel 构建类型
python -X utf8 scripts/check_env.py --require-xpu-build

REM 在 Intel GPU 主机上强制执行 XPU 张量测试
python -X utf8 scripts/check_env.py --require-xpu-device
```

前端类型检查与构建：

```powershell
cd frontend
pnpm typecheck
pnpm build
```

需要额外功能验证时，可在根目录 `test/` 中放置临时验证脚本；该目录不是 CI 自动执行的测试套件。

### Release 打包（维护者）

Intel XPU 便携包由 `.github/workflows/release-windows.yml` 在 `windows-2022` 上构建：使用 `environment-xpu.yml` 与 `requirements-xpu.txt` 创建 `.conda-xpu` 环境，并在压缩前强制检查 PyTorch 必须为 `2.8.0+xpu`。手动运行工作流时选择 `feature/intel-xpu` 分支，输入与 `main.py` 一致的 `v4.1.0` 标签；`release_sha` 留空即可使用当前所选分支提交。工作流会创建或更新对应 Release，并上传全部 7z 分卷及 SHA256 校验文件。GitHub 托管运行器没有用户本机的 Intel Arc 硬件，因此 XPU 设备张量测试仍需在目标电脑上完成。

本地调试打包流程（不安装环境、不下载模型、不压缩）：

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build_release_package.ps1 `
  -SkipEnvironment -SkipModels -SkipCompression `
  -WorkRoot test/release-work -OutputRoot test/release-artifacts
```

完整本地打包需要 Conda、7-Zip、Node.js/pnpm、稳定网络以及至少 25GB 可用磁盘；日常使用请优先依赖 GitHub Actions。

## 📁 目录结构

```text
2TO5.1-OR-2TO7.1/
├── main.py                    # 主程序入口
├── web_mixer.py               # Web GUI 服务器
├── models.yaml                # 模型注册文件（YAML）
├── environment.yml            # CUDA 开发环境定义
├── requirements.txt           # CUDA 开发依赖
├── environment-xpu.yml        # Intel XPU 环境定义
├── requirements-xpu.txt       # Intel XPU 运行依赖
├── requirements-dev.txt       # 开发、测试与格式检查依赖
├── pyproject.toml             # Black/isort/pytest 配置
├── envInstall.bat             # Conda 环境一键安装入口
├── start.bat                  # 启动脚本
├── scripts/                   # 环境、检查、打包与命令行工具脚本
│   ├── setup_env.ps1          # Conda 环境安装脚本
│   ├── check_env.py           # 环境验证脚本
│   ├── check_syntax.py        # Python/YAML 语法检查脚本
│   ├── build_release_package.ps1 # Windows Release 便携包编排脚本
│   ├── release/               # Release 打包模块化函数
│   └── separate_cli.bat       # 命令行分离实现
├── .github/workflows/         # GitHub Actions 工作流
│   ├── ci.yml                 # 仅执行语法检查的 CI
│   └── release-windows.yml    # Windows 便携包 Release 打包与上传
├── web_core/                  # Web GUI 核心逻辑
│   ├── model_registry.py      # 模型类型/音源布局注册
│   ├── channel_layouts.py     # 音乐与影视剧默认布局
│   ├── config_store.py        # 配置槽本地文件存储
│   └── audio_mixing.py        # stem 加载、低通与混音
├── frontend/                  # Vue 3 + shadcn-vue 前端
│   ├── index.html             # Vite 入口页面
│   ├── package.json           # pnpm 脚本与前端依赖
│   ├── pnpm-lock.yaml         # pnpm 锁定文件
│   ├── vite.config.ts         # 构建与 API 代理配置
│   ├── components.json        # shadcn-vue 组件配置
│   └── src/                   # API、状态、布局、页面与组件
├── separator/                # 音频分离模块
│   ├── inference.py           # 推理脚本
│   ├── configs/               # 模型配置
│   └── models/                # 模型实现与权重目录
│       ├── bs_roformer/       # BS-RoFormer 模型实现
│       ├── bandit_v2/         # Bandit v2 模型实现与许可说明
│       ├── dbs_tiger/         # vendored DBS-TIGER 代码、适配器与 Apache-2.0 许可
│       └── sfc_locoformer/    # vendored SFC-LoCoformer 代码、适配器与 MIT/非商业许可说明
├── config/                    # 用户混音配置槽（运行时生成，已忽略）
├── temp/                      # 临时文件目录（运行时生成，已忽略）
├── .conda/                    # 项目内 Conda 环境（本地生成，已忽略）
└── LICENSE                    # 许可证
```

## 🎚️ 声道配置

Web GUI 会根据模型音源布局自动选择默认配置；所有音量仍可在页面中手动微调。早期版本保存的配置槽仍包含旧的干声复制路由，请在混音页使用「重置为默认配置」后再保存，以获得行业标准的锚定与去相关处理。

7.1 输出文件遵循 FLAC/WAV 标准写入顺序 **L、R、C、LFE、LB、RB、LS、RS**（后环绕先于侧环绕）；界面中的声道卡片排列仅用于编辑，不代表文件写入顺序。

> **行业标准设计**：两种布局均遵循参考级上混实践（Dolby Pro Logic II / DTS Neural:X / Penteo 等）——直达声内容只做锚定分配，**绝不以干声复制进多个声道**（干声复制会在听音位产生梳状滤波、破坏定位并造成电平双重计数）。送入环绕声道的所有内容由混音引擎统一做**去相关处理**：以幅度平坦、相位随机的 FIR 卷积并叠加声道专属微延迟（8–17 ms，利用哈斯效应保持前方定位），频响保持平坦、能量守恒，但波形与前方声道及其他环绕声道均不相关（实测互相关系数 ≤ 0.2，低于 Dolby 约 0.3 的参考阈值）。LFE 只接收经 **120 Hz 低通** 派生的分量。

### 音乐六轨 `music`

#### 5.1 声道布局

遵循沉浸式音乐混音与参考级上混器（Dolby Pro Logic II 音乐模式 Center Width）的实践：前方立体声对以原电平完整保留全部伴奏 stem（忠于原始立体声混音）；**主唱以中置为锚**——这是中置声道存在的意义，可在所有听音位保持稳定的中央定位；同时人声以低电平（-9 dB）**去相关宽度分量**进入左右前，为纯中置人声恢复自然的宽度感——宽度分量以幅度平坦、相位随机的 FIR 派生且左右种子不同，与中置及彼此均不相干，不是干声复制；低音在前方**全频**保留（低音乐器泛音远超 120 Hz 上限），LFE 仅接收低通派生分量，与影院低音管理逻辑一致；环绕只承载伴奏氛围（无人声、无低音）。

| 声道        | 默认音源与相对音量                                        |
| ----------- | --------------------------------------------------------- |
| 左前 (L)    | bass.L/drums.L/guitar.L/piano.L/other.L 100% + vocals mono 35%（去相关） |
| 右前 (R)    | bass.R/drums.R/guitar.R/piano.R/other.R 100% + vocals mono 35%（去相关） |
| 中置 (C)    | vocals mono 100%                                          |
| 低音 (LFE)  | bass mono 32%，120 Hz 低通                                 |
| 左环绕 (LS) | drums.L 25% + guitar.L/piano.L/other.L 35%（引擎去相关）   |
| 右环绕 (RS) | drums.R 25% + guitar.R/piano.R/other.R 35%（引擎去相关）   |

#### 7.1 声道布局

前方 L/R/C/LFE 与侧环绕同 5.1；后环绕电平更低，且使用独立的去相关种子与更长微延迟：

| 声道          | 默认音源与相对音量                                       |
| ------------- | ------------------------------------------------------- |
| 左环绕 (LS)   | drums.L 25% + guitar.L/piano.L/other.L 35%（去相关）     |
| 右环绕 (RS)   | drums.R 25% + guitar.R/piano.R/other.R 35%（去相关）     |
| 左后环绕 (LB) | drums.L 18% + guitar.L/piano.L/other.L 25%（去相关）     |
| 右后环绕 (RB) | drums.R 18% + guitar.R/piano.R/other.R 25%（去相关）     |

### 影视剧三分离 `cinematic`

影视剧布局遵循 SMPTE/Dolby 电影混音标准：**对白 100% 只进中置**——影院实践从不把对白复制到左右前，以保证所有座位对白锚定银幕中央且清晰度不受梳状滤波影响；配乐与音效在左右前保持立体声银幕定位；环绕中的配乐/音效为引擎去相关派生（非干声复制），与影院混音实现包围感的方式一致；LFE 只接收经 **120 Hz 低通** 后的音效分量。

#### 5.1 声道布局

| 声道        | 默认音源与相对音量                              |
| ----------- | ----------------------------------------------- |
| 左前 (L)    | music.L 100% + sfx.L 100%                      |
| 右前 (R)    | music.R 100% + sfx.R 100%                      |
| 中置 (C)    | speech mono 100%                                |
| 低音 (LFE)  | sfx mono 32%，120 Hz 低通                       |
| 左环绕 (LS) | music.L 35% + sfx.L 25%                         |
| 右环绕 (RS) | music.R 35% + sfx.R 25%                         |

#### 7.1 声道布局

前方 L/R/C/LFE 与 5.1 相同；侧环绕承担主要包围感，后环绕再低约 3 dB：

| 声道          | 默认音源与相对音量          |
| ------------- | --------------------------- |
| 左环绕 (LS)   | music.L 35% + sfx.L 25%     |
| 右环绕 (RS)   | music.R 35% + sfx.R 25%     |
| 左后环绕 (LB) | music.L 25% + sfx.L 18%     |
| 右后环绕 (RB) | music.R 25% + sfx.R 18%     |

> **说明**：Bandit v2 的 `sfx` stem 同时包含硬效果与环境声，无法自动区分。默认配置采用保守折中；如果环绕中的爆炸、撞击等瞬态效果过于突出，请在 Web GUI 中降低环绕声道的 `sfx` 音量。LFE 留空也是常见且合理的选择。

## 🔧 技术架构

```text
┌─────────────────────────────────────────────────────────┐
│             Vue 3 + shadcn-vue (Vite Build)              │
├─────────────────────────────────────────────────────────┤
│  SetupView             │           MixerView             │
│  - 处理模式/模型选择    │           - 声道混音配置        │
│  - 声道模式/目录        │           - 实时预览            │
│  - 处理进度显示         │           - 配置槽管理          │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼ REST API
┌─────────────────────────────────────────────────────────┐
│                  Flask API + Static Host                 │
├─────────────────────────────────────────────────────────┤
│  /setup 与 /mixer 托管 Vue SPA；/api/* 提供原有接口      │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                 Audio Processing Engine                  │
├─────────────────────────────────────────────────────────┤
│  音源分离模型（多架构） │    PyDub + NumPy + SciPy         │
│  - 音乐/影视剧分离      │    + SoundFile                  │
│  - 多模型/多布局        │    - 声道混音/LFE 低通           │
│  - GPU/CPU 加速         │    - FLAC 编码                   │
└─────────────────────────────────────────────────────────┘
```

## ❓ 常见问题

<details>
<summary><strong>Q: 为什么必须使用 Python 3.12？</strong></summary>

当前 Windows Triton 轮子文件名包含 `cp312`，只兼容 Python 3.12。使用其他 Python 版本会导致依赖安装失败。

</details>

<details>
<summary><strong>Q: GPU 模式运行出错？</strong></summary>

请按实际使用的计算后端检查：

1. NVIDIA CUDA：确认 NVIDIA 显卡驱动正常；Intel XPU：确认 Intel Arc / Core Ultra 显卡驱动受支持且已安装；
2. Intel XPU 便携版应显示 PyTorch `2.8.0+xpu`，可运行 `python -X utf8 scripts/check_env.py --require-xpu-build` 检查；
3. NVIDIA CUDA 使用 `--strict-cuda` 检查；Intel XPU 使用 `--require-xpu-device` 执行真实设备张量测试；
4. 显存/共享内存需求取决于具体模型和配置；仍有问题时可切换 CPU 对照排查。

</details>

<details>
<summary><strong>Q: 找不到 FFmpeg？</strong></summary>

请通过 `envInstall.bat` 或 `environment.yml` 安装 CUDA 开发环境；Intel XPU 环境使用 `environment-xpu.yml` 与 `requirements-xpu.txt`。`start.bat` 会自动将所选环境的 `Library\bin` 加入 `PATH`。

</details>

<details>
<summary><strong>Q: 为什么输出是 FLAC 格式？</strong></summary>

FLAC 是无损压缩格式，可以保持原始音频质量、支持多声道音频，并且文件大小适中。

</details>

<details>
<summary><strong>Q: 模型权重为什么没有随仓库提供？</strong></summary>

模型权重体积较大，不适合提交到 Git 仓库。请从 HuggingFace 下载后放入 `separator/models/`。

</details>

<details>
<summary><strong>Q: 为什么看不到 Bandit v2 模型？</strong></summary>

Bandit v2 不是 BS-RoFormer 的 `.pth` 权重。请确认已下载约 149 MB 的 `bandit_v2_multi.ckpt` 并放入 `separator/models/`，然后重启 Web GUI。官方完整 Lightning checkpoint 也可以使用；程序会自动剥离 `model.` 键名前缀。

</details>

<details>
<summary><strong>Q: 为什么对白只进中置，而音乐人声却以宽度分量进入左右前？</strong></summary>

两种模式遵循各自的行业实践。**影视剧对白 100% 只进中置**是 SMPTE/Dolby 影院硬标准——对白必须在任何座位都清晰稳定，绝不进左右前。**音乐没有这样的强制标准**：沉浸式音乐混音中主唱通常以中置为锚，但纯粹中置的人声常被批评"挤、干、点前"；参考级上混器（Dolby Pro Logic II 音乐模式的 Center Width、DTS Neural:X）的机制正是中央锚定加前方宽度分布。因此本工具的音乐布局让主唱锚定中置、同时以低电平**去相关**宽度分量进入左右前——该分量经相位随机化 FIR 派生且左右种子不同，与中置及彼此都不相干。

需要特别强调：两种模式都**绝不把同一干声信号复制进多个声道**——干声复制会在听音位产生**梳状滤波**（频响马鞍形凹陷、人声浑浊），并因电平双重计数使主唱异常突出。环绕声道的氛围内容同样全部由引擎做去相关处理。

</details>

## 📋 主要依赖

### 核心依赖

- **Flask** - Web 服务器
- **PyDub** - 音频处理
- **NumPy** - 数值计算
- **SciPy** - Butterworth 低通滤波
- **SoundFile** - 音频文件 I/O
- **FFmpeg** - 音频解码/转码（由 Conda 提供）

### 深度学习

- **PyTorch 2.8.0+cu129** - CUDA 开发环境的深度学习框架
- **PyTorch 2.8.0+xpu** - Intel XPU 环境及 v4.1.0 XPU 便携包使用的深度学习框架
- **TorchAudio** - 音频处理
- **Einops** - 张量维度变换
- **BS-RoFormer** - 音乐六轨分离模型
- **Bandit v2** - 影视剧对白/音乐/音效分离模型

完整依赖列表请参见：

- `requirements.txt`：运行时依赖
- `requirements-dev.txt`：开发依赖
- `environment.yml` / `requirements.txt`：CUDA 开发环境
- `environment-xpu.yml` / `requirements-xpu.txt`：Intel XPU 环境

## 📄 许可证

本项目采用 GPL-3.0 许可证。详见 [LICENSE](LICENSE) 文件。

第三方组件与模型权重按其原始许可证分发或使用；其中 Bandit v2 适配代码同时保留上游 MIT 与 Apache-2.0 许可文本（见 `separator/models/bandit_v2/`），DnR/Bandit 模型权重按原始发布方要求遵循 CC BY-SA 4.0；DBS-TIGER 代码与权重均为 Apache-2.0（许可文本见 `separator/models/dbs_tiger/`）；SFC-LoCoformer 代码为 MIT（见 `separator/models/sfc_locoformer/`），但其权重为 **CC BY-NC-SA 4.0 非商业许可**，严禁商业用途。

## 🙏 致谢

- [BS-RoFormer](https://github.com/lucidrains/BS-RoFormer) - 音乐音频分离模型
- [Bandit v2](https://github.com/kwatcharasupat/bandit-v2) - 影视剧音频分离模型实现
- [Dynamic-Band-Splitting (DBS-TIGER)](https://github.com/JusperLee/Dynamic-Band-Splitting) - 动态频带切分影视剧分离模型（Apache-2.0）
- [spectral-feature-compression (SFC-LoCoformer)](https://github.com/kwatcharasupat/spectral-feature-compression) - 频谱特征压缩影视剧分离模型实现（代码 MIT）
- Zenodo record 12701995 - DnR 多语言权重的官方发布页（上游来源，非统一镜像）
- noblebarkrr/mvsepless_resources - Bandit v2 精简权重的上游镜像（上游来源，非统一镜像）
- [PyDub](https://github.com/jiaaro/pydub) - 音频处理库
- [Flask](https://flask.palletsprojects.com/) - Web 框架

---

<p align="center">
  <strong>立体声转 5.1 & 7.1 声道混音工具 v4.1.0</strong><br>
  <em>by ChanTrail</em>
</p>
