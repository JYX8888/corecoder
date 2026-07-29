# from multi_agent.registry import AgentRegistry
# from multi_agent.decomposer import TaskDecomposer
# from multi_agent.scheduler import MultiAgentScheduler

# registry = AgentRegistry()
# decomposer = TaskDecomposer(registry)
# scheduler = MultiAgentScheduler(registry, decomposer)

# # 先用一个简单的编码任务测试
# result = scheduler.execute("给 buggy.py 里的 calculate_average 函数加一个空列表保护")
# print(result)



from multi_agent.registry import AgentRegistry
from multi_agent.decomposer import TaskDecomposer
from multi_agent.scheduler import MultiAgentScheduler

registry = AgentRegistry()
decomposer = TaskDecomposer()
scheduler = MultiAgentScheduler(registry, decomposer)

result = scheduler.execute(
    "分析 buggy.py 的代码结构，修复里面的 bug，写测试验证修复效果，最后做代码审查"
)
print(result)