# 🎵 Stereo to 5.1 & 7.1 Surround Mixing Tool

[简体中文](README.md) | [English](README.en.md)

<p align="center">
  <strong>Web GUI Version v4.1.0</strong><br>
  <em>Convert ordinary stereo audio into an immersive surround-sound experience</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-4.1.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/python-3.12-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-GPL--3.0-orange.svg" alt="License">
  <img src="https://img.shields.io/badge/platform-Windows-lightgrey.svg" alt="Platform">
</p>

---

## 📖 Introduction

The Stereo to 5.1 & 7.1 Surround Mixing Tool is an audio conversion application that transforms ordinary stereo (2.0) audio into home-theater-style **5.1** or **7.1** surround sound.

The tool supports two families of deep-learning separation models: **BS-RoFormer** for music stems such as vocals, bass, drums, guitar, piano, and other parts, and three cinematic dialogue/music/effects models — **Bandit v2 DnR**, **DBS-TIGER**, and **SFC-LoCoformer**. A Web GUI then lets you adjust the source and volume of each output channel, surfaces weight-license labeling, and exports multichannel FLAC audio.

**Developer**: ChanTrail

## ✨ Features

### 🎛️ Visual Vue Web GUI

- **Vue 3 + shadcn-vue**: component-based setup and mixer pages
- **Responsive layout**: adapts to desktop, tablet, and narrow windows
- Real-time mixing preview
- **Per-channel level meters**: the surround diagram and channel cards show live output levels (post-fader peaks with dB-scaled zones and peak hold); mute, solo, and volume adjustments are reflected on the meters instantly
- Visual surround channel layout
- Solo/mute support for individual channels

### 🔊 Intelligent Audio Processing

- **Dual output modes**: 5.1 and 7.1 surround formats
- **Multiple model support**: switch between BS-RoFormer and three cinematic models (Bandit v2 / DBS-TIGER / SFC-LoCoformer) on the settings page, with recommendation, feature tags and weight licenses labeled directly on the cards
- **Music layout**: preserves the full frontal stereo accompaniment, anchors vocals to center while restoring natural width through decorrelated width components in the fronts (never dry copies), keeps bass full-range in the fronts, and uses engine-decorrelated accompaniment ambience in the surrounds
- **Cinematic layout**: dialogue 100% center-only (SMPTE/Dolby theatrical standard), frontal music/effects, engine-decorrelated surround envelopment, and low-passed LFE
- **Intelligent source separation**: separates audio into multiple independent stems
- **Reference-grade sample-rate chain**: separation runs at each model's native rate (music/DBS/SFC 44.1 kHz, Bandit v2 48 kHz) while mixing and export unify at 48 kHz (the multichannel industry standard); sample-rate conversion uses soxr reference-grade resampling (about -145 dB stopband rejection) rather than ordinary linear interpolation
- **Custom channel configuration**: freely adjust the source and volume of each channel
- **Configuration slots**: freely add, rename, overwrite, and delete mixing presets — music and cinematic slots are fully independent, further isolated per channel mode, and saved to the local `config/` directory

### 📦 Batch Processing

- Process multiple files in batches
- Apply one configuration to all files
- Skip already processed files intelligently
- Display separation progress in real time

### 🚀 High Performance

- **GPU acceleration**: NVIDIA CUDA and Intel Arc / Core Ultra XPU support
- **CPU mode**: works when no compatible CUDA or Intel XPU device is available
- **High-quality output**: lossless FLAC format

## 💻 System Requirements

| Item             | Minimum          | Recommended                         |
| ---------------- | ---------------- | ----------------------------------- |
| Operating system | Windows 10       | Windows 10/11                       |
| Python           | 3.12             | 3.12 (installed automatically by Conda) |
| Node.js          | 20               | 24 LTS (for building the Vue frontend) |
| pnpm             | 12               | 12.23.x (frontend package manager)  |
| GPU              | -                | NVIDIA CUDA GPU or Intel Arc / Core Ultra XPU |
| Memory           | 8GB              | 16GB+                               |
| Disk space       | 15GB             | 25GB+                               |

