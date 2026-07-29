"""
调度引擎
协调多个 Agent 按任务计划协作执行
"""

import time
import threading
from typing import List, Optional, Dict
from dataclasses import dataclass, field

from .registry import AgentRegistry, AgentInstance, AgentRole
from .decomposer import TaskDecomposer, TaskPlan, SubTask
from .executor import AgentExecutor
from multi_agent.memory import SharedMemory
from concurrent.futures import ThreadPoolExecutor, as_completed


@dataclass
class ExecutionLog:
    """执行日志——记录整个协作过程"""
    task_id: int
    role: str
    description: str
    start_time: float = 0.0
    end_time: float = 0.0
    status: str = "pending"
    output: str = ""

    @property
    def duration(self) -> float:
        if self.start_time and self.end_time:
            return round(self.end_time - self.start_time, 2)
        return 0.0


class MultiAgentScheduler:
    """多 Agent 调度引擎"""

    def __init__(self, registry: AgentRegistry, decomposer: TaskDecomposer):
        self.registry = registry
        self.decomposer = decomposer
        self.logs: List[ExecutionLog] = []
        self.executor = AgentExecutor()
        self._lock = threading.Lock()

    def execute(self, user_request: str) -> str:
        """
        主入口：接收用户需求，拆解任务，调度执行，返回最终结果

        流程：
        1. 分解任务
        2. 循环：找到可执行的任务 → 派 agent 执行 → 记录结果
        3. 直到所有任务完成或出错
        """
        print(f"\n{'=' * 60}")
        print(f"收到需求: {user_request}")
        print(f"{'=' * 60}\n")

        memory = SharedMemory()
        # 第一步：拆解任务
        plan = self.decomposer.decompose(user_request)
        print(f"任务拆解完成，共 {len(plan.subtasks)} 个子任务:\n")
        print(plan.summary())
        print()

        # 第二步：循环调度执行
        max_iterations = 20  # 防止死循环
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # 检查是否全部完成
            if all(t.status == "completed" for t in plan.subtasks):
                print(f"\n所有任务执行完毕！共 {iteration} 轮调度。\n")
                break

            # 检查是否有死锁（所有 pending 任务都有未完成的依赖）
            ready_tasks = plan.get_ready_tasks()
            failed_tasks = [t for t in plan.subtasks if t.status == "failed"]
            if not ready_tasks and failed_tasks:
                print(f"\n任务执行失败，存在未完成的任务:\n")
                for t in plan.subtasks:
                    if t.status != "completed":
                        print(f"  [{t.task_id}] [{t.role}] {t.description} -> {t.status}")
                break

            if not ready_tasks:
                print("\n没有可执行的任务，退出。")
                break

            # # 执行当前可执行的任务
            # for task in ready_tasks:
            #     self._execute_task(task, plan, memory)
            
            # 并行执行当前可执行的任务
            if len(ready_tasks) == 1:
                self._execute_task(ready_tasks[0], plan, memory)
            else:
                task_names = ", ".join(t.task_id for t in ready_tasks)
                print(f"\n� 并行执行 {len(ready_tasks)} 个任务: {task_names}\n")
                with ThreadPoolExecutor(max_workers=len(ready_tasks)) as pool:
                    futures = {
                        pool.submit(self._execute_task, task, plan, memory): task
                        for task in ready_tasks
                    }
                    for future in as_completed(futures):
                        task = futures[future]
                        try:
                            future.result()
                        except Exception as e:
                            print(f"   任务 {task.task_id} 异常: {e}")

        # 第三步：汇总结果
        self._last_plan = plan
        self._last_memory = memory
        return self._collect_results(plan)

    def _execute_task(self, task, plan, memory):
        print(f"\n{'─' * 50}")
        print(f"执行任务 [{task.task_id}] | 角色: {task.role}")
        print(f"描述: {task.description}")

        # 从共享记忆获取上下文（替换原来的 _build_context）
        if task.depends_on:
            context = memory.get_context(task.task_id, task.depends_on)
            if context:
                print(f"依赖任务摘要已注入上下文 ({len(context)} 字符)")
        else:
            context = ""
        print(f"{'─' * 50}")

        # 记录日志
        log = ExecutionLog(
            task_id=task.task_id,
            role=task.role,
            description=task.description,
            start_time=time.time(),
        )

        task.status = "running"

        try:
            role = self.registry.get_role(task.role)
            result = self.executor.execute_task(task, role, context, plan)

            # 将结果写入共享记忆
            with self._lock:
                memory.store(task.task_id, task.role, task.description, result)

            task.result = result
            task.status = "completed"
            log.status = "completed"
            log.output = result[:200]

        except Exception as e:
            task.status = "failed"
            task.result = f"执行失败: {str(e)}"
            log.status = "failed"
            log.output = str(e)

        log.end_time = time.time()
        
        with self._lock:
            self.logs.append(log)

        print(f"  状态: {task.status} | 耗时: {log.duration}s")
        print(f"  结果摘要: {task.result[:100]}...")
        print()


    def _build_context(self, task: SubTask, plan: TaskPlan) -> str:
        """从依赖任务的结果中构建上下文"""
        context_parts = []
        for dep_id in task.depends_on:
            dep_result = plan.get_task_result(dep_id)
            if dep_result:
                # 找到依赖任务的描述
                dep_task = next((t for t in plan.subtasks if t.task_id == dep_id), None)
                dep_desc = dep_task.description if dep_task else f"任务 {dep_id}"
                context_parts.append(f"[任务 {dep_id} 的结果]:\n{dep_result}")
        return "\n\n".join(context_parts)

    def _simulate_execution(self, task: SubTask, role: AgentRole, context: str, plan: TaskPlan) -> str:
        """
        模拟执行——后续会替换为真正的 Agent 调用

        这里先验证调度逻辑是否正确，下一步再接入 LLM。
        """
        return f"[{role.name}] 已完成任务: {task.description}"

    def _collect_results(self, plan: TaskPlan) -> str:
        """汇总所有任务的结果"""
        lines = [
            f"\n{'=' * 60}",
            "执行报告",
            f"{'=' * 60}",
            f"原始需求: {plan.original_request}",
            f"子任务数: {len(plan.subtasks)}",
            f"完成: {sum(1 for t in plan.subtasks if t.status == 'completed')}",
            f"失败: {sum(1 for t in plan.subtasks if t.status == 'failed')}",
            "",
            "各任务结果:",
        ]

        for task in plan.subtasks:
            lines.append(f"\n  [{task.task_id}] [{task.role}] {task.status}")
            lines.append(f"  {task.description}")
            if task.result:
                lines.append(f"  结果: {task.result[:150]}...")

        if self.logs:
            total_time = sum(log.duration for log in self.logs)
            lines.append(f"\n总耗时: {total_time:.2f}s")

        return "\n".join(lines)