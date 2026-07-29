import math
from typing import List, Optional, Union

Number = Union[int, float]


def _is_valid_number(value) -> bool:
    """检查值是否为有效的数字类型（int 或 float，但不包括 bool）。

    在 Python 中，bool 是 int 的子类，因此 isinstance(True, int) 为 True。
    本函数显式排除 bool 类型，确保布尔值不会被当作数字处理。

    Args:
        value: 待检查的值。

    Returns:
        如果 value 是 int 或 float（且不是 bool），返回 True；否则返回 False。
    """
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def calculate_average(numbers: List[Number]) -> Optional[float]:
    """计算数字列表的平均值。

    对传入的数字列表计算算术平均值。如果列表为空，返回 None，
    因为空列表的平均值在数学上是未定义的。

    当列表中同时包含 float('inf') 和 float('-inf') 时，math.fsum 会
    抛出 ValueError。此时回退使用内置 sum() 函数计算，它能够正确处理
    该情况并返回 NaN（因为 inf + (-inf) 在数学上未定义）。

    Args:
        numbers: 包含数字（int 或 float）的列表。

    Returns:
        数字列表的平均值（float）；若列表为空则返回 None。

    Raises:
        TypeError: 如果列表中包含非数字类型的元素（包括 bool）。
    """
    if not numbers:
        return None

    # 使用 math.fsum 进行高精度求和，避免大数累加时的浮点精度损失
    numbers_float = []
    for i, num in enumerate(numbers):
        if not _is_valid_number(num):
            raise TypeError(
                f"列表索引 {i} 处的元素 '{num}' 类型为 {type(num).__name__}，"
                f"期望 int 或 float"
            )
        numbers_float.append(float(num))

    try:
        total = math.fsum(numbers_float)
    except ValueError:
        # math.fsum 在遇到 inf + (-inf) 时会抛出 ValueError，
        # 此时回退到内置 sum() 函数，它返回 NaN 表示未定义的数学结果
        total = sum(numbers_float)

    return total / len(numbers)


def _is_nan(value: Number) -> bool:
    """检查一个数字是否为 NaN。

    Args:
        value: 数字值（已确保是 int 或 float）。

    Returns:
        如果是 float 类型且值为 NaN，返回 True；否则返回 False。
    """
    return isinstance(value, float) and math.isnan(value)


def _validate_element(num, index: int) -> None:
    """验证元素是否为有效的数字类型，如果不是则抛出 TypeError。

    Args:
        num: 待检查的元素。
        index: 元素在列表中的索引，用于错误消息。

    Raises:
        TypeError: 如果元素不是有效的数字类型。
    """
    if not _is_valid_number(num):
        raise TypeError(
            f"列表索引 {index} 处的元素 '{num}' 类型为 {type(num).__name__}，"
            f"期望 int 或 float"
        )


def find_max(numbers: List[Number]) -> Optional[Number]:
    """找出数字列表中的最大值。

    遍历列表并返回最大的数值。如果列表为空，返回 None。
    注意：float('nan') 会被跳过，因为 NaN 与任何数值的比较结果都为 False，
    无法作为有效的最大值候选。

    如果输入列表中包含 float 类型的元素，返回的最大值将转换为 float，
    以确保类型一致性（避免混合 int/float 输入时返回 int 类型）。

    Args:
        numbers: 包含数字（int 或 float）的列表。

    Returns:
        列表中的最大值（int 或 float）；若列表为空则返回 None。

    Raises:
        TypeError: 如果列表中包含非数字类型的元素（包括 bool）。
    """
    if not numbers:
        return None

    max_val: Optional[Number] = None
    has_float: bool = False  # 标记列表中是否包含 float 类型元素

    for i, num in enumerate(numbers):
        _validate_element(num, i)

        # 记录是否遇到 float 类型（用于最后类型转换）
        if isinstance(num, float):
            has_float = True

        # 跳过 NaN，因为 NaN 与任何值的比较结果都为 False
        if _is_nan(num):
            continue

        # 第一个有效数字作为初始值，后续数字与之比较
        if max_val is None or num > max_val:
            max_val = num

    # 如果所有元素都是 NaN，返回第一个 NaN
    if max_val is None:
        return numbers[0]

    # 如果列表中有 float 类型元素，将结果转换为 float 以保证类型一致性
    if has_float and isinstance(max_val, int):
        return float(max_val)

    return max_val
