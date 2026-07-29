"""测试 buggy.py 修复后的功能。

测试覆盖：
1. 正常功能测试（整数、浮点数、混合）
2. 边界情况测试（空列表、单个元素、负数、全相等）
3. Bug 回归测试（布尔值被错误接受 — 应抛出 TypeError）
4. 类型错误测试（字符串、None、列表等非法类型应抛出 TypeError）
5. NaN 处理回归测试（find_max 中 NaN 比较特性导致的最大值查找失败）
6. 扩展边界测试（inf、-inf、复数、Decimal、Fraction、int 子类等）
7. 大量 NaN 组合场景测试
"""
import math
import decimal
import fractions
import pytest
from typing import Any
from buggy import calculate_average, find_max, _is_valid_number


# ============================================================
# _is_valid_number 辅助函数测试
# ============================================================

class TestIsValidNumber:
    """测试 _is_valid_number 辅助函数。"""

    def test_int_is_valid(self):
        assert _is_valid_number(42) is True

    def test_float_is_valid(self):
        assert _is_valid_number(3.14) is True

    def test_negative_int_is_valid(self):
        assert _is_valid_number(-5) is True

    def test_zero_is_valid(self):
        assert _is_valid_number(0) is True

    def test_bool_is_invalid(self):
        """回归测试：布尔值不应被视为有效数字。"""
        assert _is_valid_number(True) is False
        assert _is_valid_number(False) is False

    def test_string_is_invalid(self):
        assert _is_valid_number("hello") is False

    def test_none_is_invalid(self):
        assert _is_valid_number(None) is False

    def test_list_is_invalid(self):
        assert _is_valid_number([1, 2, 3]) is False

    def test_nan_is_valid(self):
        """float('nan') 仍然是 float 类型，应被视为有效数字。"""
        assert _is_valid_number(float('nan')) is True

    def test_inf_is_valid(self):
        assert _is_valid_number(float('inf')) is True


# ============================================================
# calculate_average 功能测试
# ============================================================

class TestCalculateAverage:
    """测试 calculate_average 函数的正常功能。"""

    def test_positive_ints(self):
        assert calculate_average([1, 2, 3, 4, 5]) == 3.0

    def test_floats(self):
        result = calculate_average([1.5, 2.5, 3.5])
        assert abs(result - 2.5) < 1e-10

    def test_mixed_numbers(self):
        result = calculate_average([1, 2.5, 3])
        assert abs(result - 2.1666666666666665) < 1e-10

    def test_negative_numbers(self):
        assert calculate_average([-1, -2, -3]) == -2.0

    def test_single_element(self):
        assert calculate_average([42]) == 42.0

    def test_large_numbers(self):
        assert calculate_average([1_000_000, 2_000_000]) == 1_500_000.0

    def test_zero_values(self):
        assert calculate_average([0, 0, 0]) == 0.0


# ============================================================
# calculate_average 边界情况测试
# ============================================================

class TestCalculateAverageEdgeCases:
    """测试 calculate_average 的边界情况。"""

    def test_empty_list_returns_none(self):
        assert calculate_average([]) is None


# ============================================================
# calculate_average 异常测试（包括 Bug 1 回归测试）
# ============================================================

class TestCalculateAverageExceptions:
    """测试 calculate_average 的异常处理。"""

    def test_bool_raises_typeerror(self):
        """回归测试：布尔值应抛出 TypeError，而不是被静默接受。"""
        with pytest.raises(TypeError, match="期望 int 或 float"):
            calculate_average([1, 2, True])

    def test_false_raises_typeerror(self):
        with pytest.raises(TypeError, match="期望 int 或 float"):
            calculate_average([1, 2, False])

    def test_all_bools_raises_typeerror(self):
        with pytest.raises(TypeError):
            calculate_average([True, False, True])

    def test_mixed_bool_and_number_raises_typeerror(self):
        with pytest.raises(TypeError):
            calculate_average([10, True, 20])

    def test_string_raises_typeerror(self):
        with pytest.raises(TypeError, match="期望 int 或 float"):
            calculate_average([1, "hello", 3])

    def test_none_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            calculate_average([1, None, 3])

    def test_list_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            calculate_average([1, [2], 3])

    def test_dict_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            calculate_average([{"a": 1}])