> **Note**: the current Windows Triton wheel is built for `cp312`, so the development environment is pinned to **Python 3.12**.
>
> **Portable package note**: the Release portable package already contains Python, FFmpeg, Intel XPU PyTorch, frontend build output, and all model weights. Regular users do not need to install Python, Node.js, pnpm, or Conda. The Python/Node.js/pnpm requirements in the table apply only to running from source and development.

## 📦 Release Portable Package (recommended for regular users)

[GitHub Releases](https://github.com/dfdfsdf-hub/2TO5.1-OR-2TO7.1/releases) provides an extraction-ready Windows x64 portable package containing the PyTorch 2.8.0+xpu runtime, FFmpeg, Vue frontend build output, and all six model weights:

1. Download all `2TO5.1-OR-2TO7.1-v*-windows-x64-portable.7z.*` volumes from the latest release; the `*.sha256` file can be used to verify integrity.
2. Place all volumes in the same directory and extract `.7z.001` with 7-Zip; the remaining volumes are read automatically.
3. Extract to a short path (for example `D:\2TO5.1-OR-2TO7.1`), then run `start.bat` directly.
4. Install a supported current Intel graphics driver for Intel Arc / Core Ultra GPU processing; the application falls back to CPU when XPU is unavailable.

> ⚠️ The portable package contains the SFC-LoCoformer weight, which uses the **non-commercial CC BY-NC-SA 4.0 license**. Check every model license before publishing processed results or redistributing weights.

## 🛠️ Running from Source and Development Environment Setup

### Option 1: One-click setup (recommended)

Double-click or run the following file in the repository root:

```bat
envInstall.bat
```

The script performs these steps:

1. Locate the local Conda installation;
2. Create a project-local `.conda` environment;
3. Install Python 3.12, pip, and FFmpeg;
4. Install CUDA 12.9 PyTorch and other Python dependencies;
5. Install development tools (pytest, black, isort, flake8);
6. Validate the environment.

If the network is unstable, try the local proxy option:

```bat
envInstall.bat -UseProxy
```

You can also explicitly specify the proxy protocol and address:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -UseProxy -ProxyAddress "http://192.168.1.5:10808"
```

SOCKS5 proxy example:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -UseProxy -ProxyAddress "socks5://192.168.1.5:10808"
```

### Option 2: Manual setup

```powershell
# Clone the repository
git clone https://github.com/ChanTrail/2TO5.1-OR-2TO7.1.git
cd 2TO5.1-OR-2TO7.1

# On Chinese Windows systems, enabling UTF-8 avoids Conda encoding warnings
# when reading bilingual comments in environment.yml
$env:PYTHONUTF8 = "1"

# Create the project-local Conda environment
conda env create --prefix .\.conda --file .\environment.yml --yes

# Activate the environment (Conda requires the full prefix path)
conda activate "$PWD\.conda"

# If you see Run 'conda init' before 'conda activate', run:
# conda init powershell
# Then restart the terminal. For normal use, you can also double-click start.bat without manual activation.

# Install runtime dependencies
python -m pip install -r requirements.txt

# Optional: install development dependencies
python -m pip install -r requirements-dev.txt

# Validate the environment
python -X utf8 scripts/check_env.py
```

### Intel XPU development environment (Intel Arc / Core Ultra)

```powershell
$env:PYTHONUTF8 = "1"
conda env create --prefix .\.conda-xpu --file .\environment-xpu.yml --yes
& ".\.conda-xpu\python.exe" -m pip install -r .\requirements-xpu.txt
$env:PATH = "$PWD\.conda-xpu;$PWD\.conda-xpu\Library\bin;$PWD\.conda-xpu\Scripts;$env:PATH"
& ".\.conda-xpu\python.exe" -X utf8 .\scripts\check_env.py --require-xpu-device
```

`start.bat` prefers `.conda-xpu`, so launch the application directly after creating and validating this environment.

### Runtime-only installation

If testing and formatting tools are not needed:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -SkipDev
```

### Recreate the environment

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_env.ps1 -Recreate
```

### 🖥️ Vue frontend dependencies

The frontend lives in `frontend/` and uses **pnpm** exclusively. Do not install project dependencies with npm. On Node.js 20+, Corepack is the recommended way to enable pnpm:

```powershell
corepack enable
corepack prepare pnpm@12.23.0 --activate

cd frontend
pnpm install
pnpm build
```

When `frontend/dist/` is missing, `start.bat` automatically runs `pnpm build`, and Flask then serves the generated assets. For development, run:

```powershell
# Terminal 1: Flask API
python -X utf8 web_mixer.py

# Terminal 2: Vite dev server; /api is proxied to 127.0.0.1:5000
cd frontend
pnpm dev
```

## 🤖 Model Files

Model weights are large and are not distributed with this repository. All model weights and companion YAML configs are hosted in the unified [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator) mirror. Download the weights for the model family you want to use:

| Model | Output stems | Recommended weight | Weight download |
| ----- | ------------ | ------------------ | --------------- |
| BS-RoFormer SW Fixed / Logic | `vocals`, `bass`, `drums`, `guitar`, `piano`, `other` | `BS-Rofo-SW-Fixed.ckpt` and similar files | [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator) |
| Bandit v2 DnR | `speech`, `music`, `sfx` | `bandit_v2_multi.ckpt` (about 149 MB) | [ChanTrail/Separator direct link](https://huggingface.co/ChanTrail/Separator/resolve/main/bandit_v2_multi.ckpt) |
| DBS-TIGER DnR | `music`, `sfx`, `speech` | `dbs_tiger_dnr.safetensors` (about 4 MB, only 1M parameters) | [ChanTrail/Separator direct link](https://huggingface.co/ChanTrail/Separator/resolve/main/dbs_tiger_dnr.safetensors) |
| SFC-LoCoformer Medium DnR | `speech`, `music`, `sfx` | `sfc_locoformer_medium_dnr.pth` (about 128 MB) | [ChanTrail/Separator direct link](https://huggingface.co/ChanTrail/Separator/resolve/main/sfc_locoformer_medium_dnr.pth) |

Place downloaded files as follows:

| File type          | Directory             |
| ------------------ | --------------------- |
| Model weights      | `separator/models/`  |
| YAML model configs | `separator/configs/` |

The Bandit v2 YAML configuration `bandit_v2_multi_config.yaml` is already included. You only need to download `bandit_v2_multi.ckpt` from the unified mirror and place it in `separator/models/`. The compact weight MD5 is `295052a5d8743b1a48c1bbd1b211fa5e`. The loader automatically strips the Lightning `model.` key prefix and filters extra training-system state.

> **Channel note**: the underlying official multilingual DnR checkpoint accepts mono input. This adapter does not downmix stereo first; it processes the left and right channels independently and then rebuilds stereo stems, preserving the original spatial differences in cinematic audio.

> **Inference note**: Bandit v2 uses the upstream-recommended 8-second windows, 1-second hops, and Hann-windowed overlap-add to reduce seams at long-audio chunk boundaries. The implementation skips frames that cannot affect the final crop, avoiding the unused edge frames of the reference implementation. The default `batch_size=1` prioritizes compatibility with 3-4 GB VRAM GPUs; measured peak usage on an RTX 4060 Laptop GPU was about 1.2 GB. High-end GPUs may cautiously increase it to 2-4 in `bandit_v2_multi_config.yaml`.

> **License note**: DnR/Bandit model weights are subject to the original publisher's **CC BY-SA 4.0** terms. Before redistributing weights or publishing processed output publicly, confirm the attribution and share-alike requirements.

**DBS-TIGER** (Tsinghua University, 2026) is a dynamic band-splitting cinematic separation model with only about 1M parameters. Download `dbs_tiger_dnr.safetensors` from the unified mirror and place it in `separator/models/` without renaming it (the YAML config `dbs_tiger_dnr_config.yaml` is already included). The model is mono 44.1 kHz with a fixed output order of `music/sfx/speech`; inference uses 6-second windows, 1.5-second hops, and Hann-windowed overlap-add, with a measured stereo peak of about 2.3 GB on an RTX 4060 Laptop GPU. Both code and weights are **Apache-2.0**, the most permissive license among the cinematic models.

**SFC-LoCoformer** (AIST/MERL, IEEE TASLP 2026) is a spectral-feature-compression cinematic separation model whose medium variant has about 16M parameters and is among the strongest cinematic models in published benchmarks. Download `sfc_locoformer_medium_dnr.pth` from the unified mirror and place it in `separator/models/` without renaming it (the YAML config `sfc_locoformer_dnr_config.yaml` is already included). The model is mono 44.1 kHz with a fixed output order of `speech/music/sfx`; the checkpoint contains both raw and EMA weights, and EMA weights are used by default (switchable in the config). Inference uses 8-second windows, 2-second hops, and Hann-windowed overlap-add, with a measured stereo peak of about 3.8 GB on an RTX 4060 Laptop GPU (GPUs with ample VRAM may restore the upstream 12-second window in the config).

> ⚠️ **License warning**: the SFC-LoCoformer code is MIT-licensed, but **its weights are CC BY-NC-SA 4.0 (non-commercial)** — commercial use is prohibited, and published outputs require attribution and share-alike. Setup-page model cards mark non-commercial licenses with a red badge.

> **Choosing a cinematic model**: Bandit v2 is the only open model trained on DnR v3 (multilingual), so prefer it for non-English content; DBS-TIGER has the cleanest license and the lowest VRAM footprint (about 2.2 GB), suitable for commercial use and low-memory GPUs, but its LSTM routing architecture makes it the slowest of the three (about 1.4x realtime measured on an RTX 4060); SFC-LoCoformer offers the strongest benchmark quality and the fastest inference (about 3x realtime), but is restricted to non-commercial use. All three were trained on predominantly English DnR v2/v3 corpora — audition them on your own content.

The default model registry is `models.yaml`, grouped by stem mode with structured fields for each model:

```yaml
music:        # mode group: music (six stems) or cinematic (dialogue/music/effects)
  - name: BS-RoFormer SW Fixed          # display name
    separator: bs_roformer              # inference backend type
    model_files: [BS-Rofo-SW-Fixed.ckpt]  # weight candidates; first downloaded wins
    config_file: BS-Rofo-SW-Fixed.yaml  # YAML config in separator/configs/
    description: model introduction     # shown on the setup-page card
    recommended: true                   # recommended model of the group (should be unique)
    feature_tag: strongest quality      # feature tag
```

`model_files` may declare multiple equivalent candidates; the program uses the first downloaded file in order. License badges are attached automatically by `separator` type and need no YAML declaration. The list order within a group is the setup-page display order.

Common layouts:

| Stem layout | Suitable model | Stems |
| ----------- | -------------- | ----- |
| `music` | BS-RoFormer | `vocals / bass / drums / guitar / piano / other` |
| `cinematic` | Bandit v2 DnR, DBS-TIGER, SFC-LoCoformer | `speech / music / sfx` |

The model list is scanned only when the Web GUI starts. Restart the application after downloading new weights.

## 🚀 Quick Start

### Option 1: double-click startup

```text
Double-click start.bat
```

### Option 2: command-line startup

```powershell
conda activate "$PWD\.conda"
python -X utf8 main.py
```

`start.bat` prefers `.conda-xpu`, then the project-local `.conda` environment, and adds the selected environment's FFmpeg directory to `PATH`, and runs `pnpm build` when the frontend bundle is missing. It also remains compatible with the legacy bundled `Python/` directory used by portable packages.

### Workflow

1. **Start the application** → the Web GUI opens in your browser;
2. **Select processing mode** → GPU (recommended) or CPU;
3. **Select a separation model** → use a downloaded model;
4. **Select channel mode** → 5.1 or 7.1;
5. **Choose input/output directories** → start processing;
6. **Adjust the mix** → preview in real time and save configurations (to change the model or directories, click "Back to setup" in the status bar — the separation cache is kept and reused);
7. **Export files** → obtain multichannel FLAC audio.
8. **Exit the application** → it no longer closes automatically after all exports finish; click the "exit" button in the top-right corner of the page to shut it down manually, optionally cleaning up temporary files.

## 🧪 Syntax Checks and Validation

CI currently **runs syntax checks only, not functional tests**. It covers Python, YAML, PowerShell, TypeScript, and Vue templates. See `.github/workflows/ci.yml` for the workflow definition.

```bat
REM Python and YAML syntax checks
python -X utf8 scripts/check_syntax.py

REM Validate the environment
python -X utf8 scripts/check_env.py

REM Require NVIDIA CUDA to be available
python -X utf8 scripts/check_env.py --strict-cuda

REM Require the Intel XPU wheel build
python -X utf8 scripts/check_env.py --require-xpu-build

REM Require and test an Intel XPU device on Intel GPU hardware
python -X utf8 scripts/check_env.py --require-xpu-device
```

Frontend type checking and production build:

```powershell
cd frontend
pnpm typecheck
pnpm build
```

Temporary validation scripts may be placed in the root-level `test/` directory when needed; that directory is not a CI-executed test suite.

### Release Packaging (maintainers)

The Intel XPU portable package is built by `.github/workflows/release-windows.yml` on `windows-2022`. It creates the `.conda-xpu` environment from `environment-xpu.yml` and `requirements-xpu.txt`, then requires the packaged PyTorch build to be exactly `2.8.0+xpu`. To build v4.1.0, manually run the workflow on branch `feature/intel-xpu`, enter the `v4.1.0` tag, and leave `release_sha` blank to use the selected branch commit. The workflow creates or updates the Release and uploads all 7z volumes plus the SHA256 checksum file. GitHub-hosted runners do not have the Intel Arc hardware from the target PC, so the real XPU tensor test must be completed on the target computer.

Debug the packaging flow locally without installing the environment, downloading models, or compressing:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build_release_package.ps1 `
  -SkipEnvironment -SkipModels -SkipCompression `
  -WorkRoot test/release-work -OutputRoot test/release-artifacts
```

A complete local build requires Conda, 7-Zip, Node.js/pnpm, a stable network, and at least 25GB of free disk space. Prefer GitHub Actions for normal use.

## 📁 Directory Structure

```text
2TO5.1-OR-2TO7.1/
├── main.py                    # Main application entry point
├── web_mixer.py               # Web GUI server
├── models.yaml                # Model registry (YAML)
├── environment.yml            # CUDA development environment definition
├── requirements.txt           # CUDA development dependencies
├── environment-xpu.yml        # Intel XPU environment definition
├── requirements-xpu.txt      # Intel XPU runtime dependencies
├── requirements-dev.txt       # Development, test, and lint dependencies
├── pyproject.toml             # Black/isort/pytest configuration
├── envInstall.bat             # One-click Conda environment setup entry
├── start.bat                  # Startup script
├── scripts/                   # Environment, validation, packaging, and command-line utility scripts
│   ├── setup_env.ps1          # Conda environment setup script
│   ├── check_env.py           # Environment validation script
│   ├── check_syntax.py        # Python/YAML syntax validation script
│   ├── build_release_package.ps1 # Windows Release portable package orchestration script
│   ├── release/               # Modular Release packaging functions
│   └── separate_cli.bat       # Command-line separation implementation
├── .github/workflows/         # GitHub Actions workflows
│   ├── ci.yml                 # Syntax-only CI
│   └── release-windows.yml    # Windows portable Release packaging and upload
├── web_core/                  # Web GUI core logic
│   ├── model_registry.py      # Model type/stem-layout registry
│   ├── channel_layouts.py     # Music and cinematic default layouts
│   ├── config_store.py        # Local config-slot file storage
│   └── audio_mixing.py        # Stem loading, LFE low-pass, and mixing
├── frontend/                  # Vue 3 + shadcn-vue frontend
│   ├── index.html             # Vite entry page
│   ├── package.json           # pnpm scripts and frontend dependencies
│   ├── pnpm-lock.yaml         # pnpm lockfile
│   ├── vite.config.ts         # Build and API proxy configuration
│   ├── components.json        # shadcn-vue component configuration
│   └── src/                   # API, state, layout, pages, and components
├── separator/                # Audio separation module
│   ├── inference.py           # Inference script
│   ├── configs/               # Model configurations
│   └── models/                # Model implementation and weight directory
│       ├── bs_roformer/       # BS-RoFormer model implementation
│       ├── bandit_v2/         # Bandit v2 implementation and license notes
│       ├── dbs_tiger/         # Vendored DBS-TIGER code, adapter, and Apache-2.0 license
│       └── sfc_locoformer/    # Vendored SFC-LoCoformer code, adapter, and MIT/non-commercial license notes
├── config/                    # User mixer config slots (generated, ignored)
├── temp/                      # Temporary runtime files (generated, ignored)
├── .conda/                    # Project-local Conda environment (generated, ignored)
└── LICENSE                    # License
```

## 🎚️ Channel Configuration

The Web GUI automatically selects a default configuration based on the model stem layout; every volume can still be adjusted manually. Config slots saved by earlier versions still contain the old dry-copy routings; use "Reset to defaults" on the mixer page and save again to get the industry-standard anchoring and decorrelation processing.

7.1 output files follow the FLAC/WAV standard write order **L, R, C, LFE, LB, RB, LS, RS** (rear surrounds before side surrounds). The channel-card arrangement in the UI is only for editing and does not represent the file write order.

> **Industry-standard design**: both layouts follow reference upmix practice (Dolby Pro Logic II / DTS Neural:X / Penteo, etc.)—direct sound is only ever anchored, **never dry-copied into multiple channels** (dry copies cause comb filtering at the listening position, break localization, and double-count levels). Everything sent to the surround channels is **decorrelated by the mixing engine**: convolution with a flat-magnitude random-phase FIR plus channel-specific micro-delays (8–17 ms, exploiting the Haas precedence effect to keep localization frontal). The magnitude response stays flat and energy is conserved, yet the waveform no longer correlates with the fronts or the other surrounds (measured cross-correlation ≤ 0.2, below Dolby's ~0.3 reference threshold). The LFE receives only components derived through a **120 Hz low-pass filter**.

### Six-stem music layout `music`

#### 5.1 channel layout

Following immersive-music mixing practice and reference upmixers (the Center Width mechanism of Dolby Pro Logic II's Music mode): the frontal stereo pair preserves every accompaniment stem at full level (faithful to the original stereo mix); **lead vocals anchor to center**—the very reason the center channel exists, keeping stable central localization at every seat—while a low-level (-9 dB) **decorrelated width component** of the vocal enters the front left/right pair, restoring natural width to an otherwise pinpoint central vocal; the width components derive from flat-magnitude random-phase FIRs with different seeds per side, staying incoherent with the center anchor and with each other — never dry copies; bass stays **full-range** in the fronts (a bass instrument's harmonics extend far beyond the 120 Hz ceiling) while the LFE receives only the low-passed derivation, consistent with theatrical bass management; surrounds carry accompaniment ambience only (no vocals, no bass).

| Channel           | Default sources and relative volume                                  |
| ----------------- | -------------------------------------------------------------------- |
| Left Front (L)    | bass.L/drums.L/guitar.L/piano.L/other.L 100% + vocals mono 35% (decorrelated) |
| Right Front (R)   | bass.R/drums.R/guitar.R/piano.R/other.R 100% + vocals mono 35% (decorrelated) |
| Center (C)        | vocals mono 100%                                                      |
| LFE               | bass mono 32%, low-pass filtered at 120 Hz                            |
| Left Surround (LS) | drums.L 25% + guitar.L/piano.L/other.L 35% (engine-decorrelated)     |
| Right Surround (RS) | drums.R 25% + guitar.R/piano.R/other.R 35% (engine-decorrelated)    |

#### 7.1 channel layout

Front L/R/C/LFE and side surrounds match the 5.1 layout; rear surrounds run lower and use independent decorrelation seeds with longer micro-delays:

| Channel              | Default sources and relative volume                            |
| -------------------- | -------------------------------------------------------------- |
| Left Surround (LS)   | drums.L 25% + guitar.L/piano.L/other.L 35% (decorrelated)      |
| Right Surround (RS)  | drums.R 25% + guitar.R/piano.R/other.R 35% (decorrelated)      |
| Left Back (LB)       | drums.L 18% + guitar.L/piano.L/other.L 25% (decorrelated)      |
| Right Back (RB)      | drums.R 18% + guitar.R/piano.R/other.R 25% (decorrelated)      |

### Three-stem cinematic layout `cinematic`

The cinematic layout follows SMPTE/Dolby film-mixing standards: **dialogue goes 100% to center only**—theatrical practice never copies dialogue into the left/right fronts, keeping dialogue anchored to the screen center at every seat with no comb-filter damage to intelligibility; score and effects keep stereo screen positioning in the fronts; surround score/effects are decorrelated derivations rendered by the engine (never dry copies), matching how theatrical mixes achieve envelopment; the LFE receives only effects audio derived through a **120 Hz low-pass filter**.

#### 5.1 channel layout

| Channel           | Default sources and relative volume       |
| ----------------- | ----------------------------------------- |
| Left Front (L)    | music.L 100% + sfx.L 100%                 |
| Right Front (R)   | music.R 100% + sfx.R 100%                 |
| Center (C)        | speech mono 100%                          |
| LFE               | sfx mono 32%, low-pass filtered at 120 Hz |
| Left Surround (LS) | music.L 35% + sfx.L 25% (decorrelated)   |
| Right Surround (RS) | music.R 35% + sfx.R 25% (decorrelated)  |

#### 7.1 channel layout

The front L/R/C/LFE channels match the 5.1 layout. Side surrounds carry the main sense of envelopment, while rear surrounds are about 3 dB lower:

| Channel              | Default sources and relative volume |
| -------------------- | ----------------------------------- |
| Left Surround (LS)   | music.L 35% + sfx.L 25%             |
| Right Surround (RS)  | music.R 35% + sfx.R 25%             |
| Left Back (LB)       | music.L 25% + sfx.L 18%             |
| Right Back (RB)      | music.R 25% + sfx.R 18%             |

> **Note**: the Bandit v2 `sfx` stem contains both hard effects and ambience, and the application cannot distinguish them automatically. The default configuration is therefore a conservative compromise. If explosions, impacts, or other transient effects are too prominent in the surrounds, lower the `sfx` surround volumes in the Web GUI. Leaving the LFE empty is also a common and reasonable choice.

## 🔧 Technical Architecture

```text
┌─────────────────────────────────────────────────────────┐
│             Vue 3 + shadcn-vue (Vite Build)              │
├─────────────────────────────────────────────────────────┤
│  SetupView             │           MixerView             │
│  - mode/model choice   │           - channel mixing      │
│  - channels/paths      │           - real-time preview   │
│  - progress display    │           - config slots        │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼ REST API
┌─────────────────────────────────────────────────────────┐
│                  Flask API + Static Host                 │
├─────────────────────────────────────────────────────────┤
│  /setup and /mixer serve the Vue SPA; /api/* is unchanged│
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                 Audio Processing Engine                  │
├─────────────────────────────────────────────────────────┤
│  Multi-arch separation │    PyDub + NumPy + SciPy         │
│  - music/cinema stems  │    + SoundFile                  │
│  - multi-model/layout  │    - channel mixing/LFE low-pass│
│  - GPU/CPU acceleration│    - FLAC encoding              │
└─────────────────────────────────────────────────────────┘
```

## ❓ FAQ

<details>
<summary><strong>Q: Why is Python 3.12 required?</strong></summary>

The current Windows Triton wheel filename contains `cp312`, meaning it is compatible only with Python 3.12. Other Python versions will fail to install that dependency.

</details>

<details>
<summary><strong>Q: What should I do when GPU mode fails?</strong></summary>

Check the backend you are using:

1. NVIDIA CUDA: confirm the NVIDIA driver is working; Intel XPU: install a supported Intel Arc / Core Ultra graphics driver;
2. The Intel XPU portable build should report PyTorch `2.8.0+xpu`; verify it with `python -X utf8 scripts/check_env.py --require-xpu-build`;
3. For NVIDIA CUDA, use `--strict-cuda`; for Intel XPU, use `--require-xpu-device` to run an actual device tensor test;
4. Memory requirements depend on the selected model and configuration. If problems persist, compare against CPU mode.

</details>

<details>
<summary><strong>Q: What if FFmpeg cannot be found?</strong></summary>

Install the CUDA development environment through `envInstall.bat` or `environment.yml`; use `environment-xpu.yml` and `requirements-xpu.txt` for Intel XPU. `start.bat` adds the selected environment's `Library\bin` directory to `PATH`.

</details>

<details>
<summary><strong>Q: Why is the output format FLAC?</strong></summary>

FLAC is a lossless compression format. It preserves audio quality, supports multichannel audio, and keeps file sizes reasonable.

</details>

<details>
<summary><strong>Q: Why are model weights not included in the repository?</strong></summary>

Model weights are large and unsuitable for Git. Download them from HuggingFace and place them in `separator/models/`.

</details>

<details>
<summary><strong>Q: Why is the Bandit v2 model not visible?</strong></summary>

Bandit v2 is not a BS-RoFormer `.pth` weight. Confirm that the roughly 149 MB `bandit_v2_multi.ckpt` file has been downloaded into `separator/models/`, then restart the Web GUI. The official full Lightning checkpoint can also be used; the application automatically strips its `model.` key prefix.

</details>

<details>
<summary><strong>Q: Why don't vocals/dialogue enter the left/right fronts?</strong></summary>

This is standard multichannel practice, not a defect. Dry-copying the same mono signal into several frontal channels causes **comb filtering** at the listening position (comb-shaped dips in the frequency response, muddy vocals) and double-counts the level so the lead vocal sticks out unnaturally. The center channel exists precisely to anchor the central image: sending vocals (music) or dialogue (cinematic) to center only gives **every seat**—not just the sweet spot—stable central localization and the best intelligibility. This is the shared mechanism of reference upmixers such as Dolby Pro Logic II, DTS Neural:X, and Penteo; the ambience in the surround channels is likewise decorrelated by the engine rather than dry-copied.

</details>

## 📋 Main Dependencies

### Core dependencies

- **Flask** - Web server
- **PyDub** - Audio processing
- **NumPy** - Numerical computing
- **SciPy** - Butterworth low-pass filtering
- **SoundFile** - Audio file I/O
- **FFmpeg** - Audio decoding/transcoding (provided by Conda)

### Deep learning

- **PyTorch 2.8.0+cu129** - deep-learning framework for the CUDA development environment
- **PyTorch 2.8.0+xpu** - deep-learning framework for Intel XPU and the v4.1.0 XPU portable package
- **TorchAudio** - Audio processing
- **Einops** - Tensor dimension rearrangement
- **BS-RoFormer** - Music source separation model
- **Bandit v2** - Cinematic dialogue/music/effects separation model

See the complete dependency lists in:

- `requirements.txt`: runtime dependencies
- `requirements-dev.txt`: development dependencies
- `environment.yml` / `requirements.txt`: CUDA development environment
- `environment-xpu.yml` / `requirements-xpu.txt`: Intel XPU environment

## 📄 License

This project is licensed under GPL-3.0. See [LICENSE](LICENSE) for details.

Third-party components and model weights are distributed or used under their original licenses. The Bandit v2 adapter retains the upstream MIT and Apache-2.0 license texts (see `separator/models/bandit_v2/`), while the DnR/Bandit model weights are subject to the original publisher's CC BY-SA 4.0 terms. DBS-TIGER code and weights are both Apache-2.0 (see `separator/models/dbs_tiger/`). SFC-LoCoformer code is MIT-licensed (see `separator/models/sfc_locoformer/`), but its weights are **CC BY-NC-SA 4.0 (non-commercial)** — commercial use is prohibited.

## 🙏 Acknowledgements

- [BS-RoFormer](https://github.com/lucidrains/BS-RoFormer) - Music source separation model
- [Bandit v2](https://github.com/kwatcharasupat/bandit-v2) - Cinematic audio-separation model implementation
- [Dynamic-Band-Splitting (DBS-TIGER)](https://github.com/JusperLee/Dynamic-Band-Splitting) - Dynamic band-splitting cinematic separation model (Apache-2.0)
- [spectral-feature-compression (SFC-LoCoformer)](https://github.com/kwatcharasupat/spectral-feature-compression) - Spectral-feature-compression cinematic separation model implementation (MIT code)
- Zenodo record 12701995 - Official release page for the multilingual DnR weights (upstream source, not the unified mirror)
- noblebarkrr/mvsepless_resources - Upstream mirror of the compact Bandit v2 weight (upstream source, not the unified mirror)
- [PyDub](https://github.com/jiaaro/pydub) - Audio processing library
- [Flask](https://flask.palletsprojects.com/) - Web framework

---

<p align="center">
  <strong>Stereo to 5.1 & 7.1 Surround Mixing Tool v4.1.0</strong><br>
  <em>by ChanTrail</em>
</p>
