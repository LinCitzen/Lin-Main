"""B1 开发包测试：找出并接入动态输出频率参数。

初始状态（开发包原样）：
- `read_run_profile` 读不到 `output_stride` / `detailed_frame_output`。
- `apply_run_profile` 不写回这两个字段，`changed` 为 False。
- 写回新增字段时不记录 warning。

下面三个不变量测试应保持通过：
- 只改 staged copy，原始 config.dat 不被修改。
- 空 profile 不改变任何内容。
- 已接入的 cal_time / dt / out_step 能被读取。

改完 `run_config.py`（以及 `parameter_catalog.py`）后，本文件应全部通过。
"""

from __future__ import annotations

from pathlib import Path

from lhcae.mod.offshore.solver.run_config import (
    OffshoreRunProfile,
    apply_run_profile,
    read_run_profile,
)


def _write_config(path: Path, **fields) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{key} = {value}" for key, value in fields.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


_ORIGINAL_TEXT = "cal_time = 500d0\ndt = 0.02d0\nout_step = 0.5\n"


def _staged_and_original(tmp_path: Path):
    original = tmp_path / "original"
    staged = tmp_path / "staged"
    original.mkdir()
    staged.mkdir()
    (original / "config.dat").write_text(_ORIGINAL_TEXT, encoding="utf-8")
    (staged / "config.dat").write_text(_ORIGINAL_TEXT, encoding="utf-8")
    return original, staged


def test_original_config_not_modified(tmp_path: Path):
    original, staged = _staged_and_original(tmp_path)

    apply_run_profile(staged, OffshoreRunProfile(cal_time=1000.0))

    assert (original / "config.dat").read_text(encoding="utf-8") == _ORIGINAL_TEXT
    assert "cal_time = 1000d0" in (staged / "config.dat").read_text(encoding="utf-8")


def test_apply_empty_profile_changes_nothing(tmp_path: Path):
    original, staged = _staged_and_original(tmp_path)

    patch = apply_run_profile(staged, OffshoreRunProfile())

    assert patch.changed is False
    assert (staged / "config.dat").read_text(encoding="utf-8") == _ORIGINAL_TEXT


def test_read_existing_fields_parsed(tmp_path: Path):
    cfg = tmp_path / "config.dat"
    _write_config(cfg, cal_time="500d0", dt="0.02d0", out_step="0.5")

    profile = read_run_profile(cfg)

    assert profile.cal_time == 500.0
    assert profile.dt == 0.02
    assert profile.output_interval == 0.5


def test_read_parses_output_stride_and_detailed(tmp_path: Path):
    cfg = tmp_path / "config.dat"
    _write_config(
        cfg,
        cal_time="500d0",
        dt="0.02d0",
        out_step="0.5",
        out_stride="2",
        detailed_out="1",
    )

    profile = read_run_profile(cfg)

    assert profile.output_stride == 2
    assert profile.detailed_frame_output is True


def test_apply_writes_output_stride_and_detailed(tmp_path: Path):
    _original, staged = _staged_and_original(tmp_path)

    patch = apply_run_profile(
        staged,
        OffshoreRunProfile(output_stride=2, detailed_frame_output=True),
    )

    content = (staged / "config.dat").read_text(encoding="utf-8")
    assert "out_stride = 2" in content
    assert "detailed_out = 1" in content
    assert patch.changed is True
    assert patch.to_metadata()["profile"]["output_stride"] == 2
    assert patch.to_metadata()["profile"]["detailed_frame_output"] is True


def test_apply_records_warning_when_field_added(tmp_path: Path):
    _original, staged = _staged_and_original(tmp_path)

    patch = apply_run_profile(staged, OffshoreRunProfile(output_stride=2))

    # out_stride 在原 config.dat 里不存在，被追加写入时不应静默，要记录 warning。
    assert any("out_stride" in w for w in patch.warnings)