# ============================================================
# find_max 功能测试
# ============================================================

class TestFindMax:
    """测试 find_max 函数的正常功能。"""

    def test_positive_ints(self):
        assert find_max([1, 5, 3, 9, 2]) == 9

    def test_floats(self):
        assert find_max([1.1, 3.3, 2.2]) == 3.3

    def test_mixed_numbers(self):
        assert find_max([1, 5.5, 3]) == 5.5

    def test_negative_numbers(self):
        assert find_max([-10, -3, -7]) == -3

    def test_single_element(self):
        assert find_max([42]) == 42

    def test_all_equal(self):
        assert find_max([5, 5, 5]) == 5

    def test_max_at_start(self):
        assert find_max([100, 1, 2, 3]) == 100

    def test_max_at_end(self):
        assert find_max([1, 2, 3, 100]) == 100

    def test_large_numbers(self):
        assert find_max([1_000_000, 999_999, 2_000_000]) == 2_000_000

    def test_zero_values(self):
        assert find_max([0, -1, -2]) == 0


# ============================================================
# find_max 边界情况测试
# ============================================================

class TestFindMaxEdgeCases:
    """测试 find_max 的边界情况。"""

    def test_empty_list_returns_none(self):
        assert find_max([]) is None

    def test_nan_first_element(self):
        """回归测试：首元素为 NaN 时，应正确找到后续的最大值。"""
        assert find_max([float('nan'), 3, 5, 2]) == 5

    def test_nan_middle_element(self):
        """回归测试：中间元素为 NaN 时，应跳过 NaN 找到正确最大值。"""
        assert find_max([1, float('nan'), 3, 2]) == 3

    def test_nan_last_element(self):
        """回归测试：末尾元素为 NaN 时，应正确找到之前元素的最大值。"""
        assert find_max([4, 3, 2, float('nan')]) == 4

    def test_all_nan(self):
        """所有元素都是 NaN，返回的应为 NaN（或任意 NaN）。"""
        result = find_max([float('nan'), float('nan')])
        assert isinstance(result, float) and math.isnan(result)

    def test_nan_single_element(self):
        """只有一个元素且为 NaN。"""
        result = find_max([float('nan')])
        assert isinstance(result, float) and math.isnan(result)

    def test_nan_negative_numbers(self):
        """NaN 与负数混合。"""
        assert find_max([float('nan'), -5, -1, -10]) == -1

    def test_nan_all_positive(self):
        """NaN 与正数混合。"""
        assert find_max([10, float('nan'), 20, float('nan'), 15]) == 20


# ============================================================
# find_max 异常测试（包括 Bug 1 回归测试）
# ============================================================

class TestFindMaxExceptions:
    """测试 find_max 的异常处理。"""

    def test_bool_raises_typeerror(self):
        """回归测试：布尔值应抛出 TypeError，而不是被静默接受。"""
        with pytest.raises(TypeError, match="期望 int 或 float"):
            find_max([1, 2, True])

    def test_false_raises_typeerror(self):
        with pytest.raises(TypeError, match="期望 int 或 float"):
            find_max([1, 2, False])

    def test_bool_as_first_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            find_max([True, 2, 3])

    def test_all_bools_raises_typeerror(self):
        with pytest.raises(TypeError):
            find_max([True, False, True])

    def test_string_raises_typeerror(self):
        with pytest.raises(TypeError, match="期望 int 或 float"):
            find_max([1, "hello", 3])

    def test_none_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            find_max([1, None, 3])

    def test_list_element_raises_typeerror(self):
        with pytest.raises(TypeError):
            find_max([1, [2], 3])


