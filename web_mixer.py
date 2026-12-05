"""
Web GUI 混音器外层组装模块。
Web GUI mixer outer assembly module.

该文件负责 Flask 路由、批处理会话和浏览器交互；模型注册、声道布局与音频混合的
内部逻辑已拆分到 ``web_core`` 包中，便于测试和后续扩展。
This file owns Flask routes, batch-processing sessions, and browser interaction.
Model registration, channel layouts, and audio-mixing internals are split into
the ``web_core`` package for testability and future extension.
"""

import copy
import gc
import json
import hashlib
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from tkinter import Tk, filedialog

import soundfile as sf
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    request,
    send_file,
    send_from_directory,
    url_for,
)

# 核心音频与模型逻辑放在 web_core 中，当前文件只负责 Web 层组装。
# Core audio and model logic lives in web_core; this file is the Web assembly layer.
from web_core.audio_mixing import compute_level_envelope, generate_preview_audio, load_source_audio
from web_core.channel_layouts import get_channel_order, get_default_channel_config
from web_core.config_store import load_slots, save_slots
from web_core.model_registry import (
    SOURCE_LAYOUTS,
    get_source_layout_profile,
    load_model_configs,
)

# Vue/Vite 构建产物目录；开发时可使用 pnpm --dir frontend dev 并通过 Vite 代理访问 API。
# Vue/Vite build output directory; during development use pnpm --dir frontend dev and let Vite proxy API requests.
FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend", "dist"))
# Vite 使用 ``/app/`` base；Flask 的 ``/app/*`` 静态路由负责 hashed assets。
# Vite uses the ``/app/`` base; Flask's ``/app/*`` static route serves hashed assets.
app = Flask(__name__, static_folder=FRONTEND_DIST, static_url_path="/app")

AUDIO_EXTENSIONS = {
    ".wav", ".mp3", ".flac", ".ogg", ".aiff", ".aif", ".m4a",
    ".wma", ".aac", ".opus", ".alac", ".ape",
}


def inspect_audio_metadata(file_path):
    """Read audio metadata without decoding the full waveform."""
    try:
        info = sf.info(file_path)
        channels = int(info.channels) if info.channels else None
        return {
            "name": os.path.basename(file_path),
            "channels": channels,
            "sample_rate": int(info.samplerate) if info.samplerate else None,
            "duration_seconds": float(info.duration) if info.duration is not None else None,
            "channel_layout": "mono" if channels == 1 else "stereo" if channels == 2 else None,
            "error": None,
        }
    except Exception as soundfile_error:
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            try:
                result = subprocess.run(
                    [ffprobe, "-v", "error", "-select_streams", "a:0",
                     "-show_entries", "stream=channels,channel_layout,sample_rate,duration",
                     "-of", "json", file_path],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=20, check=False,
                )
                if result.returncode == 0:
                    streams = (json.loads(result.stdout or "{}").get("streams") or [])
                    if streams:
                        stream = streams[0]
                        channels = int(stream["channels"]) if stream.get("channels") else None
                        return {
                            "name": os.path.basename(file_path),
                            "channels": channels,
                            "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
                            "duration_seconds": float(stream["duration"]) if stream.get("duration") else None,
                            "channel_layout": stream.get("channel_layout"),
                            "error": None,
                        }
                error_text = f"FFprobe could not identify an audio stream (exit {result.returncode})"
            except Exception as ffprobe_error:  # noqa: BLE001
                error_text = f"{type(ffprobe_error).__name__}: {ffprobe_error}"
        else:
            error_text = f"{type(soundfile_error).__name__}: {soundfile_error}"
        return {
            "name": os.path.basename(file_path), "channels": None, "sample_rate": None,
            "duration_seconds": None, "channel_layout": None, "error": error_text,
        }


def scan_audio_directory(input_directory):
    """Return a lightweight channel-count inventory for supported audio files."""
    if not input_directory or not os.path.isdir(input_directory):
        raise ValueError(f"输入目录不存在或不可访问：{input_directory}")
    names = sorted(
        name for name in os.listdir(input_directory)
        if os.path.isfile(os.path.join(input_directory, name))
        and os.path.splitext(name)[1].lower() in AUDIO_EXTENSIONS
    )
    tracks = [inspect_audio_metadata(os.path.join(input_directory, name)) for name in names]
    multichannel = [t for t in tracks if t["channels"] is not None and t["channels"] > 2]
    unknown = [t for t in tracks if t["channels"] is None]
    return {
        "status": "ok", "directory": os.path.abspath(input_directory),
        "total_files": len(tracks),
        "mono_or_stereo_files": sum(1 for t in tracks if t["channels"] is not None and t["channels"] <= 2),
        "multichannel_files": multichannel, "unknown_files": unknown, "tracks": tracks,
    }



def _serve_vue_app():
    """
    返回 Vue SPA 的 index.html；未构建时给出明确构建说明。
    Serve the Vue SPA index.html, or show clear build instructions when it is missing.

    Params：
        无 / None

    Returns:
        Response：SPA HTML 或构建提示 / SPA HTML or a build instruction response.
    """
    index_path = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(index_path):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return (
        (
            """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>前端未构建</title></head>"""
            """<body style="font-family:sans-serif;padding:2rem"><h1>Vue 前端尚未构建</h1>"""
            """<p>请运行 <code>pnpm --dir frontend install</code>，然后运行 """
            """<code>pnpm --dir frontend build</code> 后重新启动。</p></body></html>"""
        ),
        503,
        {"Content-Type": "text/html; charset=utf-8"},
    )


def sanitize_filename(filename):
    """
    将文件名转换为安全的形式，避免特殊字符导致的问题。
    Convert a file name into a safe form that avoids special-character issues.

    保留基本可读性，同时添加短哈希确保唯一性。
    Preserve basic readability while appending a short hash for uniqueness.

    Params：
    - filename: str，原始文件名。
      str, original file name.

    Returns:
    - tuple[str, str]：安全文件名与不含扩展名的安全基名。
      tuple[str, str], safe file name and its safe base name without extension.
    """
    base_name = os.path.splitext(filename)[0]
    ext = os.path.splitext(filename)[1]

    hash_suffix = hashlib.md5(filename.encode("utf-8")).hexdigest()[:8]

    safe_base = re.sub(r"[^\w\u4e00-\u9fff\-]", "_", base_name)
    safe_base = re.sub(r"_+", "_", safe_base)
    safe_base = safe_base.strip("_")

    if not safe_base:
        safe_base = "audio"

    if len(safe_base) > 50:
        safe_base = safe_base[:50]

    return f"{safe_base}_{hash_suffix}{ext}", f"{safe_base}_{hash_suffix}"


