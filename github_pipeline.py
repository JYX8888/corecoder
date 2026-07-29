"""
GitHub Issue 自动修复流水线

用法:
    python github_pipeline.py https://github.com/owner/repo/issues/42
"""

import os
import sys
import tempfile
import shutil
from dotenv import load_dotenv

load_dotenv()

from multi_agent.github_client import GitHubClient, parse_issue_url
from multi_agent.registry import AgentRegistry
from multi_agent.decomposer import TaskDecomposer
from multi_agent.scheduler import MultiAgentScheduler


def run_github_pipeline(issue_url: str):
    """完整的 GitHub Issue 自动修复流程"""

    # 1. 解析 URL
    parsed = parse_issue_url(issue_url)
    if not parsed:
        print("❌ 无法解析 Issue URL，请使用格式: https://github.com/owner/repo/issues/42")
        return

    repo_full_name, issue_number = parsed
    print(f"\n{'='*60}")
    print(f"� 目标: {repo_full_name} Issue #{issue_number}")
    print(f"{'='*60}\n")

    # 2. 获取 Issue 内容
    client = GitHubClient()
    issue = client.get_issue(repo_full_name, issue_number)
    print(f"标题: {issue['title']}")
    print(f"描述: {issue['body'][:200]}...\n")

    # 3. 克隆仓库
    tmp_dir = tempfile.mkdtemp(prefix="corecoder_gh_")
    repo_dir = os.path.join(tmp_dir, "repo")

    try:
        client.clone_repo(repo_full_name, repo_dir)

        # 4. 构建任务描述（把 Issue 内容 + 仓库路径组合）
        task_description = (
            f"GitHub Issue #{issue['number']}: {issue['title']}\n\n"
            f"Issue 描述:\n{issue['body']}\n\n"
            f"代码仓库路径: {repo_dir}\n"
            f"请分析并修复该 Issue 中描述的问题。"
        )

        # 5. 运行多 Agent 协作
        registry = AgentRegistry()
        decomposer = TaskDecomposer()
        scheduler = MultiAgentScheduler(registry, decomposer)
        result = scheduler.execute(task_description)

        # 6. 创建分支并提交
        branch_name = f"autofix/issue-{issue_number}"
        client.create_branch(repo_dir, branch_name)

        has_changes = client.commit_and_push(
            repo_dir, repo_full_name,
            message=f"fix: auto-fix for issue #{issue_number}\n\n{issue['title']}",
            branch_name=branch_name,
        )

        if has_changes:
            # 7. 创建 PR
            pr_body = (
                f"## 自动修复 Issue #{issue_number}\n\n"
                f"**Issue**: {issue['title']}\n\n"
                f"**修复说明**:\n{result[:500]}\n\n"
                f"---\n*此 PR 由 CoreCoder Multi-Agent 系统自动生成*"
            )
            pr_url = client.create_pr(
                repo_full_name,
                title=f"[AutoFix] {issue['title']}",
                body=pr_body,
                head_branch=branch_name,
            )
            print(f"\n✅ PR 已创建: {pr_url}")
        else:
            print("\n⚠️ Agent 未产生代码变更，跳过 PR 创建")

    except Exception as e:
        print(f"\n❌ 执行出错: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # 清理临时目录（可选，调试时可以先注释掉）
        shutil.rmtree(tmp_dir, ignore_errors=True)
        print(f"\n[清理] 临时目录已删除: {tmp_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python github_pipeline.py <issue_url>")
        print("示例: python github_pipeline.py https://github.com/owner/repo/issues/42")
        sys.exit(1)

    run_github_pipeline(sys.argv[1])