# ============================================================
# 集成测试：确保修复没有破坏原有逻辑
# ============================================================

class TestIntegration:
    """综合场景测试。"""

    def test_large_list(self):
        nums = list(range(-1000, 1001))
        assert calculate_average(nums) == 0.0
        assert find_max(nums) == 1000

    def test_float_precision(self):
        nums = [0.1, 0.2, 0.3]
        # 平均值应为 0.2
        result = calculate_average(nums)
        assert abs(result - 0.2) < 1e-10
        assert find_max(nums) == 0.3

    def test_all_same_type(self):
        nums = [3.14, 2.71, 1.41]
        result = calculate_average(nums)
        assert abs(result - 2.42) < 1e-10  # (3.14+2.71+1.41)/3 ≈ 2.42
        assert find_max(nums) == 3.14

    def test_negative_and_positive(self):
        nums = [-5, 0, 5, -10, 10]
        assert calculate_average(nums) == 0.0
        assert find_max(nums) == 10


# ============================================================
# 扩展边界测试：_is_valid_number 更多类型
# ============================================================

class TestIsValidNumberExtended:
    """测试 _is_valid_number 对更多类型的判断。"""

    def test_complex_is_invalid(self):
        assert _is_valid_number(1+2j) is False

    def test_decimal_is_invalid(self):
        assert _is_valid_number(decimal.Decimal('3.14')) is False

    def test_fraction_is_invalid(self):
        assert _is_valid_number(fractions.Fraction(1, 3)) is False

    def test_bytes_is_invalid(self):
        assert _is_valid_number(b'123') is False

    def test_bytearray_is_invalid(self):
        assert _is_valid_number(bytearray(b'123')) is False

    def test_int_subclass_is_valid(self):
        """int 的子类（非 bool）应被视为有效数字。"""
        class MyInt(int):
            pass
        assert _is_valid_number(MyInt(42)) is True

    def test_float_subclass_is_valid(self):
        """float 的子类应被视为有效数字。"""
        class MyFloat(float):
            pass
        assert _is_valid_number(MyFloat(3.14)) is True

    def test_nan_is_float_and_valid(self):
        """NaN 虽特殊，但仍是 float 类型，应被视为有效数字。"""
        assert _is_valid_number(float('nan')) is True
        assert isinstance(float('nan'), float) is True

    def test_inf_is_valid(self):
        assert _is_valid_number(float('inf')) is True
        assert _is_valid_number(float('-inf')) is True


# ============================================================
# 扩展边界测试：calculate_average 特殊浮点值
# ============================================================

class TestCalculateAverageSpecialFloats:
    """测试 calculate_average 处理特殊浮点值。"""

    def test_inf_average(self):
        result = calculate_average([1.0, float('inf'), 2.0])
        assert result == float('inf')

    def test_neg_inf_average(self):
        result = calculate_average([1.0, float('-inf'), 2.0])
        assert result == float('-inf')

    def test_inf_neg_inf_mixed(self):
        """inf + (-inf) 在数学上未定义，应返回 NaN。
        
        math.fsum 遇到 inf + (-inf) 时会抛出 ValueError，
        函数内部已处理该异常，回退到 sum() 返回 NaN。
        """
        result = calculate_average([float('inf'), float('-inf')])
        assert math.isnan(result)

    def test_nan_in_list(self):
        """NaN 是合法的 float，calculate_average 应传播 NaN。"""
        result = calculate_average([1.0, float('nan'), 3.0])
        assert math.isnan(result)

    def test_all_nan_average(self):
        result = calculate_average([float('nan'), float('nan')])
        assert math.isnan(result)

    def test_inf_and_numbers(self):
        result = calculate_average([float('inf'), 5, 10])
        assert result == float('inf')

    def test_neg_inf_and_numbers(self):
        result = calculate_average([float('-inf'), 5, 10])
        assert result == float('-inf')

    def test_precision_many_decimals(self):
        """测试高精度浮点数的平均值计算。"""
        nums = [0.1111111111111111, 0.2222222222222222, 0.3333333333333333]
        result = calculate_average(nums)
        expected = 0.2222222222222222
        assert abs(result - expected) < 1e-15

    def test_very_large_list(self):
        """测试大列表的平均值。"""
        n = 10_000
        nums = list(range(1, n + 1))
        result = calculate_average(nums)
        expected = (n + 1) / 2.0
        assert abs(result - expected) < 1e-6

    def test_negative_zero(self):
        """测试 -0.0 的处理。"""
        result = calculate_average([-0.0, 0.0])
        assert result == 0.0
        # -0.0 应该等于 0.0
        assert result == -0.0 or result == 0.0

    def test_alternating_signs(self):
        """正负交替的列表。"""
        result = calculate_average([-1, 2, -3, 4, -5])
        assert abs(result - (-0.6)) < 1e-10