def build_model_scoped_temp_names(filename, model_config):
    """
    构造带模型作用域的临时输入文件名。
    Build temporary input file names scoped by model identity.

    推理输出目录继承输入文件基名；加入模型作用域可防止同一音频在音乐模型和
    影视剧模型之间切换时误用旧 stem 缓存。
    The inference output directory inherits the input file base name. Adding a
    model scope prevents stale stem-cache reuse when the same audio switches
    between music and cinematic models.

    Params：
    - filename: str，原始文件名。
      str, original file name.
    - model_config: dict，当前模型注册信息。
      dict, current model-registry information.

    Returns:
    - tuple[str, str]：带作用域的临时文件名与不含扩展名的基名。
      tuple[str, str], scoped temporary file name and its base name without extension.
    """
    safe_temp_name, safe_base_name = sanitize_filename(filename)
    extension = os.path.splitext(safe_temp_name)[1]
    model_token = "{type}_{layout}_{file}".format(
        type=model_config.get("model_type", "bs_roformer"),
        layout=model_config.get("source_layout", "music"),
        file=model_config.get("model_file", "model"),
    )
    model_token = re.sub(r"[^\w\-]", "_", model_token)
    scoped_base_name = f"{safe_base_name}__{model_token}"
    return f"{scoped_base_name}{extension}", scoped_base_name


class AudioFile:
    """
    单个音频文件的信息。
    Information for one audio file.

    Params：
    - name: str，展示用文件名。
      str, display file name.
    - input_dir: str，分离 stem 所在目录。
      str, directory containing separated stems.
    - output_file: str，最终多声道输出路径。
      str, final multichannel output path.
    - source_layout: str，该文件所属模型的音源布局。
      str, source layout of the model that produced this file.
    - source_names: list[str] | None，该文件可加载的 stem 名称。
      list[str] | None, stem names that can be loaded for this file.
    """

    def __init__(
        self,
        name,
        input_dir,
        output_file,
        source_layout="music",
        source_names=None,
    ):
        self.name = name
        self.input_dir = input_dir
        self.output_file = output_file
        self.source_layout = source_layout
        self.source_names = list(source_names) if source_names is not None else list(SOURCE_LAYOUTS[source_layout]["stems"])
        self.source_segments = {}
        self.channel_config = {}
        self.is_loaded = False
        self.export_completed = False


MODEL_CONFIGS = load_model_configs()


class MixerSession:
    def __init__(self):
        self.audio_files = []
        self.current_audio_index = 0
        self.channel_count = 5
        self.sample_rate = 48000
        self.is_ready = False
        self.temp_dir = tempfile.mkdtemp()
        self.should_exit = False
        self.default_config = {}

        self.setup_mode = False
        self.hardware_choice = "1"
        self.runtime_device = "尚未开始推理"
        self.runtime_device_type = "unknown"
        self.performance_summary = ""
        self.audio_input_scan = None
        self.model_choice = "0"
        self.model_type = "bs_roformer"
        self.source_layout = "music"
        self.source_names = list(SOURCE_LAYOUTS["music"]["stems"])
        self.input_directory = ""
        self.output_directory = ""
        self.processing_status = "idle"
        self.processing_message = ""
        self.processing_progress = ""
        self.processing_error = ""
        self.failed_files = []

        self.is_exporting = False
        self.export_progress = 0
        self.export_total = 0
        self.export_results = []

    def get_current_model(self):
        """获取当前选择的模型配置"""
        for model in MODEL_CONFIGS:
            if model["id"] == self.model_choice:
                return model
        return MODEL_CONFIGS[0] if MODEL_CONFIGS else None

    def clear(self):
        self.audio_files = []
        self.is_ready = False
        self.processing_status = "idle"
        gc.collect()

    @property
    def current_audio(self):
        if 0 <= self.current_audio_index < len(self.audio_files):
            return self.audio_files[self.current_audio_index]
        return None

    def get_all_export_completed(self):
        """检查所有音频是否都已导出"""
        return all(af.export_completed for af in self.audio_files)


mixer_session = MixerSession()


def get_default_channel_config_51(source_layout="music"):
    """
    获取 5.1 声道默认配置的兼容包装器。
    Compatibility wrapper for the default 5.1 channel configuration.

    Params：
    - source_layout: str，音源布局标识。
      str, source-layout identifier.

    Returns:
    - dict：5.1 默认配置。
      dict, default 5.1 configuration.
    """
    return get_default_channel_config(5, source_layout)


def get_default_channel_config_71(source_layout="music"):
    """
    获取 7.1 声道默认配置的兼容包装器。
    Compatibility wrapper for the default 7.1 channel configuration.

    Params：
    - source_layout: str，音源布局标识。
      str, source-layout identifier.

    Returns:
    - dict：7.1 默认配置。
      dict, default 7.1 configuration.
    """
    return get_default_channel_config(7, source_layout)


@app.route("/")
def index():
    """
    根据当前处理状态跳转到设置页或混音页。
    Redirect to the setup page or mixer page according to the current processing state.

    Params：
        无 / None

    Returns：
        Response：页面重定向响应 / page redirect response.
    """
    if mixer_session.setup_mode and not mixer_session.is_ready:
        return redirect(url_for("setup_page"))
    return redirect(url_for("mixer_page"))


@app.route("/setup")
def setup_page():
    """
    返回 Vue 设置页入口。
    Return the Vue setup-page entry.

    Params：
        无 / None

    Returns：
        Response：SPA 页面响应 / SPA page response.
    """
    return _serve_vue_app()


@app.route("/mixer")
def mixer_page():
    """
    返回 Vue 混音页入口。
    Return the Vue mixer-page entry.

    Params：
        无 / None

    Returns：
        Response：SPA 页面响应 / SPA page response.
    """
    return _serve_vue_app()


