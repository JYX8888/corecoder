from multi_agent.registry import AgentRegistry
from multi_agent.decomposer import TaskDecomposer
from multi_agent.scheduler import MultiAgentScheduler

# 创建组件
registry = AgentRegistry()
decomposer = TaskDecomposer(registry)
scheduler = MultiAgentScheduler(registry, decomposer)

# 执行一个复杂需求
result = scheduler.execute(
    "分析这个项目的架构，然后实现一个用户登录功能，写测试验证，最后做代码审查"
)

print(result)