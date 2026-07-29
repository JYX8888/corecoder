# from multi_agent.registry import AgentRegistry
# from multi_agent.decomposer import TaskDecomposer

# registry = AgentRegistry()
# decomposer = TaskDecomposer(registry)

# # 测试 1：包含多个关键词的复杂需求
# print("=" * 50)
# print("测试 1：复杂需求")
# print("=" * 50)
# plan = decomposer.decompose("分析这个项目的架构设计，然后实现一个用户登录功能，写测试验证，最后做代码审查")
# print(plan.summary())

# # 测试 2：简单的编码需求
# print("\n" + "=" * 50)
# print("测试 2：简单需求")
# print("=" * 50)
# plan2 = decomposer.decompose("给 calculator.py 加一个除法功能")
# print(plan2.summary())

# # 测试 3：查看可执行任务
# print("\n" + "=" * 50)
# print("测试 3：依赖调度")
# print("=" * 50)
# ready = plan.get_ready_tasks()
# print(f"当前可执行的任务: {len(ready)} 个")
# for t in ready:
#     print(f"  [{t.task_id}] [{t.role}] {t.description}")

"""测试 LLM 智能任务分解器"""

from multi_agent.decomposer import TaskDecomposer

if __name__ == "__main__":
    decomposer = TaskDecomposer()

    request = "分析 src/utils.py 中的代码，找出所有潜在 bug，修复它们，然后写测试验证，最后做代码审查"
    plan = decomposer.decompose(request)

    print(plan.summary())