# ============================================================
# 扩展边界测试：find_max 特殊浮点值
# ============================================================

class TestFindMaxSpecialFloats:
    """测试 find_max 处理特殊浮点值（inf、-inf、NaN 组合）。"""

    def test_inf_is_max(self):
        assert find_max([1, float('inf'), 2]) == float('inf')

    def test_neg_inf_is_not_max(self):
        assert find_max([1, float('-inf'), 2]) == 2

    def test_inf_and_nan(self):
        assert find_max([float('nan'), float('inf')]) == float('inf')

    def test_nan_and_inf(self):
        assert find_max([float('inf'), float('nan')]) == float('inf')

    def test_nan_neg_inf(self):
        """NaN 和 -inf，应返回 -inf（因为 NaN 被跳过）。"""
        assert find_max([float('nan'), float('-inf')]) == float('-inf')

    def test_neg_inf_nan(self):
        assert find_max([float('-inf'), float('nan')]) == float('-inf')

    def test_inf_neg_inf_nan(self):
        assert find_max([float('inf'), float('-inf'), float('nan')]) == float('inf')

    def test_nan_inf_nan(self):
        assert find_max([float('nan'), float('inf'), float('nan')]) == float('inf')

    def test_nan_nan_nan(self):
        """全部为 NaN，应返回第一个 NaN。"""
        nans = [float('nan'), float('nan'), float('nan')]
        result = find_max(nans)
        assert math.isnan(result)
        # 由于 float('nan') 每次创建一个新对象，无法用 is 判断
        # 但应返回第一个元素
        assert result is nans[0]

    def test_nan_after_max_value(self):
        """最大值之后出现 NaN，不应影响结果。"""
        assert find_max([1, 5, 3, float('nan')]) == 5

    def test_nan_before_and_after_max(self):
        """最大值前后都有 NaN。"""
        assert find_max([float('nan'), 10, float('nan'), 20, float('nan')]) == 20

    def test_multiple_nans_interspersed(self):
        """多个 NaN 交替出现。"""
        assert find_max([float('nan'), 5, float('nan'), 3, float('nan'), 8, float('nan')]) == 8

    def test_all_nan_except_one(self):
        """只有一个有效数字，其余全是 NaN。"""
        assert find_max([float('nan'), float('nan'), 42, float('nan')]) == 42

    def test_one_nan_except_all_valid(self):
        """只有一个 NaN，其余都是有效数字。"""
        assert find_max([10, 20, float('nan'), 30, 15]) == 30

    def test_negative_zero_vs_zero(self):
        """-0.0 和 0.0 在比较中视为相等。"""
        result = find_max([-0.0, 0.0])
        # 两个值相等，返回哪个都可以
        assert result == 0.0

    def test_duplicate_max_with_nan(self):
        """最大值重复出现，中间穿插 NaN。"""
        assert find_max([5, float('nan'), 5, float('nan'), 5]) == 5

    def test_all_same_negative_numbers(self):
        """所有数字相同且为负数。"""
        assert find_max([-7, -7, -7]) == -7

    def test_descending_order(self):
        """降序排列。"""
        assert find_max([100, 90, 80, 70]) == 100

    def test_ascending_order(self):
        """升序排列。"""
        assert find_max([10, 20, 30, 40]) == 40