@app.route("/<path:asset_path>")
def frontend_asset(asset_path):
    """
    托管 Vite 静态资源，并为浏览器直达的 SPA 路径提供入口回退。
    Serve Vite static assets and provide an entry fallback for direct SPA navigation.

    Params：
        asset_path (str): 请求的资源相对路径 / requested relative asset path.

    Returns：
        Response：静态资源或 SPA 页面响应 / static asset or SPA page response.
    """
    if asset_path.startswith("api/"):
        abort(404)

    candidate_path = os.path.abspath(os.path.join(FRONTEND_DIST, asset_path))
    if not candidate_path.startswith(FRONTEND_DIST + os.sep):
        abort(404)
    if os.path.isfile(candidate_path):
        return send_from_directory(FRONTEND_DIST, asset_path)
    return _serve_vue_app()


@app.route("/api/models", methods=["GET"])
def get_models():
    """获取可用的模型列表"""
    return jsonify({"models": MODEL_CONFIGS, "current": mixer_session.model_choice})


@app.route("/api/compute_devices", methods=["GET"])
def get_compute_devices():
    """
    检测当前 Python/PyTorch 环境可用的计算设备。
    Inspect compute backends available to the Python/PyTorch runtime serving this Web UI.

    The selection order mirrors separator.utils.device.resolve_device:
    CUDA -> Intel XPU -> Apple MPS -> CPU.
    """
    try:
        import torch
    except Exception as exc:  # noqa: BLE001 - expose runtime import failures to the Web UI
        return jsonify({"error": f"无法导入 PyTorch：{type(exc).__name__}: {exc}"}), 503

    def inspect_backend(backend, backend_label):
        info = {
            "available": False,
            "device_count": 0,
            "device_name": None,
            "error": None,
        }
        if backend is None:
            info["error"] = "当前 PyTorch 构建未提供此后端接口"
            return info

        try:
            if not bool(backend.is_available()):
                return info

            count_getter = getattr(backend, "device_count", None)
            device_count = int(count_getter()) if callable(count_getter) else 1
            if device_count <= 0:
                info["error"] = "后端报告可用，但没有检测到设备"
                return info

            name_getter = getattr(backend, "get_device_name", None)
            device_name = str(name_getter(0)) if callable(name_getter) else backend_label
            info.update(
                {
                    "available": True,
                    "device_count": device_count,
                    "device_name": device_name,
                }
            )
        except Exception as exc:  # noqa: BLE001 - driver/runtime errors should be visible
            info["error"] = f"{type(exc).__name__}: {exc}"

        return info

    cuda_info = inspect_backend(getattr(torch, "cuda", None), "CUDA")
    xpu_info = inspect_backend(getattr(torch, "xpu", None), "Intel XPU")
    mps_backend = getattr(getattr(torch, "backends", None), "mps", None)
    mps_info = inspect_backend(mps_backend, "Apple Metal Performance Shaders")

    selected_type = "cpu"
    selected_name = "CPU"
    for backend_type, backend_info, backend_label in (
        ("cuda", cuda_info, "NVIDIA CUDA"),
        ("xpu", xpu_info, "Intel XPU"),
        ("mps", mps_info, "Apple MPS"),
    ):
        if backend_info["available"]:
            selected_type = backend_type
            selected_name = backend_info["device_name"] or backend_label
            break

    device_test = {"passed": None, "error": None}
    if selected_type != "cpu":
        try:
            probe_tensor = torch.ones((1,), device=selected_type)
            if selected_type == "cuda":
                torch.cuda.synchronize()
            elif selected_type == "xpu":
                torch.xpu.synchronize()
            elif selected_type == "mps":
                torch.mps.synchronize()
            if int(probe_tensor.item()) != 1:
                raise RuntimeError("计算设备返回了意外的张量结果")
            device_test["passed"] = True
        except Exception as exc:  # noqa: BLE001 - surface real device execution failures
            device_test = {
                "passed": False,
                "error": f"{type(exc).__name__}: {exc}",
            }

    return jsonify(
        {
            "pytorch_version": str(torch.__version__),
            "cuda_build_version": getattr(torch.version, "cuda", None),
            "has_xpu_api": getattr(torch, "xpu", None) is not None,
            "cuda": cuda_info,
            "xpu": xpu_info,
            "mps": mps_info,
            "selected_device": {
                "type": selected_type,
                "name": selected_name,
            },
            "device_test": device_test,
            "selection_order": ["CUDA", "Intel XPU", "Apple MPS", "CPU"],
        }
    )


@app.route("/api/models", methods=["POST"])
def set_model():
    """设置当前使用的模型"""
    data = request.json
    model_id = data.get("model_id", "0")

    valid_ids = [m["id"] for m in MODEL_CONFIGS]
    if model_id in valid_ids:
        mixer_session.model_choice = model_id
        return jsonify({"success": True, "model_id": model_id})
    else:
        return jsonify({"success": False, "error": "无效的模型ID"}), 400


_dir_request_queue = queue.Queue()
_dir_response_queue = queue.Queue()
_tk_initialized = False


