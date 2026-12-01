"""
模型注册与 models.yaml 解析模块。
Model registry and models.yaml parsing module.

该模块把“模型权重、推理配置、模型类型、音源布局”绑定在一起，
使 Web GUI 能根据模型能力自动选择正确的推理参数和默认声道布局。
This module binds model weights, inference configs, model types, and source
layouts together so the Web GUI can automatically select the correct inference
arguments and default channel layout for each model.
"""

from pathlib import Path

import yaml

# 项目根目录：web_core 的上一级。
# Project root: the parent directory of web_core.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 模型注册表文件名（项目根目录下的 YAML）。
# Model registry file name (YAML in the project root).
MODEL_REGISTRY_FILENAME = "models.yaml"

# 推理后端当前支持的模型类型。
# Model types currently supported by the inference backend.
SUPPORTED_MODEL_TYPES = {"bs_roformer", "mel_band_roformer", "bandit_v2", "dbs_tiger", "sfc_locoformer"}

# 各模型类型的许可元数据，用于在 Web UI 中提示权重使用限制。
# 许可属于模型家族权重的固有事实，因此按类型统一维护；推荐标记与特点标签
# 属于逐实例的编辑性元数据，在 models.yaml 中声明。
# License metadata for each model type, used in the Web UI to surface weight
# usage restrictions. Licenses are inherent facts of the model-family weights
# and are maintained per type; recommended flags and feature tags are editorial
# per-instance metadata declared in models.yaml.
MODEL_TYPE_LICENSES = {
    "bs_roformer": {
        "license": "MIT",
        "noncommercial": False,
    },
    "mel_band_roformer": {
        "license": "MIT",
        "noncommercial": False,
    },
    "bandit_v2": {
        "license": "CC BY-SA 4.0",
        "noncommercial": False,
    },
    "dbs_tiger": {
        "license": "Apache-2.0",
        "noncommercial": False,
    },
    "sfc_locoformer": {
        "license": "CC BY-NC-SA 4.0",
        "noncommercial": True,
    },
}


# 音源布局档案。stems 的顺序同时是分离输出与 Web UI 的展示顺序。
# Source-layout profiles. The stem order is used for both separation output and Web UI display order.
SOURCE_LAYOUTS = {
    "music": {
        "label_zh": "音乐六分离（人声/低音/鼓/吉他/钢琴/其他）",
        "label_en": "Music six-stem layout (vocals/bass/drums/guitar/piano/other)",
        "stems": ["vocals", "bass", "drums", "guitar", "piano", "other"],
        "extract_instrumental": True,
    },
    "cinematic": {
        "label_zh": "影视剧三分离（对白/音乐/音效）",
        "label_en": "Cinematic three-stem layout (speech/music/sfx)",
        "stems": ["speech", "music", "sfx"],
        "extract_instrumental": False,
    },
}


def get_source_layout_profile(source_layout):
    """
    获取音源布局档案。
    Get a source-layout profile.

    Params：
    - source_layout: str，布局标识，例如 ``music`` 或 ``cinematic``。
      str, layout identifier such as ``music`` or ``cinematic``.

    Returns:
    - dict：布局档案字典。
      dict, the layout profile dictionary.

    Raises:
    - ValueError：布局不存在时抛出。
      ValueError, raised when the layout does not exist.
    """
    if source_layout not in SOURCE_LAYOUTS:
        supported = ", ".join(sorted(SOURCE_LAYOUTS))
        raise ValueError(f"未知音源布局 / Unknown source layout: {source_layout}; supported: {supported}")
    return SOURCE_LAYOUTS[source_layout]


