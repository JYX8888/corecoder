"""
共享记忆模块（Blackboard Pattern）

每个 Agent 执行完后，不直接把整段输出塞给下一个 Agent，
而是由 LLM 生成一份结构化摘要写入"黑板"，后续 Agent 只读摘要。

好处：
1. 减少 token 消耗（摘要比原始输出短很多）
2. 提高信息密度（去掉冗余，只保留关键结论）
3. 支持按依赖关系精准传递（只传相关任务的摘要）
"""

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class MemoryEntry:
    """黑板上的一条记录"""
    task_id: str
    role: str
    description: str          # 该任务原本要做什么
    summary: str              # LLM 生成的结构化摘要
    raw_result: str = ""      # 原始完整输出（保留备用）


# ── 摘要用的 Prompt ────────────────────────────────────

SUMMARY_PROMPT = """你是一个信息提炼专家。请根据以下任务描述和执行结果，提取一份简洁的结构化摘要。

摘要格式（严格按此格式输出，不要加多余内容）：

## 关键发现
（列出该任务最重要的发现或结论，2-4 条）

## 具体变更
（如果涉及代码修改，列出改了哪些文件、哪些函数、改了什么；如果没有代码变更则写"无"）

## 遗留问题
（如果有未解决的问题或后续建议则列出，没有则写"无"）

---

任务描述：{description}
执行角色：{role}
执行结果：
{result}"""


class SharedMemory:
    """Agent 间的共享黑板"""

    def __init__(self):
        self.entries: Dict[str, MemoryEntry] = {}
        self._llm = None

    def _get_llm(self):
        """懒加载 LLM（只在需要生成摘要时才初始化）"""
        if self._llm is None:
            from corecoder.llm import LLM
            from corecoder.config import Config
            config = Config.from_env()
            self._llm = LLM(
                model=config.model,
                api_key=config.api_key,
                base_url=config.base_url,
            )
        return self._llm

    def store(self, task_id: str, role: str, description: str, raw_result: str):
        """
        存储任务结果：先用 LLM 生成摘要，再写入黑板。
        如果摘要生成失败，直接用原始结果兜底。
        """
        print(f"  [Memory] 正在为任务 {task_id} 生成摘要...")

        summary = self._generate_summary(task_id, role, description, raw_result)

        self.entries[task_id] = MemoryEntry(
            task_id=task_id,
            role=role,
            description=description,
            summary=summary,
            raw_result=raw_result,
        )

        # 打印摘要预览
        preview = summary[:150].replace("\n", " ")
        print(f"  [Memory] 摘要已写入 ({len(summary)} 字符，原始 {len(raw_result)} 字符)")
        print(f"  [Memory] 预览: {preview}...")

    def _generate_summary(self, task_id: str, role: str, description: str, result: str) -> str:
        """调用 LLM 生成结构化摘要"""
        try:
            # 截断过长的结果，避免摘要 prompt 太大
            truncated = result[:4000] if len(result) > 4000 else result

            prompt = SUMMARY_PROMPT.format(
                description=description,
                role=role,
                result=truncated,
            )

            llm = self._get_llm()
            response = llm.chat(
                [{"role": "user", "content": prompt}],
                tools=[],
            )

            return response.content.strip()

        except Exception as e:
            print(f"  [Memory] 摘要生成失败 ({e})，使用原始结果")
            return result

    def get_context(self, task_id: str, depends_on: list) -> str:
        """
        根据依赖关系，从黑板中提取相关摘要，拼成上下文。
        只传递该任务依赖的那些任务的摘要。
        """
        if not depends_on:
            return ""

        parts = []
        for dep_id in depends_on:
            if dep_id in self.entries:
                entry = self.entries[dep_id]
                parts.append(
                    f"### 来自 {entry.role}（任务: {dep_id}）的执行摘要\n\n"
                    f"{entry.summary}"
                )

        if not parts:
            return ""

        return "以下是你依赖的前序任务的执行结果摘要，请基于这些信息开展工作：\n\n" + "\n\n---\n\n".join(parts)

    def full_report(self) -> str:
        """生成完整的黑板报告（用于最终输出）"""
        if not self.entries:
            return "（黑板为空）"

        lines = ["=" * 60, "共享记忆完整报告", "=" * 60, ""]
        for entry in self.entries.values():
            lines.append(f"【{entry.task_id}】角色: {entry.role}")
            lines.append(f"任务: {entry.description}")
            lines.append(f"摘要:\n{entry.summary}")
            lines.append("")

        return "\n".join(lines)