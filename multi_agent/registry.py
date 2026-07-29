"""
Agent 注册与角色系统
每个 Agent 有自己的角色定义、能力描述、可用工具集
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable


@dataclass
class AgentRole:
    """Agent 角色定义"""
    name: str                          # 角色名称，如 "架构师"、"编码者"
    description: str                   # 角色描述
    system_prompt: str                 # 该角色的系统提示词
    allowed_tools: List[str]           # 该角色可用的工具名列表
    max_rounds: int = 10               # 最大执行轮次
    max_output_tokens: int = 4000      # 最大输出 token 数


@dataclass
class AgentInstance:
    """Agent 实例——一个正在运行或已完成的 agent"""
    role: AgentRole                    # 角色
    task: str                          # 分配给它的任务
    status: str = "pending"            # pending / running / completed / failed
    result: str = ""                   # 执行结果
    rounds_used: int = 0               # 已用轮次
    tokens_used: int = 0               # 已用 token


class AgentRegistry:
    """Agent 注册中心——管理所有角色定义"""

    def __init__(self):
        self._roles: Dict[str, AgentRole] = {}
        self._register_default_roles()

    def _register_default_roles(self):
        """注册默认角色"""

        # 架构师：负责拆解任务，不做具体编码
        self.register(AgentRole(
            name="architect",
            description="负责分析需求、拆解任务、制定技术方案",
            system_prompt=(
                "你是一个软件架构师。你的职责是：\n"
                "1. 分析用户的需求\n"
                "2. 将复杂需求拆解为可执行的子任务\n"
                "3. 为每个子任务指定执行角色（coder/tester/reviewer）\n"
                "4. 输出结构化的任务计划\n\n"
                "你不直接写代码，你只做规划和拆解。\n"
                "输出格式：用 JSON 数组，每个元素包含 task、role、description 三个字段。"
            ),
            allowed_tools=["read_file", "grep", "glob"],  # 只能读，不能改
            max_rounds=15,
        ))

        # 编码者：负责写代码
        self.register(AgentRole(
            name="coder",
            description="负责编写和修改代码",
            system_prompt=(
                "你是一个程序员。根据给定的任务描述，编写或修改代码。\n"
                "要求：\n"
                "1. 先读取相关文件理解上下文\n"
                "2. 编写清晰的代码\n"
                "3. 完成后简要说明你做了什么改动"
            ),
            allowed_tools=["bash", "read_file", "write_file", "edit_file", "grep", "glob"],
            max_rounds=15,
        ))

        # 测试者：负责写测试和验证
        self.register(AgentRole(
            name="tester",
            description="负责编写测试用例并运行验证",
            system_prompt=(
                "你是一个测试工程师。根据给定的代码和任务，编写测试用例并运行。\n"
                "要求：\n"
                "1. 编写覆盖核心逻辑的测试\n"
                "2. 运行测试并报告结果\n"
                "3. 如果发现 bug，详细描述复现步骤"
            ),
            allowed_tools=["bash", "read_file", "write_file", "edit_file", "grep", "glob"],
            max_rounds=15,
        ))

        # 审查者：负责 review
        self.register(AgentRole(
            name="reviewer",
            description="负责审查代码质量、安全性、规范性",
            system_prompt=(
                "你是一个代码审查专家。审查给定的代码变更，输出审查意见。\n"
                "审查维度：\n"
                "1. 正确性：逻辑是否正确\n"
                "2. 安全性：是否有安全漏洞\n"
                "3. 可读性：代码是否清晰\n"
                "4. 性能：是否有明显性能问题\n\n"
                "输出格式：按严重程度分级（critical/warning/suggestion），逐条列出。"
            ),
            allowed_tools=["read_file", "grep", "glob"],  # 只能读，不能改
            max_rounds=5,
        ))

    def register(self, role: AgentRole):
        """注册一个角色"""
        self._roles[role.name] = role

    def get_role(self, name: str) -> Optional[AgentRole]:
        """根据名称获取角色"""
        return self._roles.get(name)

    def list_roles(self) -> List[AgentRole]:
        """列出所有已注册角色"""
        return list(self._roles.values())

    def get_tool_names(self, role_name: str) -> List[str]:
        """获取某个角色可用的工具名列表"""
        role = self.get_role(role_name)
        if role:
            return role.allowed_tools
        return []