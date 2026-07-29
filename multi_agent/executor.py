"""
Agent 执行器
将子任务交给真正的 LLM 执行，每个角色用自己的系统提示词和工具集
"""

import os
from typing import List, Optional

from .registry import AgentRole
from .decomposer import SubTask, TaskPlan


# class AgentExecutor:
#     """Agent 执行器——调用 LLM 完成子任务"""

#     def __init__(self):
#         """初始化 LLM 客户端"""
#         from corecoder.llm import LLMClient
#         from corecoder.config import get_config

#         config = get_config()
#         self.llm = LLMClient(config)
class AgentExecutor:
    """Agent 执行器——调用 LLM 完成子任务"""

    def __init__(self):
        """初始化 LLM 客户端"""
        from corecoder.llm import LLM
        from corecoder.config import Config

        config = Config.from_env()
        self.llm = LLM(
            model=config.model,
            api_key=config.api_key,
            base_url=config.base_url,
        )

    def execute_task(self, task: SubTask, role: AgentRole, context: str, plan: TaskPlan) -> str:
        """
        执行单个子任务

        Args:
            task: 要执行的子任务
            role: 该任务对应的角色
            context: 依赖任务的结果（上文）
            plan: 完整的任务计划

        Returns:
            执行结果文本
        """
        # 构建消息列表
        messages = []

        # 系统提示词：用角色的专属提示词
        messages.append({
            "role": "system",
            "content": role.system_prompt,
        })

        # 如果有依赖任务的结果，注入作为上下文
        if context:
            messages.append({
                "role": "user",
                "content": f"前置任务的结果如下，请参考这些信息完成你的任务:\n\n{context}",
            })
            messages.append({
                "role": "assistant",
                "content": "好的，我已经了解前置任务的结果，请告诉我具体需要我做什么。",
            })

        # 当前任务的具体描述
        messages.append({
            "role": "user",
            "content": f"请完成以下任务:\n\n{task.description}\n\n注意：你的原始需求是: {plan.original_request}",
        })

        # 获取该角色可用的工具
        # tools = self._get_tools_for_role(role)
        tool_instances, tool_schemas = self._get_tools_for_role(role)

        # 调用 LLM（带工具循环）
        #result = self._run_agent_loop(messages, tools, role.max_rounds)
        result = self._run_agent_loop(messages, tool_instances, tool_schemas, role.max_rounds)

        return result

 


    def _get_tools_for_role(self, role: AgentRole) -> tuple[list, list]:
        """根据角色获取工具列表，返回 (工具对象列表, 工具schema列表)"""
        from corecoder.tools.bash import BashTool
        from corecoder.tools.read import ReadFileTool
        from corecoder.tools.write import WriteFileTool
        from corecoder.tools.edit import EditFileTool
        from corecoder.tools.grep import GrepTool
        from corecoder.tools.glob_tool import GlobTool

        tool_map = {
            "bash": BashTool,
            "read_file": ReadFileTool,
            "write_file": WriteFileTool,
            "edit_file": EditFileTool,
            "grep": GrepTool,
            "glob": GlobTool,
        }

        tool_instances = []
        for tool_name in role.allowed_tools:
            tool_class = tool_map.get(tool_name)
            if tool_class:
                tool_instances.append(tool_class())

        # 转成 LLM 需要的 JSON schema 格式
        tool_schemas = [t.schema() for t in tool_instances]
        return tool_instances, tool_schemas

    def _run_agent_loop(self, messages: list, tool_instances: list, tool_schemas: list, max_rounds: int) -> str:
        """Agent 主循环"""
        for round_idx in range(max_rounds):
            # 调用 LLM，传 JSON schema
            reply = self.llm.chat(messages, tool_schemas if tool_schemas else None)

            # 模型不再要求工具调用，返回最终回答
            if not reply.tool_calls:
                return reply.content

            # 把模型的回复加入消息历史
            messages.append(reply.message)

            # 执行每个工具调用
            for tc in reply.tool_calls:
                result = self._execute_tool_call(tc, tool_instances)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })

        return "(已达到最大轮次限制)"

    def _execute_tool_call(self, tool_call, tool_instances: list) -> str:
        """执行单个工具调用"""
        tool_name = tool_call.name
        args = tool_call.arguments  # 已经是 dict，不需要 json.loads

        for tool in tool_instances:
            if tool.name == tool_name:
                try:
                    return tool.execute(**args)
                except Exception as e:
                    return f"工具执行出错: {str(e)}"

        return f"错误: 未找到工具 {tool_name}"