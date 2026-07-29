"""
任务分解器 v2 —— 基于 LLM 的智能任务分解

不再使用硬编码的关键词匹配，而是让 LLM 理解用户意图，
自动将复杂请求拆解为多个子任务，并分配角色、确定依赖关系。
"""

import json
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SubTask:
    task_id: str
    description: str
    role: str
    depends_on: List[str] = field(default_factory=list)
    status: str = "pending"
    result: Optional[str] = None


@dataclass
class TaskPlan:
    original_request: str
    subtasks: List[SubTask] = field(default_factory=list)

    def get_ready_tasks(self):
        """获取所有依赖已完成、自身待执行的任务"""
        done = {t.task_id for t in self.subtasks if t.status == "completed"}
        return [
            t for t in self.subtasks
            if t.status == "pending"
            and all(d in done for d in t.depends_on)
        ]

    def get_task_result(self, task_id: str):
        for t in self.subtasks:
            if t.task_id == task_id:
                return t.result
        return None

    def summary(self):
        lines = [f"原始请求: {self.original_request}", f"子任务数: {len(self.subtasks)}", ""]
        for t in self.subtasks:
            deps = f" (依赖: {', '.join(t.depends_on)})" if t.depends_on else ""
            lines.append(f"  [{t.status}] {t.task_id} ({t.role}){deps}: {t.description}")
        return "\n".join(lines)


# ── 给 LLM 的角色说明 ──────────────────────────────────

ROLE_DESCRIPTIONS = """
- architect: 架构师。负责分析代码结构、设计模块接口、规划技术方案。只能读取文件，不能修改。
- coder: 开发者。负责编写和修改代码、实现功能。拥有全部文件操作工具。
- tester: 测试者。负责编写测试用例、运行测试、验证功能正确性。拥有全部文件操作工具。
- reviewer: 审查者。负责代码审查、质量检查、提出改进建议。只能读取文件，不能修改。
"""

# ── 分解用的 Prompt ────────────────────────────────────

DECOMPOSE_PROMPT = """你是一个任务分解专家。你的工作是将用户的复杂请求拆解为多个子任务。

可用的 Agent 角色：
{role_desc}

请分析用户的请求，将其拆解为合理的子任务列表。每个子任务需要指定：
- task_id: 简短的英文标识符（如 analyze_code, implement_fix, run_tests, review_code）
- description: 任务的详细描述（中文），要包含足够的上下文信息，让该 Agent 能独立完成
- role: 分配给哪个角色（architect / coder / tester / reviewer）
- depends_on: 依赖哪些其他子任务的 task_id（数组，没有依赖则为空数组）

分解原则：
1. 如果需要修改代码，通常先让 architect 分析，再让 coder 修改
2. 修改完成后，安排 tester 验证
3. 最后安排 reviewer 审查
4. 不是所有请求都需要全部 4 个角色，根据实际需求灵活安排
5. 每个子任务的 description 要写清楚具体要做什么，不要过于简略
6. 依赖关系要合理，避免出现循环依赖

请严格以 JSON 格式返回，不要包含任何其他文字。格式如下：
{{
  "subtasks": [
    {{
      "task_id": "xxx",
      "description": "xxx",
      "role": "xxx",
      "depends_on": []
    }}
  ]
}}"""


class TaskDecomposer:
    def __init__(self):
        from corecoder.llm import LLM
        from corecoder.config import Config

        config = Config.from_env()
        self.llm = LLM(
            model=config.model,
            api_key=config.api_key,
            base_url=config.base_url,
        )

    def decompose(self, request: str) -> TaskPlan:
        """将用户请求分解为子任务计划"""
        print(f"\n{'='*60}")
        print(f"[Decomposer] 正在用 LLM 分析任务...")
        print(f"{'='*60}\n")

        # 构建 prompt
        prompt = DECOMPOSE_PROMPT.format(role_desc=ROLE_DESCRIPTIONS)
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"请分解以下任务：\n\n{request}"},
        ]

        # 调用 LLM（不用 tools，纯文本生成）
        response = self.llm.chat(messages, tools=[])

        # 解析 JSON 响应
        subtasks = self._parse_response(response.content)

        # 如果解析失败，回退到简单方案
        if subtasks is None:
            print("[Decomposer] LLM 返回格式异常，回退到单任务模式")
            subtasks = [
                SubTask(
                    task_id="direct_execution",
                    description=request,
                    role="coder",
                    depends_on=[],
                )
            ]

        plan = TaskPlan(original_request=request, subtasks=subtasks)

        print(f"\n{'='*60}")
        print(f"[Decomposer] 分解完成，共 {len(subtasks)} 个子任务：")
        for t in subtasks:
            deps = f" → 依赖: {t.depends_on}" if t.depends_on else ""
            print(f"  • {t.task_id} ({t.role}){deps}: {t.description[:60]}...")
        print(f"{'='*60}\n")

        return plan

    def _parse_response(self, content: str) -> Optional[List[SubTask]]:
        """从 LLM 返回中提取 JSON 并转为 SubTask 列表"""
        try:
            # 尝试直接解析
            data = json.loads(content)
        except json.JSONDecodeError:
            # 尝试从 markdown 代码块中提取 JSON
            try:
                # 找 ```json ... ``` 或 ``` ... ```
                start = content.find("```")
                if start != -1:
                    # 跳过 ```json 或 ```
                    first_newline = content.find("\n", start)
                    end = content.find("```", first_newline + 1)
                    if end != -1:
                        json_str = content[first_newline + 1 : end].strip()
                        data = json.loads(json_str)
                    else:
                        return None
                else:
                    return None
            except (json.JSONDecodeError, ValueError):
                return None

        # 校验基本结构
        if not isinstance(data, dict) or "subtasks" not in data:
            return None

        valid_roles = {"architect", "coder", "tester", "reviewer"}
        subtasks = []

        for item in data["subtasks"]:
            # 校验必填字段
            if not all(k in item for k in ("task_id", "description", "role")):
                continue
            # 校验角色合法性
            if item["role"] not in valid_roles:
                item["role"] = "coder"  # 兜底
            subtasks.append(
                SubTask(
                    task_id=item["task_id"],
                    description=item["description"],
                    role=item["role"],
                    depends_on=item.get("depends_on", []),
                )
            )

        return subtasks if subtasks else None