@app.route("/api/browse_dir", methods=["POST"])
def browse_dir():
    """请求打开目录选择对话框"""
    data = request.json
    dir_type = data.get("type", "input")

    try:
        _dir_request_queue.put(dir_type)

        try:
            path = _dir_response_queue.get(timeout=60)
            if path:
                return jsonify({"path": path})
            return jsonify({"path": None})
        except queue.Empty:
            return jsonify({"error": "选择超时"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def process_dir_requests(root):
    """在主线程中处理目录选择请求"""
    try:
        while True:
            dir_type = _dir_request_queue.get_nowait()
            title = "选择音频文件所在目录" if dir_type == "input" else "选择输出目录"
            root.attributes("-topmost", True)
            root.update()
            path = filedialog.askdirectory(parent=root, title=title, initialdir=".")
            root.attributes("-topmost", False)
            _dir_response_queue.put(path if path else None)
    except queue.Empty:
        pass
    root.after(100, lambda: process_dir_requests(root))


def separate_audio_internal(input_file, hardware_choice, mixer_session=None):  # noqa: C901
    """
    调用 BS-RoFormer 推理脚本分离音频。
    Run the inference script to separate audio.

    Params：
    - input_file: str，待分离的临时输入文件。
      str, temporary input file to separate.
    - hardware_choice: str，硬件选择；``"1"`` 表示 GPU，其余值使用 CPU。
      str, hardware choice; ``"1"`` means GPU and other values use CPU.
    - mixer_session: MixerSession | None，用于读取当前模型并回写进度。
      MixerSession | None, session used to read the current model and write progress.

    Returns:
    - tuple[bool, str | None]：是否成功以及错误信息。
      tuple[bool, str | None], success flag and error message.
    """
    temp_path = os.path.join("temp", "separate")
    os.makedirs(temp_path, exist_ok=True)

    model_config = mixer_session.get_current_model() if mixer_session else MODEL_CONFIGS[0]
    config_path = os.path.join("separator", "configs", model_config["config_file"])
    model_path = os.path.join("separator", "models", model_config["model_file"])
    model_type = model_config.get("model_type", "bs_roformer")

    args = [
        # 使用启动 Web GUI 的同一个 Python 环境，避免依赖硬编码的内置 Python 目录。
        # Use the same Python environment that started the Web GUI instead of a hard-coded bundled Python directory.
        sys.executable,
        "-X",
        "utf8",
        os.path.join("separator", "inference.py"),
        "--model_type",
        model_type,
        "--config_path",
        config_path,
        "--start_check_point",
        model_path,
        "--input_folder",
        os.path.dirname(input_file),
        "--store_dir",
        temp_path,
    ]

    # 音乐模型需要额外生成 instrumental 残差轨；影视剧三轨模型本身已输出全部 stem。
    # Music models additionally generate an instrumental residual stem; cinematic three-stem models already emit all stems.
    if model_config.get("extract_instrumental", True):
        args.append("--extract_instrumental")

    if hardware_choice != "1":
        args.append("--force_cpu")

    import re

    error_lines = []
    child_env = os.environ.copy()
    if hardware_choice == "1":
        child_env["SURROUND_REQUIRE_ACCELERATOR"] = "1"
    else:
        child_env.pop("SURROUND_REQUIRE_ACCELERATOR", None)

    try:
        process = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding="utf-8",
            errors="replace",
            env=child_env,
        )

        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
            if line:
                line = line.strip()
                if "error" in line.lower() or "exception" in line.lower() or "traceback" in line.lower():
                    error_lines.append(line)
                elif line.startswith("Error") or line.startswith("Exception"):
                    error_lines.append(line)

                if mixer_session:
                    device_match = re.search(r"Using device:\s*([^\s]+)\s*\((.*?)\)", line)
                    if device_match:
                        mixer_session.runtime_device_type = device_match.group(1).split(":")[0].lower()
                        mixer_session.runtime_device = f"{device_match.group(1)}（{device_match.group(2)}）"
                    performance_match = re.search(r"\[PERF\]\s*(.+)", line)
                    if performance_match:
                        previous = mixer_session.performance_summary.splitlines() if mixer_session.performance_summary else []
                        mixer_session.performance_summary = "\n".join((previous + [performance_match.group(1)])[-8:])
                    progress_match = re.search(r"(\d+)%\|", line)
                    if progress_match:
                        progress = int(progress_match.group(1))
                        mixer_session.processing_progress = progress
                        mixer_session.processing_message = f"音频分离中: {progress}%"
                    elif "Processing" in line or "loading" in line.lower() or "Loading" in line:
                        mixer_session.processing_message = (
                            f"分离进行中: {line[:60]}..." if len(line) > 60 else f"分离进行中: {line}"
                        )

        process.wait()

        if process.returncode != 0:
            error_msg = "\\n".join(error_lines[-5:]) if error_lines else f"分离进程退出码: {process.returncode}"
            return False, error_msg

        return True, None

    except Exception as e:
        return False, f"分离进程启动失败: {str(e)}"


def delete_files_only(folder_path):
    """仅删除文件夹中的文件"""
    if not os.path.exists(folder_path):
        return
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
        except Exception as e:
            print(f"无法删除 {file_path}: {e}")


def process_audio_files_thread(config):  # noqa: C901
    """在后台线程中处理音频文件"""
    try:
        input_directory = config["inputDir"]
        output_directory = config["outputDir"]
        hardware_choice = config["hardware"]
        channel_choice = config["channel"]
        model_choice = config.get("model", "0")

        mixer_session.hardware_choice = hardware_choice
        mixer_session.runtime_device = "等待推理器启动…"
        mixer_session.runtime_device_type = "unknown"
        mixer_session.performance_summary = ""
        mixer_session.model_choice = model_choice
        mixer_session.input_directory = input_directory
        mixer_session.output_directory = output_directory
        mixer_session.channel_count = 5 if channel_choice == "1" else 7

        # 模型元数据决定分离 stem、推理参数和默认声道布局。
        # Model metadata determines separation stems, inference arguments, and the default channel layout.
        model_config = mixer_session.get_current_model() or MODEL_CONFIGS[0]
        mixer_session.model_type = model_config.get("model_type", "bs_roformer")
        mixer_session.source_layout = model_config.get("source_layout", "music")
        mixer_session.source_names = list(model_config.get("stems", SOURCE_LAYOUTS[mixer_session.source_layout]["stems"]))
        mixer_session.default_config = get_default_channel_config(
            mixer_session.channel_count,
            mixer_session.source_layout,
        )

        audio_files_to_process = []
        scan = config.get("_audio_scan") or scan_audio_directory(input_directory)
        mixer_session.audio_input_scan = scan
        files = [t["name"] for t in scan["tracks"] if os.path.isfile(os.path.join(input_directory, t["name"]))]
        total_files = len(files)
        scan_by_name = {t["name"]: t for t in scan["tracks"]}
        print(f"Input audio scan: {total_files} file(s), {len(scan['multichannel_files'])} multichannel, {len(scan['unknown_files'])} unknown-channel")

        for idx, filename in enumerate(files):
            file_path = os.path.join(input_directory, filename)

            track = scan_by_name.get(filename, {})
            channels = track.get("channels")
            channel_hint = f" · 输入 {channels} ch" if channels else " · 输入声道数未知"
            mixer_session.processing_message = f"正在处理: {filename}{channel_hint}"
            mixer_session.processing_progress = f"{idx + 1}/{total_files}"

            temp_dir = "temp"
            os.makedirs(temp_dir, exist_ok=True)

            delete_files_only(temp_dir)

            original_base_name = os.path.splitext(filename)[0]

            safe_temp_name, safe_base_name = build_model_scoped_temp_names(filename, model_config)

            temp_file_path = os.path.join(temp_dir, safe_temp_name)
            shutil.copy(file_path, temp_file_path)

            suffix = "_5.1.flac" if mixer_session.channel_count == 5 else "_7.1.flac"
            output_file = os.path.join(output_directory, original_base_name + suffix)

            if os.path.isfile(output_file):
                mixer_session.processing_message = f"跳过已存在: {filename}"
                delete_files_only(temp_dir)
                continue

            separate_dir = os.path.join(temp_dir, "separate", safe_base_name)

            # 只有当前模型声明的全部 stem 都存在时才能复用缓存；任一缺失都必须重新分离。
            # Reuse cached output only when every stem declared by the current model exists;
            # any missing stem requires a fresh separation pass.
            need_separate = not all(
                os.path.isfile(os.path.join(separate_dir, f"{source_name}.wav")) for source_name in mixer_session.source_names
            )

            if need_separate:
                mixer_session.processing_message = f"正在分离: {filename}"
                mixer_session.processing_progress = 0
                success, error_msg = separate_audio_internal(temp_file_path, hardware_choice, mixer_session)

                if not success:
                    error_detail = f"{filename}: {error_msg}" if error_msg else f"{filename}: 分离失败（未知错误）"
                    mixer_session.failed_files.append(error_detail)
                    mixer_session.processing_message = f"分离失败: {filename}"
                    delete_files_only(temp_dir)
                    gc.collect()
                    continue

            audio_files_to_process.append(
                {
                    "name": original_base_name,
                    "input_dir": separate_dir,
                    "output_file": output_file,
                }
            )

            delete_files_only(temp_dir)
            gc.collect()

        mixer_session.audio_files = []
        for info in audio_files_to_process:
            af = AudioFile(
                info["name"],
                info["input_dir"],
                info["output_file"],
                source_layout=mixer_session.source_layout,
                source_names=mixer_session.source_names,
            )
            af.channel_config = copy.deepcopy(mixer_session.default_config)
            mixer_session.audio_files.append(af)

        if mixer_session.audio_files:
            mixer_session.processing_message = "正在加载音频预览..."
            first_audio = mixer_session.audio_files[0]
            first_audio.source_segments = load_source_audio(
                first_audio.input_dir,
                first_audio.source_names,
            )
            first_audio.is_loaded = True

        mixer_session.is_ready = True
        if mixer_session.runtime_device == "等待推理器启动…":
            mixer_session.runtime_device = "本次未启动推理进程（复用了已有分离缓存或没有待处理文件）"
            mixer_session.runtime_device_type = "cached"
            mixer_session.performance_summary = "缓存复用或没有待处理文件；本次没有运行模型推理。"
        mixer_session.processing_status = "ready"

        success_count = len(mixer_session.audio_files)
        fail_count = len(mixer_session.failed_files)
        if fail_count > 0:
            mixer_session.processing_message = f"处理完成，成功 {success_count} 个，失败 {fail_count} 个"
            mixer_session.processing_error = "\n".join(mixer_session.failed_files)
        else:
            mixer_session.processing_message = "处理完成"
            mixer_session.processing_error = ""

    except Exception as e:
        mixer_session.processing_status = "error"
        mixer_session.processing_message = str(e)
        mixer_session.processing_error = str(e)
        print(f"处理错误: {e}")


@app.route("/api/scan_input_audio", methods=["POST"])
def scan_input_audio():
    """Scan source channels, sample rates and durations before inference."""
    data = request.get_json(silent=True) or {}
    try:
        scan = scan_audio_directory(data.get("inputDir", ""))
    except Exception as exc:  # noqa: BLE001
        return jsonify({"status": "error", "error": str(exc)}), 400
    if scan["total_files"] == 0:
        return jsonify({"status": "error", "error": "输入目录中没有找到支持的音频文件", "scan": scan}), 400
    return jsonify(scan)


@app.route("/api/start_processing", methods=["POST"])
def start_processing():
    """Start only after explicit consent for multichannel or unknown-channel files."""
    data = request.get_json(silent=True) or {}
    if not data.get("inputDir") or not data.get("outputDir"):
        return jsonify({"status": "error", "error": "请选择输入和输出目录"})
    try:
        scan = scan_audio_directory(data["inputDir"])
    except Exception as exc:  # noqa: BLE001
        return jsonify({"status": "error", "error": str(exc)}), 400
    if scan["total_files"] == 0:
        return jsonify({"status": "error", "error": "输入目录中没有找到支持的音频文件", "scan": scan}), 400
    if (scan["multichannel_files"] or scan["unknown_files"]) and not data.get("confirm_multichannel", False):
        return jsonify({
            "status": "confirmation_required",
            "scan": scan,
            "message": "检测到多声道或未知声道数文件；继续后会按原始声道数逐声道分离。",
        })
    data["_audio_scan"] = scan
    mixer_session.audio_input_scan = scan
    mixer_session.processing_status = "processing"
    mixer_session.processing_message = "正在扫描音频文件..."
    mixer_session.processing_progress = ""
    mixer_session.processing_error = ""
    mixer_session.failed_files = []

    thread = threading.Thread(target=process_audio_files_thread, args=(data,))
    thread.daemon = True
    thread.start()

    return jsonify({"status": "ok"})


@app.route("/api/processing_status")
def processing_status():
    """获取处理状态"""
    return jsonify(
        {
            "status": mixer_session.processing_status,
            "message": mixer_session.processing_message,
            "progress": mixer_session.processing_progress,
            "error": mixer_session.processing_error,
            "failed_files": mixer_session.failed_files,
            "runtime_device": mixer_session.runtime_device,
            "runtime_device_type": mixer_session.runtime_device_type,
            "performance_summary": mixer_session.performance_summary,
            "audio_input_scan": mixer_session.audio_input_scan,
        }
    )


@app.route("/api/status")
def get_status():
    """获取当前状态"""
    current = mixer_session.current_audio
    audio_list = [
        {
            "index": i,
            "name": af.name,
            "is_loaded": af.is_loaded,
            "export_completed": af.export_completed,
        }
        for i, af in enumerate(mixer_session.audio_files)
    ]

    active_layout = current.source_layout if current else mixer_session.source_layout
    layout_profile = get_source_layout_profile(active_layout)

    return jsonify(
        {
            "is_ready": mixer_session.is_ready,
            "channel_count": mixer_session.channel_count,
            "audio_files": audio_list,
            "current_audio_index": mixer_session.current_audio_index,
            "current_audio_name": current.name if current else None,
            "input_dir": current.input_dir if current else "",
            "output_file": current.output_file if current else "",
            "available_sources": list(k for k, v in (current.source_segments if current else {}).items() if v is not None),
            "source_layout": active_layout,
            "source_layout_label": layout_profile["label_zh"],
            "source_layout_label_en": layout_profile["label_en"],
            "source_names": list(current.source_names if current else mixer_session.source_names),
            "model_type": mixer_session.model_type,
            "runtime_device": mixer_session.runtime_device,
            "runtime_device_type": mixer_session.runtime_device_type,
            "performance_summary": mixer_session.performance_summary,
            "audio_input_scan": mixer_session.audio_input_scan,
            "all_exported": mixer_session.get_all_export_completed(),
        }
    )


@app.route("/api/audio_files")
def get_audio_files():
    """获取所有音频文件列表"""
    return jsonify(
        {
            "audio_files": [
                {
                    "index": i,
                    "name": af.name,
                    "is_loaded": af.is_loaded,
                    "export_completed": af.export_completed,
                    "output_file": af.output_file,
                }
                for i, af in enumerate(mixer_session.audio_files)
            ],
            "current_index": mixer_session.current_audio_index,
            "total": len(mixer_session.audio_files),
        }
    )


@app.route("/api/select_audio/<int:index>", methods=["POST"])
def select_audio(index):
    """选择要编辑的音频文件"""
    if index < 0 or index >= len(mixer_session.audio_files):
        return jsonify({"error": "无效的音频索引"}), 400

    mixer_session.current_audio_index = index
    audio = mixer_session.current_audio

    if not audio.is_loaded:
        audio.source_segments = load_source_audio(audio.input_dir, audio.source_names)
        audio.is_loaded = True

    return jsonify(
        {
            "status": "ok",
            "name": audio.name,
            "channel_config": audio.channel_config,
            "is_loaded": audio.is_loaded,
        }
    )


@app.route("/api/config")
def get_config():
    """获取当前声道配置"""
    current = mixer_session.current_audio
    active_layout = current.source_layout if current else mixer_session.source_layout
    return jsonify(
        {
            "channel_config": current.channel_config if current else {},
            "channel_count": mixer_session.channel_count,
            "default_config": mixer_session.default_config,
            "current_audio_name": current.name if current else None,
            "source_layout": active_layout,
            "source_names": list(current.source_names if current else mixer_session.source_names),
        }
    )


@app.route("/api/config", methods=["POST"])
def update_config():
    """更新当前音频的声道配置"""
    data = request.json
    current = mixer_session.current_audio
    if current:
        current.channel_config = data.get("channel_config", current.channel_config)
    return jsonify({"status": "ok"})


@app.route("/api/config_slots")
def get_config_slots():
    """读取指定布局前缀的本地配置槽"""
    prefix = request.args.get("prefix", "")
    try:
        return jsonify({"slots": load_slots(prefix)})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/config_slots", methods=["POST"])
def update_config_slots():
    """保存指定布局前缀的本地配置槽到 config/ 目录"""
    data = request.json or {}
    prefix = data.get("prefix", "")
    slots = data.get("slots", [])

    try:
        saved = save_slots(prefix, slots)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except OSError as exc:
        return jsonify({"error": f"写入配置槽失败 / Failed to write slots: {exc}"}), 500

    return jsonify({"status": "ok", "count": len(saved)})


@app.route("/api/default_config")
def get_default_config():
    """获取服务器端默认配置"""
    return jsonify(
        {
            "default_config": mixer_session.default_config,
            "channel_count": mixer_session.channel_count,
            "source_layout": mixer_session.source_layout,
            "source_names": list(mixer_session.source_names),
        }
    )


@app.route("/api/switch_channel_mode", methods=["POST"])
def switch_channel_mode():
    """切换声道模式 (5.1 <-> 7.1)"""
    data = request.json
    new_channel_count = data.get("channel_count")

    if new_channel_count not in [5, 7]:
        return jsonify({"error": "无效的声道数量"}), 400

    mixer_session.channel_count = new_channel_count

    new_default_config = get_default_channel_config(
        new_channel_count,
        mixer_session.source_layout,
    )

    mixer_session.default_config = new_default_config

    suffix = "_5.1.flac" if new_channel_count == 5 else "_7.1.flac"
    for af in mixer_session.audio_files:
        af.channel_config = copy.deepcopy(new_default_config)
        base_name = af.name
        af.output_file = os.path.join(mixer_session.output_directory, base_name + suffix)
        af.export_completed = False

    return jsonify(
        {
            "status": "ok",
            "channel_count": new_channel_count,
            "channel_config": new_default_config,
            "default_config": new_default_config,
        }
    )


@app.route("/api/apply_config_to_all", methods=["POST"])
def apply_config_to_all():
    """将当前配置应用到所有音频文件"""
    data = request.json
    config = data.get("channel_config")
    if not config:
        current = mixer_session.current_audio
        if current:
            config = current.channel_config

    if config:
        for af in mixer_session.audio_files:
            af.channel_config = copy.deepcopy(config)
        return jsonify({"status": "ok", "applied_to": len(mixer_session.audio_files)})
    return jsonify({"error": "没有可用的配置"}), 400


@app.route("/api/apply_config_to_remaining", methods=["POST"])
def apply_config_to_remaining():
    """将当前配置应用到所有未导出的音频文件"""
    data = request.json
    config = data.get("channel_config")
    if not config:
        current = mixer_session.current_audio
        if current:
            config = current.channel_config

    if config:
        count = 0
        for af in mixer_session.audio_files:
            if not af.export_completed:
                af.channel_config = copy.deepcopy(config)
                count += 1
        return jsonify({"status": "ok", "applied_to": count})
    return jsonify({"error": "没有可用的配置"}), 400


@app.route("/api/reset_to_default", methods=["POST"])
def reset_to_default():
    """重置当前音频的配置为服务器端默认配置"""
    current = mixer_session.current_audio
    if current:
        current.channel_config = copy.deepcopy(mixer_session.default_config)
        return jsonify({"status": "ok", "channel_config": current.channel_config})
    return jsonify({"error": "没有选中的音频"}), 400


@app.route("/api/preview", methods=["POST"])
def generate_preview():
    """生成预览音频"""
    current = mixer_session.current_audio
    if not mixer_session.is_ready or not current:
        return jsonify({"error": "会话未就绪"}), 400

    data = request.json
    if data and "channel_config" in data:
        current.channel_config = data["channel_config"]

    try:
        multi_channel = generate_preview_audio(current.source_segments, current.channel_config, mixer_session.channel_count)

        preview_path = os.path.join(mixer_session.temp_dir, "preview.wav")
        sf.write(preview_path, multi_channel, mixer_session.sample_rate)

        # 逐声道电平包络随预览一并返回，驱动前端表桥动画。
        # The per-channel level envelope travels with the preview response to
        # drive the frontend meter animation.
        level_envelope = compute_level_envelope(
            multi_channel,
            get_channel_order(mixer_session.channel_count),
            sample_rate=mixer_session.sample_rate,
        )

        return jsonify(
            {
                "status": "ok",
                "preview_url": "/api/preview_audio",
                "channels": mixer_session.channel_count + 1,
                "level_envelope": level_envelope,
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/preview_audio")
def get_preview_audio():
    """获取预览音频文件"""
    preview_path = os.path.join(mixer_session.temp_dir, "preview.wav")
    if os.path.exists(preview_path):
        return send_file(preview_path, mimetype="audio/wav")
    return jsonify({"error": "预览文件不存在"}), 404


@app.route("/api/source_audio/<source_name>")
def get_source_audio(source_name):
    """获取原始音源文件"""
    current = mixer_session.current_audio
    if not current:
        return jsonify({"error": "没有选中的音频"}), 404
    source_file = os.path.join(current.input_dir, f"{source_name}.wav")
    if os.path.exists(source_file):
        return send_file(source_file, mimetype="audio/wav")
    return jsonify({"error": "源文件不存在"}), 404


@app.route("/api/export", methods=["POST"])
def export_final():
    """导出当前音频的最终混音文件"""
    current = mixer_session.current_audio
    if not mixer_session.is_ready or not current:
        return jsonify({"error": "会话未就绪"}), 400

    data = request.json
    if data and "channel_config" in data:
        current.channel_config = data["channel_config"]

    try:
        multi_channel = generate_preview_audio(current.source_segments, current.channel_config, mixer_session.channel_count)

        sf.write(current.output_file, multi_channel, mixer_session.sample_rate, format="FLAC")

        current.export_completed = True

        return jsonify(
            {
                "status": "ok",
                "output_file": current.output_file,
                "all_exported": mixer_session.get_all_export_completed(),
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/export_all", methods=["POST"])
def export_all():
    """导出所有音频文件（异步，后台线程执行）"""
    if not mixer_session.is_ready:
        return jsonify({"error": "会话未就绪"}), 400

    if mixer_session.is_exporting:
        return jsonify({"error": "正在导出中，请勿重复操作"}), 400

    def _export_thread():
        mixer_session.is_exporting = True
        mixer_session.export_results = []

        files_to_export = [af for af in mixer_session.audio_files if not af.export_completed]
        mixer_session.export_total = len(files_to_export)
        mixer_session.export_progress = 0

        for af in files_to_export:
            if not af.is_loaded:
                af.source_segments = load_source_audio(af.input_dir, af.source_names)
                af.is_loaded = True

            try:
                multi_channel = generate_preview_audio(af.source_segments, af.channel_config, mixer_session.channel_count)
                sf.write(
                    af.output_file,
                    multi_channel,
                    mixer_session.sample_rate,
                    format="FLAC",
                )
                af.export_completed = True
                mixer_session.export_results.append({"name": af.name, "status": "ok", "output_file": af.output_file})
            except Exception as e:
                mixer_session.export_results.append({"name": af.name, "status": "error", "error": str(e)})

            mixer_session.export_progress += 1

        # 补充已跳过的文件记录
        exported_names = {r["name"] for r in mixer_session.export_results}
        for af in mixer_session.audio_files:
            if af.export_completed and af.name not in exported_names:
                mixer_session.export_results.append({"name": af.name, "status": "already_exported"})

        mixer_session.is_exporting = False

    t = threading.Thread(target=_export_thread, daemon=True)
    t.start()

    return jsonify({"status": "started"})


@app.route("/api/export_progress")
def export_progress():
    """查询导出进度"""
    return jsonify(
        {
            "is_exporting": mixer_session.is_exporting,
            "progress": mixer_session.export_progress,
            "total": mixer_session.export_total,
            "results": None if mixer_session.is_exporting else mixer_session.export_results,
            "all_exported": mixer_session.get_all_export_completed(),
        }
    )


@app.route("/api/back_to_setup", methods=["POST"])
def back_to_setup():
    """
    返回设置页：释放混音会话，但保留分离缓存与设置页选择。
    Return to the setup page by releasing the mixing session while keeping
    the separation cache and setup-page selections.

    Params：
        无 / None

    Returns：
        Response：重置结果；导出进行中时返回错误。
        Response, reset result; an error is returned while an export is running.
    """
    if mixer_session.is_exporting:
        return jsonify({"status": "error", "error": "导出进行中，无法返回设置页"})

    mixer_session.audio_files = []
    mixer_session.current_audio_index = 0
    mixer_session.is_ready = False
    mixer_session.processing_status = "idle"
    mixer_session.processing_message = ""
    mixer_session.processing_progress = ""
    mixer_session.processing_error = ""
    mixer_session.failed_files = []
    mixer_session.export_progress = 0
    mixer_session.export_total = 0
    mixer_session.export_results = []

    # 释放预览音频占用的内存；temp/ 下的分离缓存保留，便于重新处理后复用。
    # Release preview-audio memory; the separation cache under temp/ is kept
    # so a later processing run can reuse it.
    gc.collect()

    return jsonify({"status": "ok"})


@app.route("/api/shutdown", methods=["POST"])
def shutdown():
    """关闭服务器"""
    data = request.json or {}
    delete_temp = data.get("delete_temp", False)

    if delete_temp:
        import shutil

        temp_dir = os.path.join(os.getcwd(), "temp")
        if os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
                print(f"已删除临时目录: {temp_dir}")
            except Exception as e:
                print(f"删除临时目录失败: {e}")

    mixer_session.should_exit = True
    return jsonify({"status": "shutting down"})


_server = None


def start_web_mixer(
    input_dir,
    output_file,
    channel_count,
    port=5000,
    source_layout="music",
    source_names=None,
    model_type="bs_roformer",
):
    """
    启动 Web 混音器（单文件模式，保持向后兼容）。
    Start the Web mixer in single-file mode while preserving backward compatibility.

    Params：
    - input_dir: str，分离后的音频文件目录。
      str, directory containing separated audio stems.
    - output_file: str，输出文件路径。
      str, output file path.
    - channel_count: int，全带宽声道数，支持 5 或 7。
      int, full-bandwidth channel count; 5 or 7 are supported.
    - port: int，Web 服务端口。
      int, Web server port.
    - source_layout: str，音源布局标识。
      str, source-layout identifier.
    - source_names: list[str] | None，stem 名称列表。
      list[str] | None, stem-name list.
    - model_type: str，生成这些 stem 的模型类型。
      str, model type that generated the stems.

    Returns:
    - bool：是否成功导出。
      bool, whether export completed successfully.
    """
    audio_name = os.path.basename(os.path.dirname(output_file)) or "audio"
    audio_files = [{"name": audio_name, "input_dir": input_dir, "output_file": output_file}]
    return start_web_mixer_batch(
        audio_files,
        channel_count,
        port,
        source_layout=source_layout,
        source_names=source_names,
        model_type=model_type,
    )


def start_web_mixer_batch(
    audio_files_info,
    channel_count,
    port=5000,
    source_layout="music",
    source_names=None,
    model_type="bs_roformer",
):
    """
    启动 Web 混音器（批量模式）。
    Start the Web mixer in batch mode.

    Params：
    - audio_files_info: list[dict]，音频文件信息列表，每项包含 name、input_dir、output_file。
      list[dict], audio-file information entries containing name, input_dir, and output_file.
    - channel_count: int，全带宽声道数，支持 5 或 7。
      int, full-bandwidth channel count; 5 or 7 are supported.
    - port: int，Web 服务端口。
      int, Web server port.
    - source_layout: str，音源布局标识。
      str, source-layout identifier.
    - source_names: list[str] | None，stem 名称列表。
      list[str] | None, stem-name list.
    - model_type: str，生成这些 stem 的模型类型。
      str, model type that generated the stems.

    Returns:
    - bool：是否所有文件都成功导出。
      bool, whether all files were exported successfully.
    """
    global mixer_session, _server

    mixer_session = MixerSession()
    mixer_session.channel_count = channel_count
    mixer_session.sample_rate = 48000
    mixer_session.model_type = model_type
    mixer_session.source_layout = source_layout
    layout_profile = get_source_layout_profile(source_layout)
    mixer_session.source_names = list(source_names if source_names is not None else layout_profile["stems"])
    mixer_session.default_config = get_default_channel_config(
        channel_count,
        source_layout,
    )

    for info in audio_files_info:
        af = AudioFile(
            info["name"],
            info["input_dir"],
            info["output_file"],
            source_layout=source_layout,
            source_names=mixer_session.source_names,
        )
        af.channel_config = copy.deepcopy(mixer_session.default_config)
        mixer_session.audio_files.append(af)

    if mixer_session.audio_files:
        first_audio = mixer_session.audio_files[0]
        print(f"正在加载音频文件: {first_audio.name}...")
        first_audio.source_segments = load_source_audio(
            first_audio.input_dir,
            first_audio.source_names,
        )
        first_audio.is_loaded = True

    mixer_session.is_ready = True

    file_count = len(audio_files_info)
    print(f"\n{'='*50}")
    print("Web 混音器已启动!")
    print(f"共 {file_count} 个音频文件待处理")
    print(f"请在浏览器中打开: http://localhost:{port}")
    print(f"{'='*50}\n")

    def open_browser():
        import time

        time.sleep(1)
        webbrowser.open(f"http://localhost:{port}")

    threading.Thread(target=open_browser, daemon=True).start()

    def check_exit():
        import time

        while not mixer_session.should_exit:
            time.sleep(0.5)
        if _server:
            _server.shutdown()

    threading.Thread(target=check_exit, daemon=True).start()

    try:
        from werkzeug.serving import make_server

        _server = make_server("0.0.0.0", port, app, threaded=True)
        print(f"服务器启动在端口 {port}...")
        _server.serve_forever()
    except Exception as e:
        print(f"服务器已关闭: {e}")

    print("Web 混音器已关闭")

    return mixer_session.get_all_export_completed()


def start_web_mixer_setup(port=5000):
    """
    启动 Web 混音器（设置模式）
    从设置页面开始，用户在 Web GUI 中选择所有配置

    Parameters:
    ----------
    port : int
        Web 服务端口

    Returns:
    -------
    bool
        是否所有文件都成功导出
    """
    global mixer_session, _tk_initialized

    mixer_session = MixerSession()
    mixer_session.setup_mode = True
    mixer_session.is_ready = False

    print(f"\n{'='*50}")
    print("多声道混音工具 Web GUI")
    print(f"请在浏览器中打开: http://localhost:{port}")
    print(f"{'='*50}\n")

    tk_root = Tk()
    tk_root.withdraw()
    _tk_initialized = True

    def open_browser():
        import time

        time.sleep(1)
        webbrowser.open(f"http://localhost:{port}")

    threading.Thread(target=open_browser, daemon=True).start()

    def check_exit():
        import time

        while not mixer_session.should_exit:
            time.sleep(0.5)
        if _server:
            _server.shutdown()
        tk_root.quit()

    threading.Thread(target=check_exit, daemon=True).start()

    def run_server():
        global _server
        try:
            from werkzeug.serving import make_server

            _server = make_server("0.0.0.0", port, app, threaded=True)
            print(f"服务器启动在端口 {port}...")
            _server.serve_forever()
        except Exception as e:
            print(f"服务器已关闭: {e}")

    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    process_dir_requests(tk_root)
    try:
        tk_root.mainloop()
    except Exception:
        pass

    print("Web 混音器已关闭")

    return mixer_session.get_all_export_completed()


if __name__ == "__main__":
    if len(sys.argv) >= 4:
        input_dir = sys.argv[1]
        output_file = sys.argv[2]
        channel_count = int(sys.argv[3])
        start_web_mixer(input_dir, output_file, channel_count)
    elif len(sys.argv) == 2 and sys.argv[1] == "--setup":
        start_web_mixer_setup()
    else:
        start_web_mixer_setup()