def build_model_info(
    model_id,
    model_file_candidates,
    config_file,
    display_name=None,
    model_type="bs_roformer",
    source_layout="music",
    extract_instrumental=None,
    description="",
    recommended=False,
    feature_tag="",
):
    """
    构造标准化的模型信息字典。
    Build a normalized model-information dictionary.

    Params：
    - model_id: str | int，模型在 UI 中的稳定标识。
      str | int, stable model identifier in the UI.
    - model_file_candidates: list[str]，权重候选文件名列表；第一个已下载的生效。
      list[str], weight-file candidates; the first downloaded file wins.
    - config_file: str，YAML 配置文件名。
      str, YAML configuration-file name.
    - display_name: str | None，界面显示名称。
      str | None, human-readable display name.
    - model_type: str，推理模型类型。
      str, inference model type.
    - source_layout: str，模型输出音源布局。
      str, source layout produced by the model.
    - extract_instrumental: bool | None，是否让推理脚本额外生成 instrumental 残差轨。
      bool | None, whether the inference script should additionally generate an instrumental residual stem.
    - description: str，模型介绍，展示在设置页卡片上。
      str, model description shown on the setup-page card.
    - recommended: bool，是否为该模式下的推荐模型。
      bool, whether the model is recommended within its mode.
    - feature_tag: str，特点标签文本。
      str, feature tag text.

    Returns:
    - dict：标准化模型信息。
      dict, normalized model information.
    """
    if model_type not in SUPPORTED_MODEL_TYPES:
        supported = ", ".join(sorted(SUPPORTED_MODEL_TYPES))
        raise ValueError(f"未知模型类型 / Unknown model type: {model_type}; supported: {supported}")

    profile = get_source_layout_profile(source_layout)
    if extract_instrumental is None:
        extract_instrumental = profile["extract_instrumental"]

    candidates = [str(part).strip() for part in model_file_candidates if str(part).strip()]
    if not candidates:
        raise ValueError("模型文件候选不能为空 / Model file candidates must not be empty")
    primary_model_file = candidates[0]

    if not display_name:
        display_name = primary_model_file.replace(".ckpt", "").replace(".pt", "")

    # 许可元数据按模型类型查表注入；推荐与特点标签为逐实例编辑性元数据，由注册表声明。
    # License metadata is injected per model type; recommendation and feature tags
    # are editorial per-instance metadata declared in the registry.
    license_meta = MODEL_TYPE_LICENSES.get(model_type, {"license": "", "noncommercial": False})

    return {
        "id": str(model_id),
        "model_file": primary_model_file,
        "model_file_candidates": candidates,
        "config_file": config_file,
        "display_name": display_name,
        "model_type": model_type,
        "source_layout": source_layout,
        "layout_label": profile["label_zh"],
        "layout_label_en": profile["label_en"],
        "stems": list(profile["stems"]),
        "extract_instrumental": bool(extract_instrumental),
        "license": license_meta["license"],
        "noncommercial": bool(license_meta["noncommercial"]),
        "description": str(description or ""),
        "recommended": bool(recommended),
        "feature_tag": str(feature_tag or ""),
    }


def parse_registry_entry(entry, model_id, source_layout):
    """
    解析 models.yaml 中的一条模型注册项。
    Parse one model registry entry from models.yaml.

    Params：
    - entry: dict，YAML 注册项。
      dict, YAML registry entry.
    - model_id: int，分配给该模型的数字标识。
      int, numeric identifier assigned to this model.
    - source_layout: str，该条目所属的音源布局分组。
      str, source-layout group the entry belongs to.

    Returns:
    - dict：标准化模型信息。
      dict, normalized model information.

    Raises:
    - ValueError：必填字段缺失或非法时抛出。
      ValueError, raised when required fields are missing or invalid.
    """
    if not isinstance(entry, dict):
        raise ValueError("注册项必须是映射 / Registry entry must be a mapping")

    name = str(entry.get("name") or "").strip()
    separator = str(entry.get("separator") or "").strip()
    config_file = str(entry.get("config_file") or "").strip()
    model_files = entry.get("model_files")

    if not name:
        raise ValueError("缺少展示名称 / Missing display name")
    if not separator:
        raise ValueError("缺少 separator 类型 / Missing separator type")
    if not config_file:
        raise ValueError("缺少 config_file / Missing config_file")
    if not isinstance(model_files, list) or not model_files:
        raise ValueError("model_files 必须是非空列表 / model_files must be a non-empty list")

    extract_instrumental = entry.get("extract_instrumental")
    if extract_instrumental is not None:
        extract_instrumental = bool(extract_instrumental)

    return build_model_info(
        model_id=model_id,
        model_file_candidates=model_files,
        config_file=config_file,
        display_name=name,
        model_type=separator,
        source_layout=source_layout,
        extract_instrumental=extract_instrumental,
        description=entry.get("description", ""),
        recommended=bool(entry.get("recommended", False)),
        feature_tag=entry.get("feature_tag", ""),
    )


