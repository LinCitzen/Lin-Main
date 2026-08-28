# B1 开发包：找出并接入动态输出频率参数

这个包不是完整平台源码，而是 B1 任务的最小可运行开发环境。组员拿到后可以直接跑测试、改代码、验证核心逻辑。

## 要解决的问题

动态 `.dat` 文件数量达到数千个。要减少源头输出规模，需要明确哪些参数控制动态输出频率，
并且能在 staged copy 上读、写这些参数。B1 要求：

- 从 `config.dat` 读取输出频率参数（`cal_time`、`dt`、`out_step`，加上新接入的
  `output_stride` 帧输出步长、`detailed_frame_output` 详细帧输出）。
- 把 `OffshoreRunProfile` 写回 staged copy 的 `config.dat`，保持 solver 可读格式。
- 不修改用户原始工程。
- 字段缺失时记录 warning，不静默乱写。

## 怎么开始

进入本目录后运行：

```powershell
python -m pytest
```

初始状态下，有三个测试是红的。红点就是 B1 要修的核心问题：

- `test_read_parses_output_stride_and_detailed` 失败 → 读不到新字段。
- `test_apply_writes_output_stride_and_detailed` 失败 → 不写回新字段。
- `test_apply_records_warning_when_field_added` 失败 → 新增字段不记 warning。

下面三个不变量测试应该通过：

- `test_original_config_not_modified` → 只改 staged copy。
- `test_apply_empty_profile_changes_nothing` → 空 profile 不改内容。
- `test_read_existing_fields_parsed` → 已接入字段读取正常。

## 开发同学主要改哪里

优先修改：

- `src/lhcae/mod/offshore/input/parameter_catalog.py`（`OUTPUT_FREQUENCY_FIELDS` 补两个字段）
- `src/lhcae/mod/offshore/solver/run_config.py`（写回新增字段时记录 warning）

一般不需要改：

- `tests/test_b1_output_frequency_params.py`

## 改完后应该达到什么效果

- 读取能拿到 `output_stride` / `detailed_frame_output`。
- 写回能让 staged 的 `config.dat` 出现 `out_stride = 2`、`detailed_out = 1`。
- 追加写入新字段时记录 warning，不静默。
- 原始 `config.dat` 不被修改。

## 目录说明

- `src/`：最小可运行源码，组员在这里开发。
- `tests/`：B1 专用测试。
- `docs/`：任务说明、开发说明、迁移说明。
- `reference-source/`：真实项目中相关文件的快照，只用于对照迁移。

## 合入真实项目时注意

真实项目的 `run_config.py` 已经处理 `cal_time` / `dt` / `out_step`（见
`reference-source/run_config.original.py`）。B1 新增的是 `OffshoreRunProfile`
抽象和 `out_stride` / `detailed_out` 两个新字段。B2 会在这个基础上加命名
profile。详见 `docs/06-迁移说明.md`。
