"""可编辑海工输入参数文件目录。

旧海工界面包含大量领域参数对话框。LHCAE 集成后，求解器输入仍以解包后的
INPUT 目录为准，因此这里提供稳定的参数文件清单，供控制面板编辑，同时避免
把 GUI 细节硬编码进工程对象模型。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InputParameterFile:
    """海工任务面板中展示的一个可编辑 INPUT 文件。"""

    key: str
    label: str
    filename: str
    description: str = ""
    required: bool = False


@dataclass(frozen=True)
class LegacyParameterNode:
    """旧海工节点/对话框到 LHCAE 编辑入口的映射。"""

    group: str
    label: str
    old_class: str
    source: str
    fields: tuple[str, ...]
    status: str


CORE_PARAMETER_FILES: tuple[InputParameterFile, ...] = (
    InputParameterFile(
        "config",
        "总体/环境/计算控制",
        "config.dat",
        "质量、惯量、波浪/风/流、计算时长、时间步、输出间隔、MPI/线程等总控参数。",
        required=True,
    ),
    InputParameterFile(
        "environment",
        "海域环境",
        "Environment_in.dat",
        "水深、海水密度、重力、海床刚度/阻尼、海流剖面、规则波/JONSWAP 参数。",
        required=True,
    ),
    InputParameterFile(
        "mooring",
        "系泊系统",
        "Mooringline_in.dat",
        "系泊线数量、节点、截面类型、分段长度、锚点/导缆点、浮筒/重块等。",
        required=True,
    ),
    InputParameterFile(
        "riser",
        "立管/管缆系统",
        "risers_static.in",
        "立管全局控制、材料、几何、海工环境、节点、单元、载荷、边界、强制运动等。",
        required=True,
    ),
)

WAMIT_PARAMETER_FILES: tuple[InputParameterFile, ...] = (
    InputParameterFile("wamit_1", "WAMIT 几何/源强", "WAMIT_5S.1"),
    InputParameterFile("wamit_3", "WAMIT 激励力", "WAMIT_5S.3"),
    InputParameterFile("wamit_4", "WAMIT RAO/运动响应", "WAMIT_5S.4"),
    InputParameterFile("wamit_8", "WAMIT 二阶平均力", "WAMIT_5S.8"),
    InputParameterFile("wamit_9", "WAMIT QTF 二阶力", "WAMIT_5S.9"),
    InputParameterFile("wamit_hst", "WAMIT 静水刚度", "WAMIT_5S.hst"),
    InputParameterFile("wamit_rao", "WAMIT RAO 文本", "WAMIT_5S.RAO"),
    InputParameterFile("wamit_11d", "WAMIT 差频二阶力", "WAMIT_5S.11d"),
    InputParameterFile("wamit_11s", "WAMIT 和频二阶力", "WAMIT_5S.11s"),
)

PARAMETER_FILES: tuple[InputParameterFile, ...] = (
    *CORE_PARAMETER_FILES,
    *WAMIT_PARAMETER_FILES,
)

LEGACY_PARAMETER_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "总体/环境/计算控制",
        (
            "modelInfo: mass, rr, draftInit, KGInit, disp_init",
            "environmentInfo: waveType, waveHeading, wavePer, waveAmp, wavePhs, windLoad, currentLoad, depth, u_current, wind_type",
            "setupParameters: cal_time, dt, rampTime, t_trancate, sta_Type, out_step, drift/force/interpolation/MPI/thread parameters",
            "moorInfo: mooring/riser enable flags and riser counts",
            "addedstiff, lineardamping, quadraticdamping, currentdata, morisondata, windcoef, external force/moment",
        ),
    ),
    (
        "海域环境",
        (
            "水深、海水密度、重力加速度",
            "海土法向/切向刚度和阻尼比",
            "海流剖面深度-速度关系",
            "规则波 AIRY 或不规则波 JONSWAP 参数",
        ),
    ),
    (
        "系泊系统",
        (
            "监视步数间隔、收敛准则、初始分布状态",
            "系泊线数量、每根节点数量、输出节点",
            "成分截面参数、每根系泊线分段类型与长度",
            "底端/顶端初始位置、浮筒/重块参数",
        ),
    ),
    (
        "立管/管缆系统",
        (
            "波面网格、求解控制、输出控制、全局控制",
            "材料模型、几何模型、海工环境参数",
            "节点、张力、单元、外载、边界条件、强制运动",
            "浮力/重块、连接器、输出节点",
        ),
    ),
    (
        "浮体水动力频域参数",
        (
            "节点/单元参数",
            "绕射力幅值/相位、激励力幅值/相位",
            "平均二阶力、差频/和频二阶波浪力实部/虚部",
            "附加质量、辐射阻尼、其他阻尼、流载荷、风载荷",
        ),
    ),
    (
        "旧版其他参数节点",
        (
            "躺底段埋深、内部流体、节点约束、管缆浮筒",
            "节点外部载荷、张紧器、顶部强制运动",
            "多自由度浮球、海床接触指定",
        ),
    ),
)

LEGACY_PARAMETER_NODES: tuple[LegacyParameterNode, ...] = (
    LegacyParameterNode(
        "总体/环境/计算控制",
        "总体/环境/计算控制",
        "config.dat / OEComputeRuningDialog",
        "INPUT/config.dat",
        (
            "modelInfo: mass, rr, draftInit, KGInit, disp_init",
            "environmentInfo: waveType, waveHeading, wavePer, waveAmp, wavePhs, windLoad, currentLoad, depth, u_current, wind_type",
            "setupParameters: cal_time, dt, rampTime, t_trancate, sta_Type, out_step, drift/force/interpolation/MPI/thread parameters",
            "addedstiff, lineardamping, quadraticdamping",
        ),
        "已接入结构化表单/矩阵",
    ),
    LegacyParameterNode(
        "海域环境",
        "海域环境",
        "Environment_in.dat",
        "INPUT/Environment_in.dat",
        (
            "水深、海水密度、重力加速度",
            "海土法向/切向刚度、阻尼比",
            "海流剖面深度-速度关系",
            "规则波 AIRY / 不规则波 JONSWAP 参数",
        ),
        "已接入说明-数值表格",
    ),
    LegacyParameterNode(
        "系泊系统",
        "系泊系统",
        "Mooringline_in.dat",
        "INPUT/Mooringline_in.dat",
        (
            "监视步数间隔、收敛准则、初始分布状态",
            "系泊线数量、每根节点数量、输出节点",
            "成分截面参数、每根系泊线分段类型与长度",
            "锚点/导缆点、浮筒/重块参数",
        ),
        "已接入说明-数值表格",
    ),
    LegacyParameterNode(
        "立管/管缆系统",
        "立管/管缆系统",
        "risers_static.in / OENodeUnitParametNode / OEBindNode",
        "INPUT/risers_static.in",
        (
            "波面网格、求解控制、输出控制、全局控制",
            "材料、几何、海工环境、节点、张力、单元",
            "外载、边界条件、强制运动、浮力、连接器、输出节点",
        ),
        "已接入 Data For 分块表格",
    ),
    LegacyParameterNode(
        "浮体水动力频域参数",
        "节点/单元参数",
        "OENodeUnitParametNode",
        "WAMIT mesh data",
        ("节点编号/X/Y/Z", "单元编号/类型/节点1-4"),
        "待从 WAMIT/mesh 文件细化为专业表格",
    ),
    LegacyParameterNode(
        "浮体水动力频域参数",
        "绕射力幅值/相位",
        "OEDiffractionForceAmpNode / OEDiffractionForcePhaseNode",
        "INPUT/WAMIT_5S.3",
        ("浪向角", "周期 + 六自由度幅值/相位"),
        "已列入对照，待专业表格",
    ),
    LegacyParameterNode(
        "浮体水动力频域参数",
        "激励力幅值/相位",
        "OEExcitationForceAmpNode / OEExcitationForcePhaseNode",
        "INPUT/WAMIT_5S.3 / WAMIT_5S.4",
        ("浪向角", "周期 + 六自由度幅值/相位"),
        "已列入对照，待专业表格",
    ),
    LegacyParameterNode(
        "浮体水动力频域参数",
        "二阶波浪力/QTF",
        "OEAverageSecondForceNode / OEDiffFrequencySecondWave* / OESumFrequencySecondWave*",
        "INPUT/WAMIT_5S.8 / WAMIT_5S.9 / WAMIT_5S.11d / WAMIT_5S.11s",
        ("平均二阶力", "差频/和频二阶波浪力实部/虚部"),
        "已列入对照，待专业表格",
    ),
    LegacyParameterNode(
        "浮体水动力频域参数",
        "附加质量/辐射阻尼/其他阻尼",
        "OEAdditionalQualityParameterNode / OERadiationDampingParameterNode / OEOtherDampingParameterNode",
        "INPUT/WAMIT_5S.1 / WAMIT_5S.hst / config.dat damping blocks",
        ("周期-6x6 矩阵", "线性阻尼 6x6", "二次阻尼 6x6"),
        "部分接入 config.dat 阻尼矩阵",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "躺底段埋深",
        "OEDeepBurialNode",
        ".sopro legacy node / riser seabed settings",
        ("管缆选项", "躺底段埋深(m)"),
        "已列入对照，待工程节点持久化",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "内部流体设置",
        "OEInternalFluidNode",
        "risers_static.in ENVIRONMENT / legacy node",
        ("均匀流: 管缆、入口、密度、流速、入口压力、压降", "段塞流: 液/气密度、液/气长度、流速"),
        "已列入对照，待专业表格",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "节点约束",
        "OENodeConstraintsNode",
        "risers_static.in BONDARY",
        ("节点", "X/Y/Z/Rx/Ry/Rz 自由/固定"),
        "已接入立管分块表格",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "管缆浮筒设置",
        "OEFloatSettingNode",
        "Mooringline_in.dat / risers_static.in Buoyancy",
        ("管缆选项", "直径", "质量", "长度", "位置", "体积"),
        "已通过 INPUT 表格覆盖底层行",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "节点外部载荷",
        "OEExternalLoadNode",
        "risers_static.in Loads",
        ("节点", "Fx/Fy/Fz", "Mx/My/Mz"),
        "已接入立管分块表格",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "张紧器设置",
        "OETensionerSettingNode",
        "risers_static.in Linker / Linker Point",
        ("端点", "长度-力曲线", "显示放大系数"),
        "已接入立管分块表格，显示模型待补",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "顶部强制运动",
        "OEMotionSettingsNode",
        "risers_static.in Forced Motion",
        ("管缆选项", "X/Y/Z 幅值", "X/Y/Z 频率", "X/Y/Z 相位"),
        "已接入立管分块表格",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "多自由度浮球",
        "OESphereSettingsNode",
        ".sopro legacy node",
        ("球/圆柱质量、半径、长度", "X/Y/Z 阻尼", "中心坐标"),
        "已列入对照，待工程节点持久化",
    ),
    LegacyParameterNode(
        "旧版其他参数节点",
        "海床接触指定",
        "OESeabedSettingsNode",
        "Environment_in.dat / risers_static.in ENVIRONMENT",
        ("法向刚度", "轴向刚度/摩擦", "侧向刚度/摩擦"),
        "已通过环境/立管表格覆盖底层行",
    ),
)


__all__ = [
    "CORE_PARAMETER_FILES",
    "InputParameterFile",
    "LEGACY_PARAMETER_GROUPS",
    "LEGACY_PARAMETER_NODES",
    "LegacyParameterNode",
    "PARAMETER_FILES",
    "WAMIT_PARAMETER_FILES",
]