# ============================================================
# 扩展异常测试：更复杂的非法输入
# ============================================================

class TestExtendedExceptions:
    """测试更复杂的异常场景。"""

    def test_calculate_average_with_nested_list(self):
        """嵌套列表元素。"""
        with pytest.raises(TypeError):
            calculate_average([[1, 2], 3])

    def test_find_max_with_nested_list(self):
        with pytest.raises(TypeError):
            find_max([[1, 2], 3])

    def test_calculate_average_with_tuple_element(self):
        """元组元素。"""
        with pytest.raises(TypeError):
            calculate_average([1, (2,), 3])

    def test_find_max_with_tuple_element(self):
        with pytest.raises(TypeError):
            find_max([1, (2,), 3])

    def test_calculate_average_with_set_element(self):
        with pytest.raises(TypeError):
            calculate_average([1, {2}, 3])

    def test_find_max_with_set_element(self):
        with pytest.raises(TypeError):
            find_max([1, {2}, 3])

    def test_calculate_average_empty_list_no_error(self):
        """空列表不应抛出异常，应返回 None。"""
        assert calculate_average([]) is None

    def test_find_max_empty_list_no_error(self):
        assert find_max([]) is None

    def test_calculate_average_type_error_message_contains_index(self):
        """验证错误消息包含出问题的索引。"""
        with pytest.raises(TypeError) as excinfo:
            calculate_average([1, 2, "bad", 4])
        assert "索引 2" in str(excinfo.value)

    def test_find_max_type_error_message_contains_index(self):
        with pytest.raises(TypeError) as excinfo:
            find_max([1, 2, "bad", 4])
        assert "索引 2" in str(excinfo.value)

    def test_calculate_average_bool_at_start(self):
        """布尔值在列表开头。"""
        with pytest.raises(TypeError):
            calculate_average([True, 2, 3])

    def test_calculate_average_bool_at_end(self):
        """布尔值在列表末尾。"""
        with pytest.raises(TypeError):
            calculate_average([1, 2, False])

    def test_find_max_bool_at_start(self):
        with pytest.raises(TypeError):
            find_max([True, 2, 3])

    def test_find_max_bool_at_end(self):
        with pytest.raises(TypeError):
            find_max([1, 2, False])


# ============================================================
# 扩展集成测试
# ============================================================

class TestExtendedIntegration:
    """更复杂的综合场景测试。"""

    def test_inf_and_finite_mixed(self):
        """无穷大与有限数混合的列表。
        
        当列表中同时存在 inf 和 -inf 时，inf + (-inf) 在数学上未定义，
        因此平均值应为 NaN。最大值仍为 inf。
        """
        nums = [1, 2, float('inf'), 3, float('-inf')]
        assert find_max(nums) == float('inf')
        result = calculate_average(nums)
        # inf + (-inf) = NaN，因此平均值应为 NaN
        assert math.isnan(result)

    def test_large_random_data(self):
        """大量随机数据测试，确保没有隐藏 bug。"""
        import random
        random.seed(42)
        nums = [random.randint(-10000, 10000) for _ in range(5000)]
        expected_max = max(nums)
        expected_avg = sum(nums) / len(nums)
        assert find_max(nums) == expected_max
        result = calculate_average(nums)
        assert abs(result - expected_avg) < 1e-6

    def test_float_precision_accumulation(self):
        """测试 math.fsum 的高精度求和优势。"""
        # 经典浮点精度问题：0.1 + 0.2 != 0.3
        # 但 math.fsum([0.1, 0.2]) / 2 应该接近 0.15
        nums = [0.1, 0.2]
        result = calculate_average(nums)
        assert abs(result - 0.15) < 1e-16

    def test_mixed_int_float_nan_inf(self):
        """混合整数、浮点数、NaN、inf 的综合场景。"""
        nums = [1, 2.5, float('nan'), float('inf'), -5]
        assert find_max(nums) == float('inf')
        # calculate_average 会传播 NaN 或 inf
        result = calculate_average(nums)
        assert math.isnan(result) or result == float('inf')

    def test_no_mutation_of_input(self):
        """测试函数不会修改输入列表。"""
        nums = [3, 1, 4, 1, 5]
        nums_copy = nums.copy()
        find_max(nums)
        assert nums == nums_copy
        calculate_average(nums)
        assert nums == nums_copy

    def test_find_max_preserves_type(self):
        """find_max 应保持原始类型（int 返回 int，float 返回 float）。"""
        assert isinstance(find_max([1, 2, 3]), int)
        assert isinstance(find_max([1.0, 2.0, 3.0]), float)
        assert isinstance(find_max([1, 2.0, 3]), float)