def get_fallback_model_info():
    """
    获取默认 BS-RoFormer 模型信息。
    Get fallback BS-RoFormer model information.

    Returns:
    - dict：默认可用模型信息。
      dict, default model information.
    """
    return build_model_info(
        model_id="0",
        model_file_candidates=["BS-Rofo-SW-Fixed.ckpt"],
        config_file="BS-Rofo-SW-Fixed.yaml",
        display_name="BS-RoFormer (默认)",
        model_type="bs_roformer",
        source_layout="music",
    )


def load_model_configs(base_dir=None):  # noqa: C901
    """
    从 models.yaml 加载本机已下载权重且配置存在的模型列表。
    Load models from models.yaml when both their weights and YAML configs exist locally.

    Params：
    - base_dir: str | Path | None，项目根目录；默认根据当前文件位置推断。
      str | Path | None, project root; inferred from this file when omitted.

    Returns:
    - list[dict]：可选择的模型列表，至少包含一个 fallback 项以保持旧 UI 行为。
      list[dict], selectable models; contains at least one fallback item to preserve legacy UI behavior.
    """
    root = Path(base_dir) if base_dir is not None else PROJECT_ROOT
    registry_file = root / MODEL_REGISTRY_FILENAME

    if not registry_file.exists():
        return [get_fallback_model_info()]

    models = []
    try:
        with registry_file.open("r", encoding="utf-8") as handle:
            registry = yaml.safe_load(handle)

        if not isinstance(registry, dict):
            raise ValueError(
                "注册表顶层必须是按音源模式分组的映射 / Registry top level must be a mapping grouped by stem mode"
            )

        # 按 YAML 文档顺序遍历模式分组；组内列表顺序即 UI 展示顺序。
        # Iterate mode groups in YAML document order; list order within each
        # group is the UI display order.
        for source_layout, entries in registry.items():
            if source_layout not in SOURCE_LAYOUTS:
                print(f"跳过未知音源模式分组 / Skipping unknown stem-mode group: {source_layout}")
                continue
            if not isinstance(entries, list):
                print(f"跳过非列表分组 / Skipping non-list group: {source_layout}")
                continue

            for entry in entries:
                try:
                    model_info = parse_registry_entry(entry, len(models), source_layout)
                except ValueError as exc:
                    print(f"跳过无效模型配置 / Skipping invalid model entry: {entry!r} ({exc})")
                    continue

                config_path = root / "separator" / "configs" / model_info["config_file"]
                model_path = None
                for candidate in model_info["model_file_candidates"]:
                    candidate_path = root / "separator" / "models" / candidate
                    if candidate_path.exists():
                        model_path = candidate_path
                        model_info["model_file"] = candidate
                        break

                # 只展示权重和配置都已存在的模型，避免用户在 UI 中选择后运行时才失败。
                # Only expose models whose weights and configs exist, preventing runtime failures after selection.
                if model_path is not None and config_path.exists():
                    models.append(model_info)
    except Exception as exc:
        print(f"读取模型配置文件失败 / Failed to read model registry: {exc}")

    if not models:
        return [get_fallback_model_info()]

    # 重新连续编号；被跳过的未下载模型不应在 UI 中制造空洞 ID。
    # Renumber entries consecutively; skipped undownloaded models must not create sparse UI IDs.
    for index, model_info in enumerate(models):
        model_info["id"] = str(index)

    return models
