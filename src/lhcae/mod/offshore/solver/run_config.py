"""求解器进程启动前归一化海工运行参数（B1 开发包初始版）。

这是有意保留的“未完成”实现：

- 只处理 `cal_time` / `dt` / `out_step` 三个已有字段。
- `out_stride`（帧输出步长）与 `detailed_out`（详细帧输出）还没有接进
  parameter_catalog，因此读取/写回都看不到它们。
- 写回新增字段时没有记录 warning。

测试描述 B1 要补的行为。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..input.parameter_catalog import OUTPUT_FREQUENCY_FIELDS

DEFAULT_CAL_TIME = 500.0
DEFAULT_DT = 0.02
DEFAULT_OUT_STEP = 0.5

_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=")
_NUMBER_RE = re.compile(
    r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[dDeE][-+]?\d+)?"
)


@dataclass
class OffshoreRunProfile:
    """动态输出频率参数集合。

    字段对齐 ``parameter_catalog.OUTPUT_FREQUENCY_FIELDS`` 的 ``profile_attr``：
    - ``cal_time`` 总计算时间
    - ``dt`` 时间步长
    - ``output_interval`` 输出间隔（对应 config.dat 的 out_step）
    - ``output_stride`` 帧输出步长
    - ``detailed_frame_output`` 是否输出 mooring/riser 详细 frame
    """

    cal_time: float | None = None
    dt: float | None = None
    output_interval: float | None = None
    output_stride: int | None = None
    detailed_frame_output: bool | None = None


@dataclass
class RunConfigPatch:
    """一次运行参数应用的摘要。"""

    case_type: str
    profile: OffshoreRunProfile
    source: str = ""
    changed: bool = False
    warnings: list[str] = field(default_factory=list)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "case_type": self.case_type,
            "profile": {
                "cal_time": self.profile.cal_time,
                "dt": self.profile.dt,
                "output_interval": self.profile.output_interval,
                "output_stride": self.profile.output_stride,
                "detailed_frame_output": self.profile.detailed_frame_output,
            },
            "source": self.source,
            "changed": self.changed,
            "warnings": list(self.warnings),
        }


def read_run_profile(config_path: str | Path) -> OffshoreRunProfile:
    """从 config.dat 读取当前输出频率参数。

    B1：当前只解析已接入的三个字段（cal_time / dt / out_step），
    ``output_stride`` / ``detailed_frame_output`` 还没接进 catalog。
    """
    text = Path(config_path).read_text(encoding="utf-8", errors="ignore")
    values = _read_values(text)
    profile = OffshoreRunProfile()
    for fdef in OUTPUT_FREQUENCY_FIELDS:
        value = values.get(fdef.key)
        if value is None:
            continue
        attr = fdef.profile_attr
        if fdef.kind == "int":
            setattr(profile, attr, int(value))
        elif fdef.kind == "bool":
            setattr(profile, attr, int(value) != 0)
        else:
            setattr(profile, attr, value)
    return profile


def apply_run_profile(
    staged_dir: str | Path,
    profile: OffshoreRunProfile,
    *,
    case_type: str = "dynamic",
) -> RunConfigPatch:
    """把 profile 写进 staged copy 的 config.dat（不修改用户原始工程）。

    调用方传入的是 worker 的 staged 目录，本函数只写该目录下的 config.dat。

    B1：当前只写回已接入的字段；``output_stride`` / ``detailed_out``
    没有写回；写回新增字段时也没有记录 warning。
    """
    root = Path(staged_dir)
    config_path = root / "config.dat"
    if not config_path.is_file():
        return RunConfigPatch(
            case_type=case_type,
            profile=profile,
            changed=False,
            warnings=["config.dat 不存在"],
        )

    text = config_path.read_text(encoding="utf-8", errors="ignore")
    replacements: dict[str, str] = {}
    for fdef in OUTPUT_FREQUENCY_FIELDS:
        value = getattr(profile, fdef.profile_attr)
        if value is None:
            continue
        replacements[fdef.key] = _format_value(fdef, value)

    new_text = _rewrite_assignments(text, replacements)
    changed = new_text != text
    if changed:
        config_path.write_text(new_text, encoding="utf-8")

    return RunConfigPatch(
        case_type=case_type,
        profile=profile,
        changed=changed,
        warnings=[],
    )


def _read_values(text: str) -> dict[str, float]:
    values: dict[str, float] = {}
    for line in text.splitlines():
        match = _ASSIGN_RE.match(line)
        if not match:
            continue
        key = match.group(1).lower()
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
    for replacement in remaining.values():
        new_lines.append(replacement)
    return "\n".join(new_lines) + "\n"


def _format_value(fdef, value: Any) -> str:
    if fdef.kind == "bool":
        return f"{fdef.key} = {1 if value else 0}"
    if fdef.kind == "int":
        return f"{fdef.key} = {int(value)}"
    return f"{fdef.key} = {_format_fortran(float(value))}"


def _parse_number(value: str) -> float:
    return float(value.replace("D", "e").replace("d", "e"))


def _format_fortran(value: float) -> str:
    return f"{value:.12g}d0"
