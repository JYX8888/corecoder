"""
GitHub 集成模块
实现：读取 Issue → 克隆仓库 → 提交修复 → 创建 PR
"""

import os
import subprocess
import re
from typing import Optional


class GitHubClient:
    """GitHub API 客户端"""

    def __init__(self):
        from github import Github
        token = os.environ.get("GITHUB_TOKEN", "")
        if not token:
            raise ValueError("请在 .env 中设置 GITHUB_TOKEN")
        self.gh = Github(token)

    def get_issue(self, repo_full_name: str, issue_number: int) -> dict:
        """获取 Issue 内容"""
        repo = self.gh.get_repo(repo_full_name)
        issue = repo.get_issue(issue_number)
        return {
            "number": issue.number,
            "title": issue.title,
            "body": issue.body or "",
            "labels": [l.name for l in issue.labels],
            "repo": repo,
        }

    def clone_repo(self, repo_full_name: str, target_dir: str) -> str:
        """克隆仓库到本地"""
        repo = self.gh.get_repo(repo_full_name)
        clone_url = repo.clone_url
        print(f"[GitHub] 正在克隆 {repo_full_name} 到 {target_dir}...")

        os.makedirs(target_dir, exist_ok=True)
        subprocess.run(
            ["git", "clone", clone_url, target_dir],
            check=True,
            capture_output=True,
            text=True,
        )

        # 配置 git 用户信息（提交 PR 需要）
        user = self.gh.get_user()
        subprocess.run(
            ["git", "config", "user.name", user.name or user.login],
            cwd=target_dir, check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", user.email or f"{user.login}@users.noreply.github.com"],
            cwd=target_dir, check=True,
        )

        print(f"[GitHub] 克隆完成")
        return target_dir

    def create_branch(self, repo_dir: str, branch_name: str):
        """创建并切换到新分支"""
        subprocess.run(
            ["git", "checkout", "-b", branch_name],
            cwd=repo_dir, check=True,
            capture_output=True, text=True,
        )
        print(f"[GitHub] 已创建分支: {branch_name}")

    def commit_and_push(self, repo_dir: str, repo_full_name: str, message: str, branch_name: str):
        """提交并推送更改"""
        subprocess.run(["git", "add", "-A"], cwd=repo_dir, check=True)

        # 检查是否有更改
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_dir, capture_output=True, text=True,
        )
        if not status.stdout.strip():
            print("[GitHub] 没有文件变更，跳过提交")
            return False

        subprocess.run(
            ["git", "commit", "-m", message],
            cwd=repo_dir, check=True, capture_output=True, text=True,
        )

        # 推送（使用 token 认证）
        token = os.environ.get("GITHUB_TOKEN", "")
        remote_url = f"https://{token}@github.com/{repo_full_name}.git"
        subprocess.run(
            ["git", "remote", "set-url", "origin", remote_url],
            cwd=repo_dir, check=True,
        )
        subprocess.run(
            ["git", "push", "-u", "origin", branch_name],
            cwd=repo_dir, check=True, capture_output=True, text=True,
        )

        print(f"[GitHub] 已推送分支: {branch_name}")
        return True

    def create_pr(self, repo_full_name: str, title: str, body: str, head_branch: str, base_branch: str = "main") -> str:
        """创建 Pull Request，返回 PR URL"""
        repo = self.gh.get_repo(repo_full_name)
        pr = repo.create_pull(
            title=title,
            body=body,
            head=head_branch,
            base=base_branch,
        )
        print(f"[GitHub] PR 已创建: {pr.html_url}")
        return pr.html_url


def parse_issue_url(url: str) -> Optional[tuple]:
    """
    解析 GitHub Issue URL
    例如: https://github.com/owner/repo/issues/42
    返回: ("owner/repo", 42)
    """
    pattern = r"github\.com/([^/]+/[^/]+)/issues/(\d+)"
    match = re.search(pattern, url)
    if match:
        return match.group(1), int(match.group(2))
    return None