"""可编辑海工输入参数文件目录（B1 开发包最小版）。

镜像真实项目 `input/parameter_catalog.py` 中与 config.dat 输出频率相关的
那部分：`setupParameters: cal_time, dt, out_step, ...`。

B1 任务点：这里缺少 `out_stride`（帧输出步长）与 `detailed_out`（详细帧输出）
两个控制动态输出频率的字段。`run_config.py` 的读取/写回都按这份 catalog
迭代，因此补上这两个字段就等于“接入”输出频率参数。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OutputFrequencyField:
    """config.dat 中一个与动态输出频率相关的字段。

    key:          config.dat 中的字段名。
    profile_attr: OffshoreRunProfile 上的属性名。
    kind:         float / int / bool。
    """

    key: str
    profile_attr: str
    label: str
    kind: str


# B1：控制动态输出频率的字段清单。
# 字段名是建议占位，组员需要结合真实 solver 输入文件确认；
# 不要只根据字段名猜测，必须通过小算例验证。
OUTPUT_FREQUENCY_FIELDS: tuple[OutputFrequencyField, ...] = (
    OutputFrequencyField("cal_time", "cal_time", "总计算时间", "float"),
    OutputFrequencyField("dt", "dt", "时间步长", "float"),
    OutputFrequencyField("out_step", "output_interval", "输出间隔", "float"),
)