# ============================================================
# 极端边界测试：calculate_average 和 find_max 的更多边界输入
# ============================================================

class TestCalculateAverageExtremeBoundaries:
    """测试 calculate_average 的极端边界情况。"""

    def test_all_negative_floats(self):
        """全部为负浮点数。"""
        result = calculate_average([-1.5, -2.5, -3.5])
        assert abs(result - (-2.5)) < 1e-10

    def test_duplicate_values(self):
        """所有值相同。"""
        result = calculate_average([7, 7, 7, 7])
        assert result == 7.0

    def test_very_small_numbers(self):
        """极小的正数（接近 0）。"""
        result = calculate_average([1e-310, 2e-310])
        assert result > 0

    def test_very_large_numbers(self):
        """极大的正数。"""
        result = calculate_average([1e308, 1e308])
        assert result == float('inf') or abs(result - 1e308) < 1e300

    def test_mixed_large_numbers_cancelling(self):
        """正负大数相消。"""
        result = calculate_average([1e200, -1e200, 0])
        assert abs(result) < 1e-10

    def test_single_nan(self):
        """列表中只含一个 NaN。"""
        result = calculate_average([float('nan')])
        assert math.isnan(result)

    def test_two_infs(self):
        """两个正无穷。"""
        result = calculate_average([float('inf'), float('inf')])
        assert result == float('inf')

    def test_two_neg_infs(self):
        """两个负无穷。"""
        result = calculate_average([float('-inf'), float('-inf')])
        assert result == float('-inf')

    def test_mixed_inf_pairs(self):
        """多个正负无穷混合，导致 inf + (-inf) = NaN。"""
        result = calculate_average([float('inf'), float('inf'), float('-inf')])
        assert math.isnan(result)

    def test_mixed_nan_inf(self):
        """NaN 与 inf 混合。"""
        result = calculate_average([float('nan'), float('inf')])
        assert math.isnan(result)

    def test_alternating_signs_large(self):
        """正负交替的大数。"""
        result = calculate_average([1e100, -1e100, 2e100, -2e100, 5])
        assert abs(result - 1.0) < 1e-10  # 只有 5 是非零项，平均为 5/5=1

    def test_int_and_float_mixed_average(self):
        """int 和 float 混合计算平均值，结果应为 float。"""
        result = calculate_average([1, 2, 3])
        assert isinstance(result, float)
        assert result == 2.0

    def test_subnormal_numbers(self):
        """非规格化浮点数（极小的正数）。"""
        result = calculate_average([1e-320, 1e-320])
        assert result > 0

    def test_negative_zero_preserved(self):
        """-0.0 参与计算。"""
        result = calculate_average([-0.0, 0.0, 0.0])
        assert result == 0.0

    def test_all_negative_ints_large(self):
        """全部为负整数，较大的绝对值。"""
        result = calculate_average([-1000000, -2000000, -3000000])
        assert result == -2000000.0


