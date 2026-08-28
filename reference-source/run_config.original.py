"""求解器进程启动前归一化海工运行参数。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_CAL_TIME = 500.0
DEFAULT_DT = 0.02
DEFAULT_OUT_STEP = 0.5

_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=")
_NUMBER_RE = re.compile(
    r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[dDeE][-+]?\d+)?"
)
_TIME_RE = re.compile(r"(?<![A-Za-z0-9])(\d+(?:\.\d+)?)s(?![A-Za-z0-9])")
_DT_RE = re.compile(r"(?:^|[-_])dt(\d+)(?=$|[-_.])", re.IGNORECASE)
_OUT_RE = re.compile(r"(?:^|[-_])out(\d+)(?=$|[-_.])", re.IGNORECASE)


@dataclass
class RunConfigPatch:
    """一次求解运行使用的 config.dat 参数摘要。"""

    case_type: str
    cal_time: float
    dt: float
    out_step: float
    sta_type: int
    source: str = ""
    changed: bool = False
    warnings: list[str] = field(default_factory=list)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "case_type": self.case_type,
            "cal_time": self.cal_time,
            "dt": self.dt,
            "out_step": self.out_step,
            "sta_type": self.sta_type,
            "source": self.source,
            "changed": self.changed,
            "warnings": list(self.warnings),
        }


@dataclass
class _InferredRunConfig:
    cal_time: float | None = None
    dt: float | None = None
    out_step: float | None = None
    source: str = ""


def normalize_run_config(
    working_dir: str | Path,
    *,
    case_type: str,
    project: dict[str, Any] | None = None,
) -> RunConfigPatch | None:
    """把旧版 config.dat 运行参数修补为求解器安全状态。

    旧版 .sopro 示例经常把 cal_time/dt/out_step 保持为 0，并把真实运行参数
    编在文件名里，例如 500s-dt002-out05。求解器在生成静态结果前会拒绝
    dt=0，因此适配层在提交时统一归一化这些参数。
    """

    root = Path(working_dir)
    config_path = root / "config.dat"
    if not config_path.is_file():
        return None

    case = str(case_type or "dynamic").strip().lower()
    if case not in {"static", "dynamic"}:
        case = "dynamic"
    sta_type = 0 if case == "static" else 1

    text = config_path.read_text(encoding="utf-8", errors="ignore")
    current = _read_values(text)
    inferred = infer_run_config(project=project, working_dir=root)
    warnings: list[str] = []

    dt = _positive(current.get("dt")) or inferred.dt
    out_step = _positive(current.get("out_step")) or inferred.out_step

    if dt is None:
        dt = DEFAULT_DT
        warnings.append("dt missing or non-positive; used default 0.02")
    if out_step is None:
        out_step = DEFAULT_OUT_STEP
        warnings.append("out_step missing or non-positive; used default 0.5")
    if case == "static":
        current_cal_time = _positive(current.get("cal_time"))
        cal_time = dt
        if current_cal_time is None:
            warnings.append("static cal_time missing or non-positive; used one time step")
        elif abs(current_cal_time - cal_time) > 1.0e-12:
            warnings.append("static cal_time forced to one time step")
    else:
        cal_time = _positive(current.get("cal_time")) or inferred.cal_time
        if cal_time is None:
            cal_time = DEFAULT_CAL_TIME
            warnings.append("cal_time missing or non-positive; used default 500.0")

    replacements = {
        "cal_time": f"cal_time = {_format_fortran(cal_time)}",
        "dt": f"dt = {_format_fortran(dt)}",
        "out_step": f"out_step = {_format_plain(out_step)}",
        "sta_type": f"sta_Type = {sta_type}",
    }
    if case == "dynamic":
        replacements.update({
            "wang_moor": "wang_moor=1",
            "yang_moor": "yang_moor=0",
        })
    new_text = _rewrite_assignments(text, replacements)
    changed = new_text != text
    if changed:
        config_path.write_text(new_text, encoding="utf-8")

    return RunConfigPatch(
        case_type=case,
        cal_time=cal_time,
        dt=dt,
        out_step=out_step,
        sta_type=sta_type,
        source=inferred.source,
        changed=changed,
        warnings=warnings,
    )


def normalize_initial_project_config(
    input_dir: str | Path,
    *,
    project: dict[str, Any] | None = None,
) -> RunConfigPatch | None:
    """把已打开 .sopro 的 INPUT 默认值修补为可编辑、可运行状态。

    这里有意区别于 ``normalize_run_config``：打开工程时只从 .sopro 文件名
    或已有 config 中恢复用户配置的时长、时间步和输出间隔，不强制改成静态
    单步运行。静态/动态提交时仍会在 worker staged 副本上应用运行专用参数。
    """

    root = Path(input_dir)
    config_path = root / "config.dat"
    if not config_path.is_file():
        return None

    text = config_path.read_text(encoding="utf-8", errors="ignore")
    current = _read_values(text)
    inferred = infer_run_config(project=project, working_dir=root)
    warnings: list[str] = []

    cal_time = _positive(current.get("cal_time")) or inferred.cal_time
    dt = _positive(current.get("dt")) or inferred.dt
    out_step = _positive(current.get("out_step")) or inferred.out_step
    sta_type_value = current.get("sta_type")
    sta_type = int(sta_type_value) if sta_type_value in {0.0, 1.0} else 0

    if cal_time is None:
        cal_time = DEFAULT_CAL_TIME
        warnings.append("cal_time missing or non-positive; used default 500.0")
    if dt is None:
        dt = DEFAULT_DT
        warnings.append("dt missing or non-positive; used default 0.02")
    if out_step is None:
        out_step = DEFAULT_OUT_STEP
        warnings.append("out_step missing or non-positive; used default 0.5")

    replacements = {
        "cal_time": f"cal_time = {_format_fortran(cal_time)}",
        "dt": f"dt = {_format_fortran(dt)}",
        "out_step": f"out_step = {_format_plain(out_step)}",
    }
    if "sta_type" not in current:
        replacements["sta_type"] = f"sta_Type = {sta_type}"
    new_text = _rewrite_assignments(text, replacements)
    changed = new_text != text
    if changed:
        config_path.write_text(new_text, encoding="utf-8")

    return RunConfigPatch(
        case_type="initial",
        cal_time=cal_time,
        dt=dt,
        out_step=out_step,
        sta_type=sta_type,
        source=inferred.source,
        changed=changed,
        warnings=warnings,
    )


def infer_run_config(
    *,
    project: dict[str, Any] | None = None,
    working_dir: str | Path | None = None,
) -> _InferredRunConfig:
    result = _InferredRunConfig()
    for text in _candidate_texts(project, working_dir):
        if result.cal_time is None:
            match = _TIME_RE.search(text)
            if match:
                result.cal_time = float(match.group(1))
                result.source = result.source or text
        if result.dt is None:
            match = _DT_RE.search(text)
            if match:
                result.dt = _coded_decimal(match.group(1))
                result.source = result.source or text
        if result.out_step is None:
            match = _OUT_RE.search(text)
            if match:
                result.out_step = _coded_decimal(match.group(1))
                result.source = result.source or text
        if result.cal_time is not None and result.dt is not None and result.out_step is not None:
            break
    return result


def _candidate_texts(
    project: dict[str, Any] | None,
    working_dir: str | Path | None,
) -> list[str]:
    values: list[str] = []
    if isinstance(project, dict):
        for key in (
            "source_file",
            "source_path",
            "name",
            "label",
            "project_dir",
            "input_dir",
        ):
            value = str(project.get(key) or "").strip()
            if value:
                values.append(value)
                path = Path(value)
                values.append(path.name)
                values.append(path.stem)
    if working_dir is not None:
        path = Path(working_dir)
        for item in (path, path.parent, path.parent.parent):
            values.append(str(item))
            values.append(item.name)
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value and value not in seen:
            seen.add(value)
            deduped.append(value)
    return deduped


def _read_values(text: str) -> dict[str, float]:
    values: dict[str, float] = {}
    for line in text.splitlines():
        match = _ASSIGN_RE.match(line)
        if not match:
            continue
        key = match.group(1).lower()
        if key not in {"cal_time", "dt", "out_step", "sta_type"}:
            continue
        number_match = _NUMBER_RE.search(line[match.end():])
        if number_match:
            values[key] = _parse_number(number_match.group(0))
    return values


def _rewrite_assignments(text: str, replacements: dict[str, str]) -> str:
    remaining = dict(replacements)
    lines = text.splitlines()
    new_lines: list[str] = []
    for line in lines:
        match = _ASSIGN_RE.match(line)
        key = match.group(1).lower() if match else ""
        if key in remaining:
            new_lines.append(remaining.pop(key))
        else:
            new_lines.append(line)
    for key in ("cal_time", "dt", "out_step", "sta_type", "wang_moor", "yang_moor"):
        if key in remaining:
            new_lines.append(remaining.pop(key))
    for replacement in remaining.values():
        new_lines.append(replacement)
    return "\n".join(new_lines) + "\n"


def _positive(value: float | None) -> float | None:
    if value is None:
        return None
    return value if value > 0 else None


def _parse_number(value: str) -> float:
    return float(value.replace("D", "e").replace("d", "e"))


def _coded_decimal(value: str) -> float:
    digits = str(value).strip()
    if not digits:
        return 0.0
    if len(digits) == 1:
        return float(int(digits))
    return float(int(digits)) / (10 ** (len(digits) - 1))


def _format_plain(value: float) -> str:
    return f"{value:.12g}"


def _format_fortran(value: float) -> str:
    return f"{_format_plain(value)}d0"
