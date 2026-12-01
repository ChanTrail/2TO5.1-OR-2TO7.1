"""
本地配置槽文件存储模块。
Local file storage for mixer configuration slots.

该模块把混音配置槽持久化到项目根目录的 ``config/`` 文件夹，
按音源布局与声道模式分文件保存（例如 ``mixer_slots_51.json``、
``mixer_slots_cinematic_71.json``），避免浏览器 localStorage 丢失或换机不可用。
This module persists mixer configuration slots into the project-root ``config/``
directory, one file per source layout and channel mode (for example
``mixer_slots_51.json`` and ``mixer_slots_cinematic_71.json``), so presets are not
lost with browser localStorage and stay portable with the project folder.
"""

import json
import re
import threading
from pathlib import Path

# 项目根目录与配置目录 / Project root and config directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"

# 布局前缀只允许小写字母、数字与下划线，防止路径穿越。
# Layout prefixes only allow lowercase letters, digits, and underscores to prevent path traversal.
_PREFIX_PATTERN = re.compile(r"^[a-z0-9_]{1,40}$")

# 文件读写互斥锁；批处理与路由可能并发访问。
# Read/write mutex; batch processing and routes may access concurrently.
_store_lock = threading.Lock()

# 槽位名称上限，防止异常超长输入撑爆配置文件。
# Slot-name limit to keep the config file reasonable.
_MAX_SLOT_NAME_LENGTH = 80


def _validate_prefix(prefix):
    """
    校验布局前缀合法性。
    Validate a layout prefix.

    Params：
    - prefix: str，布局前缀，例如 ``music_51`` 或 ``cinematic_71``。
      str, layout prefix such as ``music_51`` or ``cinematic_71``.

    Returns:
    - str：合法前缀 / the validated prefix.

    Raises:
    - ValueError：前缀为空或含非法字符时抛出。
      ValueError, raised when the prefix is empty or contains illegal characters.
    """
    prefix = str(prefix or "").strip()
    if not _PREFIX_PATTERN.match(prefix):
        raise ValueError(f"无效布局前缀 / Invalid slot prefix: {prefix!r}")
    return prefix


def _slot_file_path(prefix):
    """
    获取布局前缀对应的槽位文件路径。
    Get the slot file path for a layout prefix.

    Params：
    - prefix: str，已校验布局前缀。
      str, validated layout prefix.

    Returns:
    - Path：槽位 JSON 文件路径 / slot JSON file path.
    """
    return CONFIG_DIR / f"mixer_slots_{prefix}.json"


def _sanitize_slot(slot):
    """
    规范化单个槽位条目。
    Normalize one slot entry.

    Params：
    - slot: dict，前端提交的槽位对象。
      dict, slot object submitted by the frontend.

    Returns:
    - dict | None：合法化槽位；输入无效时返回 None。
      dict | None, normalized slot; None when the input is invalid.
    """
    if not isinstance(slot, dict):
        return None

    try:
        slot_id = int(slot.get("id"))
    except (TypeError, ValueError):
        return None

    name = str(slot.get("name") or f"配置 {slot_id}").strip() or f"配置 {slot_id}"
    config = slot.get("config")

    return {
        "id": slot_id,
        "name": name[:_MAX_SLOT_NAME_LENGTH],
        "config": config if isinstance(config, dict) else None,
    }


def sanitize_slots(slots):
    """
    规范化槽位列表，剔除无效条目并去重 ID。
    Sanitize a slot list, dropping invalid entries and duplicate IDs.

    Params：
    - slots: list，前端提交的槽位列表。
      list, slot list submitted by the frontend.

    Returns:
    - list[dict]：规范化槽位列表 / sanitized slot list.
    """
    if not isinstance(slots, list):
        return []

    sanitized = []
    seen_ids = set()
    for slot in slots:
        normalized = _sanitize_slot(slot)
        if normalized is None or normalized["id"] in seen_ids:
            continue
        seen_ids.add(normalized["id"])
        sanitized.append(normalized)
    return sanitized


def load_slots(prefix):
    """
    读取指定布局前缀的槽位列表。
    Load the slot list for a layout prefix.

    Params：
    - prefix: str，布局前缀。
      str, layout prefix.

    Returns:
    - list[dict]：槽位列表；文件不存在或损坏时为空列表。
      list[dict], slot list; empty when the file is missing or corrupted.
    """
    path = _slot_file_path(_validate_prefix(prefix))
    if not path.is_file():
        return []

    with _store_lock:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

    slots = data.get("slots") if isinstance(data, dict) else None
    return sanitize_slots(slots)


def save_slots(prefix, slots):
    """
    保存指定布局前缀的槽位列表（原子写入）。
    Save the slot list for a layout prefix with an atomic write.

    Params：
    - prefix: str，布局前缀。
      str, layout prefix.
    - slots: list，槽位列表。
      list, slot list.

    Returns:
    - list[dict]：实际写入的规范化槽位列表 / sanitized slot list that was written.
    """
    path = _slot_file_path(_validate_prefix(prefix))
    sanitized = sanitize_slots(slots)

    with _store_lock:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps({"slots": sanitized}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp_path.replace(path)

    return sanitized