class TestFindMaxExtremeBoundaries:
    """测试 find_max 的极端边界情况。"""

    def test_all_negative_floats(self):
        """全部为负浮点数。"""
        assert find_max([-1.5, -2.5, -0.5]) == -0.5

    def test_mixed_int_float_max_is_float(self):
        """混合 int/float，最大值是 float。"""
        result = find_max([1, 2, 3.5])
        assert result == 3.5
        assert isinstance(result, float)

    def test_mixed_int_float_max_is_int_with_floats_present(self):
        """混合 int/float，最大值是 int，但列表中有 float，应返回 float 类型。"""
        result = find_max([1.5, 2, 3])
        assert result == 3.0
        assert isinstance(result, float)

    def test_all_same_negative_floats(self):
        """全部相同负浮点数。"""
        assert find_max([-7.5, -7.5, -7.5]) == -7.5

    def test_single_negative_float(self):
        """单个负浮点数。"""
        assert find_max([-42.5]) == -42.5

    def test_single_large_int(self):
        """单个大整数。"""
        assert find_max([999999999999999]) == 999999999999999

    def test_very_small_float(self):
        """极小的浮点数。"""
        result = find_max([1e-310, -1e-310])
        assert result == 1e-310

    def test_very_large_float(self):
        """极大的浮点数。"""
        result = find_max([1e308, -1e308])
        assert result == 1e308

    def test_inf_only_list(self):
        """列表只含 inf。"""
        assert find_max([float('inf'), float('inf')]) == float('inf')

    def test_neg_inf_only_list(self):
        """列表只含 -inf。"""
        assert find_max([float('-inf'), float('-inf')]) == float('-inf')

    def test_inf_and_neg_inf(self):
        """inf 和 -inf 同时存在，inf 应为最大值。"""
        assert find_max([float('-inf'), float('inf')]) == float('inf')
        assert find_max([float('inf'), float('-inf')]) == float('inf')

    def test_max_is_first_element_float(self):
        """最大值在开头（浮点数）。"""
        assert find_max([100.5, 10, 20, 30]) == 100.5

    def test_max_is_last_element_float(self):
        """最大值在末尾（浮点数）。"""
        assert find_max([10, 20, 30, 100.5]) == 100.5

    def test_duplicate_max_values(self):
        """重复的最大值。"""
        assert find_max([5, 5, 5]) == 5
        assert find_max([5.0, 5, 5.0]) == 5.0

    def test_negative_zero_and_zero(self):
        """-0.0 和 0.0 的边界情况。"""
        result1 = find_max([-0.0, 0.0])
        result2 = find_max([0.0, -0.0])
        # 两者在数值上相等
        assert result1 == 0.0
        assert result2 == 0.0

    def test_mixed_types_pure_ints(self):
        """纯 int 列表应返回 int 类型。"""
        assert isinstance(find_max([1, 2, 3, 4, 5]), int)

    def test_mixed_types_with_float(self):
        """含 float 的列表应返回 float 类型。"""
        assert isinstance(find_max([1, 2, 3.0, 4]), float)
        assert isinstance(find_max([1.0, 2, 3, 4]), float)
        assert isinstance(find_max([1, 2, 3, 4.0]), float)

    def test_nan_and_all_negative(self):
        """NaN 与全负数混合。"""
        assert find_max([float('nan'), -10, -5, -1]) == -1

    def test_all_nan_return_first(self):
        """全部为 NaN，应返回列表中的第一个 NaN 元素。"""
        nan1 = float('nan')
        nan2 = float('nan')
        nans = [nan1, nan2]
        result = find_max(nans)
        assert math.isnan(result)
        assert result is nan1  # 应返回第一个 NaN

    def test_single_negative_int(self):
        """单个负整数。"""
        assert find_max([-42]) == -42
        assert isinstance(find_max([-42]), int)

    def test_max_is_float_in_mixed_list(self):
        """混合列表，最大值为 float。"""
        assert find_max([10, 20, 30.5, 40]) == 40
        # 实际上 40 > 30.5，所以最大值是 40 (int)，但由于有 float 元素，返回 40.0
        result = find_max([10, 20, 30.5, 40])
        assert result == 40.0
        assert isinstance(result, float)

    def test_only_one_valid_among_nan(self):
        """多个 NaN 中只有一个有效值。"""
        assert find_max([float('nan'), float('nan'), -100, float('nan')]) == -100

    def test_nan_at_start_with_float_max(self):
        """以 NaN 开头，最大值为浮点数。"""
        result = find_max([float('nan'), 10.5, 5.5])
        assert result == 10.5


