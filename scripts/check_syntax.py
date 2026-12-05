# -*- coding: utf-8 -*-
"""
项目语法检查脚本 / Project syntax validation script

该脚本仅检查 Python 与 YAML 文件的语法，不导入项目模块、不执行测试、不生成字节码。
This script validates only Python and YAML syntax without importing project modules,
running tests, or generating bytecode.
"""

from __future__ import annotations

import sys
import tokenize
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

try:
    import yaml
except ImportError as exc:  # pragma: no cover - 仅在依赖缺失时触发 / only triggered when the dependency is missing
    print("缺少 PyYAML，请先执行：python -m pip install PyYAML")
    print("PyYAML is missing. Install it first with: python -m pip install PyYAML")
    raise SystemExit(2) from exc

# Python 语法检查的显式范围；避免扫描本地 .conda、node_modules 或临时目录。
# Explicit scope for Python syntax checks; avoids scanning local .conda, node_modules, or temporary directories.
PYTHON_FILES: Sequence[str] = (
    "main.py",
    "web_mixer.py",
)

PYTHON_DIRECTORIES: Sequence[str] = (
    "scripts",
    "separator",
    "web_core",
)

# YAML 语法检查的显式范围；包含模型配置、Conda 环境与 GitHub Actions 工作流。
# Explicit scope for YAML syntax checks; includes model configs, the Conda environment, and GitHub Actions workflows.
YAML_FILES: Sequence[str] = (
    "environment.yml",
    "environment-xpu.yml",
    "models.yaml",
)

YAML_DIRECTORIES: Sequence[str] = (
    ".github/workflows",
    "separator/configs",
)

ErrorReport = Tuple[Path, str]


def project_root() -> Path:
    """
    返回项目根目录。
    Return the project root directory.

    Params：
        无 / None.

    Returns：
        Path: 项目根目录的绝对路径 / Absolute path of the project root directory.
    """
    return Path(__file__).resolve().parents[1]


def iter_files(root: Path, relative_directory: str, suffixes: Sequence[str]) -> Iterable[Path]:
    """
    按稳定顺序遍历指定目录中的目标后缀文件。
    Iterate files with target suffixes in a directory in stable order.

    Params：
        root (Path): 项目根目录 / Project root directory.
        relative_directory (str): 相对目录路径 / Relative directory path.
        suffixes (Sequence[str]): 需要匹配的小写后缀列表 / Lowercase suffixes to match.

    Returns：
        Iterable[Path]: 排序后的文件路径迭代器 / Sorted iterator of file paths.
    """
    directory = root / relative_directory
    if not directory.exists():
        return []

    files: List[Path] = []
    for path in directory.rglob("*"):
        if path.is_file() and path.suffix.lower() in suffixes:
            files.append(path)
    return sorted(files)


def collect_python_files(root: Path) -> List[Path]:
    """
    收集需要检查语法的 Python 文件。
    Collect Python files whose syntax must be checked.

    Params：
        root (Path): 项目根目录 / Project root directory.

    Returns：
        List[Path]: 去重并排序后的 Python 文件列表 / Deduplicated and sorted Python file list.
    """
    files = [root / relative_file for relative_file in PYTHON_FILES]
    for directory in PYTHON_DIRECTORIES:
        files.extend(iter_files(root, directory, (".py",)))

    return sorted({path.resolve() for path in files if path.exists()})


def collect_yaml_files(root: Path) -> List[Path]:
    """
    收集需要检查语法的 YAML 文件。
    Collect YAML files whose syntax must be checked.

    Params：
        root (Path): 项目根目录 / Project root directory.

    Returns：
        List[Path]: 去重并排序后的 YAML 文件列表 / Deduplicated and sorted YAML file list.
    """
    files = [root / relative_file for relative_file in YAML_FILES]
    for directory in YAML_DIRECTORIES:
        files.extend(iter_files(root, directory, (".yaml", ".yml")))

    return sorted({path.resolve() for path in files if path.exists()})


def check_python_file(path: Path) -> Optional[str]:
    """
    使用 ``compile`` 检查单个 Python 文件的语法。
    Check the syntax of one Python file with ``compile``.

    Params：
        path (Path): 待检查的 Python 文件 / Python file to check.

    Returns：
        Optional[str]: 语法错误说明；没有错误时返回 ``None`` / Syntax error details, or ``None`` when valid.
    """
    try:
        with tokenize.open(path) as source_file:
            source = source_file.read()
        compile(source, str(path), "exec")
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        return str(exc)
    return None


def check_yaml_file(path: Path) -> Optional[str]:
    """
    使用 PyYAML 的解析器检查单个 YAML 文件的语法。
    Check the syntax of one YAML file with the PyYAML parser.

    Params：
        path (Path): 待检查的 YAML 文件 / YAML file to check.

    Returns：
        Optional[str]: 语法错误说明；没有错误时返回 ``None`` / Syntax error details, or ``None`` when valid.
    """
    try:
        with path.open("r", encoding="utf-8-sig") as yaml_file:
            yaml.compose(yaml_file, Loader=yaml.SafeLoader)
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as exc:
        return str(exc)
    return None


def relative_display_path(root: Path, path: Path) -> str:
    """
    将绝对路径转换为便于阅读的项目相对路径。
    Convert an absolute path into a readable project-relative path.

    Params：
        root (Path): 项目根目录 / Project root directory.
        path (Path): 待转换的文件路径 / File path to convert.

    Returns：
        str: 项目相对路径；无法转换时返回原路径 / Project-relative path, or the original path when conversion fails.
    """
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def validate_files(
    files: Sequence[Path],
    checker: Callable[[Path], Optional[str]],
) -> List[ErrorReport]:
    """
    使用指定检查函数验证一组文件。
    Validate a group of files with the supplied checker function.

    Params：
        files (Sequence[Path]): 待检查文件列表 / Files to check.
        checker (Callable[[Path], Optional[str]]): 接收 Path 并返回错误字符串或 None 的检查函数 / Checker accepting Path and returning an error string or None.

    Returns：
        List[ErrorReport]: 文件路径与错误说明组成的列表 / List of file paths and error details.
    """
    errors: List[ErrorReport] = []
    for path in files:
        error = checker(path)
        if error is not None:
            errors.append((path, error))
    return errors


def main() -> int:
    """
    执行全部语法检查并输出汇总结果。
    Run all syntax checks and print a summary.

    Params：
        无 / None.

    Returns：
        int: 全部通过时返回 0；存在语法错误时返回 1 / 0 when all checks pass, or 1 when syntax errors exist.
    """
    root = project_root()
    python_files = collect_python_files(root)
    yaml_files = collect_yaml_files(root)

    python_errors = validate_files(python_files, check_python_file)
    yaml_errors = validate_files(yaml_files, check_yaml_file)

    print(f"Python 语法检查 / Python syntax check: {len(python_files)} 个文件 / files")
    print(f"YAML 语法检查 / YAML syntax check: {len(yaml_files)} 个文件 / files")

    if not python_errors and not yaml_errors:
        print("语法检查全部通过 / All syntax checks passed")
        return 0

    print("\n发现语法错误 / Syntax errors found:")
    for path, error in python_errors + yaml_errors:
        print(f"- {relative_display_path(root, path)}: {error}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
