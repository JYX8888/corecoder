from multi_agent.registry import AgentRegistry

registry = AgentRegistry()

print("=" * 50)
print("Agent 角色注册表")
print("=" * 50)

for role in registry.list_roles():
    print(f"\n角色: {role.name}")
    print(f"描述: {role.description}")
    print(f"工具: {role.allowed_tools}")
    print(f"最大轮次: {role.max_rounds}")

print("\n" + "=" * 50)
print(f"共注册 {len(registry.list_roles())} 个角色")