# ============================================================
# 更多异常输入测试
# ============================================================

class TestMoreExceptions:
    """测试更多异常输入场景。"""

    def test_calculate_average_with_zero_length_after_validation(self):
        """正常情况下空列表已在前面测试，这里验证行为一致。"""
        assert calculate_average([]) is None

    def test_find_max_with_none_directly(self):
        """直接传入 None（不是列表元素）。"""
        with pytest.raises(TypeError):
            find_max(None)  # type: ignore

    def test_calculate_average_with_none_directly(self):
        """直接传入 None（不是列表元素）。"""
        with pytest.raises(TypeError):
            calculate_average(None)  # type: ignore

    def test_calculate_average_with_string_directly(self):
        """直接传入字符串。"""
        with pytest.raises(TypeError):
            calculate_average("hello")  # type: ignore

    def test_find_max_with_string_directly(self):
        """直接传入字符串。"""
        with pytest.raises(TypeError):
            find_max("hello")  # type: ignore

    def test_find_max_with_float_nan_as_only_valid(self):
        """所有元素除 NaN 外无有效值，但列表非空。"""
        result = find_max([float('nan'), float('nan')])
        assert math.isnan(result)


# ============================================================
# 综合回归测试：确保所有修复没有引入新问题
# ============================================================

class TestRegressionBoundaries:
    """综合回归测试，确保边界没有回归问题。"""

    def test_inf_neg_inf_and_nan_combined_avg(self):
        """inf、-inf 和 NaN 三者混合。"""
        result = calculate_average([float('inf'), float('-inf'), float('nan')])
        assert math.isnan(result)

    def test_inf_neg_inf_and_nan_combined_max(self):
        """inf、-inf 和 NaN 三者混合的最大值。"""
        assert find_max([float('inf'), float('-inf'), float('nan')]) == float('inf')

    def test_float_type_preserved_with_nan(self):
        """含 NaN 的 float 列表，find_max 返回 float 类型。"""
        result = find_max([float('nan'), 3.0, 5.0])
        assert isinstance(result, float)

    def test_int_type_preserved_no_nan(self):
        """不含 NaN 的纯 int 列表，find_max 返回 int 类型。"""
        result = find_max([1, 2, 3])
        assert isinstance(result, int)

    def test_average_of_precise_fractions(self):
        """精确分数的平均值。"""
        # 1/3 + 1/3 + 1/3 = 1, 平均 = 1/3
        nums = [1/3, 1/3, 1/3]
        result = calculate_average(nums)
        assert abs(result - 1/3) < 1e-16

    def test_find_max_with_subclass_int(self):
        """int 子类作为输入。"""
        class MyInt(int):
            pass
        result = find_max([MyInt(1), MyInt(5), MyInt(3)])
        assert result == 5
        # 类型可能是 MyInt 或 int，只要能比较相等即可

    def test_alternating_inf_and_finite(self):
        """正负无穷与有限数交替出现。"""
        nums = [float('inf'), 1, float('-inf'), 2, float('inf'), 3]
        assert find_max(nums) == float('inf')

    def test_very_large_list_negative(self):
        """大量负数组成的列表。"""
        nums = [-i for i in range(1, 10001)]
        assert find_max(nums) == -1
        # 平均值应为 -(10001)/2 ≈ -5000.5
        result = calculate_average(nums)
        expected = -5000.5
        assert abs(result - expected) < 1e-6
