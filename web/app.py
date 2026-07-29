"""
CoreCoder Multi-Agent Collaboration System — Web Dashboard
基于 Streamlit 构建的可视化前端

启动方式: streamlit run web/app.py
"""

import streamlit as st
import plotly.graph_objects as go
from datetime import datetime
import sys
import os
import time

# ── 路径设置 ─────────────────────────────────────────────
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from multi_agent.registry import AgentRegistry
from multi_agent.decomposer import TaskDecomposer
from multi_agent.scheduler import MultiAgentScheduler


# ═══════════════════════════════════════════════════════════
#  页面配置
# ═══════════════════════════════════════════════════════════

st.set_page_config(
    page_title="CoreCoder Multi-Agent",
    page_icon="�",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ═══════════════════════════════════════════════════════════
#  自定义样式
# ═══════════════════════════════════════════════════════════

st.markdown("""
<style>
/* 顶部间距 */
.block-container { padding-top: 1.5rem; }

/* 指标卡片 */
.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1.2rem; border-radius: 12px;
    color: white; text-align: center;
}
.metric-card .value { font-size: 2rem; font-weight: 700; }
.metric-card .label { font-size: 0.85rem; opacity: 0.9; }

/* 任务卡片 */
.task-card {
    background: white; border-radius: 12px;
    padding: 1.2rem; margin-bottom: 0.8rem;
    border-left: 5px solid #e0e0e0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    transition: transform 0.2s, box-shadow 0.2s;
}
.task-card:hover {
    transform: translateX(4px);
    box-shadow: 0 4px 16px rgba(0,0,0,0.1);
}

/* 记忆卡片 */
.memory-card {
    background: #fafbff; border: 1px solid #e8ecf4;
    border-radius: 10px; padding: 1rem; margin-bottom: 0.8rem;
}

/* 角色徽章 */
.role-badge {
    display: inline-block; padding: 3px 12px;
    border-radius: 20px; font-size: 0.8rem;
    font-weight: 600; color: white;
}

/* 状态指示 */
.status-dot {
    display: inline-block; width: 10px; height: 10px;
    border-radius: 50%; margin-right: 6px;
}

/* 架构流程图 */
.pipeline-flow {
    display: flex; align-items: center;
    justify-content: center; gap: 6px;
    padding: 1rem 0; flex-wrap: wrap;
}
.pipeline-step {
    background: white; border-radius: 10px;
    padding: 0.6rem 1rem; text-align: center;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    font-size: 0.85rem; font-weight: 500;
    border: 2px solid #e8ecf4;
}
.pipeline-arrow { font-size: 1.2rem; color: #aaa; }

/* 隐藏 Streamlit 默认 footer */
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
#  常量
# ═══════════════════════════════════════════════════════════

ROLE_CONFIG = {
    "architect": {
        "color": "#4A90D9",
        "icon": "�️",
        "label": "架构师",
        "desc": "分析代码结构，设计接口方案",
    },
    "coder": {
        "color": "#27AE60",
        "icon": "�",
        "label": "开发者",
        "desc": "编写和修改代码，实现功能",
    },
    "tester": {
        "color": "#E67E22",
        "icon": "�",
        "label": "测试者",
        "desc": "编写测试用例，验证功能正确性",
    },
    "reviewer": {
        "color": "#8E44AD",
        "icon": "�",
        "label": "审查者",
        "desc": "代码审查，质量检查",
    },
}

STATUS_STYLE = {
    "completed": {"dot": "#27AE60", "text": "✅ 完成", "border": "#27AE60"},
    "failed":    {"dot": "#E74C3C", "text": "❌ 失败", "border": "#E74C3C"},
    "pending":   {"dot": "#95A5A6", "text": "⏳ 等待", "border": "#BDC3C7"},
    "running":   {"dot": "#F39C12", "text": "� 执行中", "border": "#F39C12"},
}


# ═══════════════════════════════════════════════════════════
#  可视化组件
# ═══════════════════════════════════════════════════════════

def render_pipeline_diagram():
    """渲染系统架构流程图"""
    steps = [
        ("�", "用户输入", "#3498DB"),
        ("�", "LLM 任务分解", "#9B59B6"),
        ("�", "调度引擎", "#E67E22"),
        ("�", "Agent 执行", "#27AE60"),
        ("�", "结果汇总", "#E74C3C"),
    ]
    html = '<div class="pipeline-flow">'
    for icon, label, color in steps:
        html += f'''
        <div class="pipeline-step" style="border-color: {color}30;">
            <div style="font-size: 1.5rem;">{icon}</div>
            <div style="color: {color}; font-size: 0.8rem;">{label}</div>
        </div>'''
        if label != steps[-1][1]:
            html += '<span class="pipeline-arrow">→</span>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def render_dependency_graph(plan):
    """用 Plotly 渲染任务依赖图"""
    subtasks = plan.subtasks
    n = len(subtasks)
    if n == 0:
        return

    # 按拓扑层级计算 x 坐标
    levels = {}
    for t in subtasks:
        if not t.depends_on:
            levels[t.task_id] = 0
        else:
            levels[t.task_id] = max(levels.get(d, 0) for d in t.depends_on) + 1

    max_level = max(levels.values()) if levels else 0

    # 同一 level 的任务按 y 错开
    level_counts = {}
    positions = {}
    for t in subtasks:
        lv = levels[t.task_id]
        level_counts[lv] = level_counts.get(lv, 0)
        y = level_counts[lv]
        level_counts[lv] += 1
        x = lv / max(max_level, 1)
        positions[t.task_id] = (x, -y)

    # 画边（依赖箭头）
    fig = go.Figure()
    for t in subtasks:
        for dep in t.depends_on:
            if dep in positions and t.task_id in positions:
                x0, y0 = positions[dep]
                x1, y1 = positions[t.task_id]
                fig.add_trace(go.Scatter(
                    x=[x0, x1], y=[y0, y1],
                    mode="lines",
                    line=dict(color="#BDC3C7", width=2, dash="dot"),
                    showlegend=False, hoverinfo="skip",
                ))

    # 画节点
    for t in subtasks:
        x, y = positions[t.task_id]
        cfg = ROLE_CONFIG.get(t.role, {"color": "#95A5A6", "icon": "�", "label": t.role})
        status_cfg = STATUS_STYLE.get(t.status, STATUS_STYLE["pending"])

        fig.add_trace(go.Scatter(
            x=[x], y=[y],
            mode="markers+text",
            marker=dict(size=40, color=cfg["color"], opacity=0.9),
            text=f"{cfg['icon']} {t.task_id}<br>{status_cfg['text']}",
            textposition="middle center",
            textfont=dict(color="white", size=10),
            hovertext=(
                f"<b>{t.task_id}</b><br>"
                f"角色: {cfg['label']}<br>"
                f"状态: {status_cfg['text']}<br>"
                f"描述: {t.description[:80]}..."
            ),
            hoverinfo="text",
            showlegend=False,
        ))

    fig.update_layout(
        height=200,
        margin=dict(l=20, r=20, t=10, b=10),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.15, 1.15]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-n, 1]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)


def render_timeline(logs):
    """用 Plotly 渲染执行时间线（甘特图）"""
    if not logs:
        return

    t0 = min(log.start_time for log in logs)

    fig = go.Figure()
    for i, log in enumerate(logs):
        cfg = ROLE_CONFIG.get(log.role, {"color": "#95A5A6", "icon": "�", "label": log.role})
        start = log.start_time - t0
        end = log.end_time - t0 if log.end_time else start
        duration = end - start

        color = "#27AE60" if log.status == "completed" else "#E74C3C" if log.status == "failed" else "#95A5A6"

        fig.add_trace(go.Bar(
            y=[f"{cfg['icon']} {cfg['label']}"],
            x=[duration],
            orientation="h",
            marker=dict(color=color, opacity=0.8),
            base=[start],
            text=[f"{duration:.1f}s"],
            textposition="inside",
            textfont=dict(color="white", size=12),
            hovertext=(
                f"<b>{cfg['label']}</b><br>"
                f"耗时: {duration:.1f}s<br>"
                f"状态: {log.status}<br>"
                f"描述: {log.description[:60]}..."
            ),
            hoverinfo="text",
            showlegend=False,
        ))

    total = sum(log.duration for log in logs)
    fig.update_layout(
        title=dict(text=f"执行时间线（总计 {total:.1f}s）", font=dict(size=14)),
        height=max(180, len(logs) * 60 + 60),
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis=dict(title="秒", showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(showgrid=False),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        bargap=0.3,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_task_card(task):
    """渲染单个任务卡片"""
    cfg = ROLE_CONFIG.get(task.role, {"color": "#95A5A6", "icon": "�", "label": task.role})
    status_cfg = STATUS_STYLE.get(task.status, STATUS_STYLE["pending"])

    deps_html = ""
    if task.depends_on:
        dep_badges = "".join(
            f'<span style="background:#eee;padding:2px 8px;border-radius:10px;font-size:0.75rem;margin-right:4px;">{d}</span>'
            for d in task.depends_on
        )
        deps_html = f'<div style="margin-top:6px;font-size:0.8rem;color:#888;">依赖: {dep_badges}</div>'

    st.markdown(f"""
    <div class="task-card" style="border-left-color: {status_cfg['border']};">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
                <span class="role-badge" style="background:{cfg['color']};">
                    {cfg['icon']} {cfg['label']}
                </span>
                <strong style="margin-left:8px;">{task.task_id}</strong>
            </div>
            <span style="color:{status_cfg['dot']};font-weight:600;">{status_cfg['text']}</span>
        </div>
        <p style="margin:0.5rem 0 0;color:#555;font-size:0.9rem;">{task.description}</p>
        {deps_html}
    </div>
    """, unsafe_allow_html=True)


def render_memory_entry(entry):
    """渲染单条记忆条目"""
    cfg = ROLE_CONFIG.get(entry.role, {"color": "#95A5A6", "icon": "�", "label": entry.role})
    compression = (1 - len(entry.summary) / max(len(entry.raw_result), 1)) * 100

    st.markdown(f"""
    <div class="memory-card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">
            <span class="role-badge" style="background:{cfg['color']};">
                {cfg['icon']} {cfg['label']}
            </span>
            <span style="font-size:0.8rem;color:#888;">
                压缩率: <strong style="color:#27AE60;">{compression:.0f}%</strong>
                ({len(entry.summary)} / {len(entry.raw_result)} 字符)
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander(f"� {entry.task_id} — 摘要详情", expanded=False):
        st.markdown(entry.summary)

    with st.expander(f"� {entry.task_id} — 完整输出", expanded=False):
        st.text(entry.raw_result[:3000])
        if len(entry.raw_result) > 3000:
            st.caption(f"（仅显示前 3000 字符，共 {len(entry.raw_result)} 字符）")


# ═══════════════════════════════════════════════════════════
#  执行逻辑
# ═══════════════════════════════════════════════════════════

def run_pipeline(request: str):
    """运行多 Agent 流水线并保存结果到 session state"""
    try:
        registry = AgentRegistry()
        decomposer = TaskDecomposer()
        scheduler = MultiAgentScheduler(registry, decomposer)

        with st.spinner("� 多 Agent 协作系统正在运行..."):
            status = st.status("正在分解任务...", state="running")

            result = scheduler.execute(request)

            status.update(label="✅ 全部任务执行完成！", state="complete")

        # 从 scheduler 中提取结构化数据
        st.session_state.execution_data = {
            "plan": scheduler._last_plan,
            "logs": scheduler.logs,
            "memory": scheduler._last_memory,
            "report": result,
            "request": request,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    except Exception as e:
        st.error(f"执行出错: {str(e)}")
        import traceback
        st.code(traceback.format_exc())


# ═══════════════════════════════════════════════════════════
#  主界面
# ═══════════════════════════════════════════════════════════

def main():
    # ── 侧边栏 ────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### � CoreCoder")
        st.markdown("##### Multi-Agent Collaboration System")
        st.markdown("---")

        st.markdown("**Agent 角色**")
        for key, cfg in ROLE_CONFIG.items():
            st.markdown(
                f"{cfg['icon']} **{cfg['label']}** "
                f"<span style='color:#888;font-size:0.8rem;'>— {cfg['desc']}</span>",
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown("**系统架构**")
        st.markdown(
            "<div style='font-size:0.8rem;color:#666;line-height:1.8;'>"
            "� 用户输入<br>"
            "� LLM 智能任务分解<br>"
            "� 依赖调度引擎<br>"
            "� 多 Agent 并行执行<br>"
            "� 共享记忆（Blackboard）<br>"
            "� 结果汇总与报告"
            "</div>",
            unsafe_allow_html=True,
        )

        st.markdown("---")
        if "execution_data" in st.session_state:
            data = st.session_state.execution_data
            st.markdown("**上次运行**")
            st.caption(f"⏰ {data['timestamp']}")
            total_time = sum(log.duration for log in data["logs"])
            completed = sum(1 for log in data["logs"] if log.status == "completed")
            st.caption(f"✅ {completed}/{len(data['logs'])} 任务完成 | ⏱️ {total_time:.1f}s")

    # ── 主区域 ────────────────────────────────────────────
    st.markdown('<div class="main-header">CoreCoder Multi-Agent Dashboard</div>', unsafe_allow_html=True)
    st.markdown("输入需求，让 AI Agent 团队自动协作完成任务")

    render_pipeline_diagram()

    st.markdown("---")

    # ── 输入区 ────────────────────────────────────────────
    col_input, col_btn = st.columns([5, 1])
    with col_input:
        user_request = st.text_area(
            "描述你的需求",
            placeholder="例如：分析 buggy.py 的代码结构，修复里面的 bug，写测试验证修复效果，最后做代码审查",
            height=100,
            label_visibility="collapsed",
        )
    with col_btn:
        st.markdown("<br>")  # 对齐
        run_clicked = st.button("� 开始执行", type="primary", use_container_width=True)

    # ── 执行 ──────────────────────────────────────────────
    if run_clicked and user_request.strip():
        run_pipeline(user_request.strip())

    # ── 结果展示 ──────────────────────────────────────────
    if "execution_data" in st.session_state:
        data = st.session_state.execution_data
        plan = data["plan"]
        logs = data["logs"]
        memory = data["memory"]

        st.markdown("---")

        # 指标概览
        total_time = sum(log.duration for log in logs)
        completed = sum(1 for log in logs if log.status == "completed")
        failed = sum(1 for log in logs if log.status == "failed")

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("子任务总数", len(plan.subtasks))
        with m2:
            st.metric("已完成", completed)
        with m3:
            st.metric("失败", failed)
        with m4:
            st.metric("总耗时", f"{total_time:.1f}s")

        st.markdown("---")

        # ── Tab 页 ────────────────────────────────────────
        tab_decomp, tab_timeline, tab_memory, tab_report = st.tabs([
            "� 任务分解", "� 执行时间线", "� 共享记忆", "� 完整报告",
        ])

        # Tab 1: 任务分解 + 依赖图
        with tab_decomp:
            st.markdown("##### 任务依赖图")
            render_dependency_graph(plan)

            st.markdown("##### 子任务详情")
            for task in plan.subtasks:
                render_task_card(task)

                # 如果有执行结果，显示可展开的结果
                if task.result:
                    cfg = ROLE_CONFIG.get(task.role, {"icon": "�"})
                    with st.expander(f"{cfg['icon']} 查看 {task.task_id} 的执行结果", expanded=False):
                        st.markdown(task.result)

        # Tab 2: 执行时间线
        with tab_timeline:
            render_timeline(logs)

            st.markdown("##### 详细日志")
            for log in logs:
                cfg = ROLE_CONFIG.get(log.role, {"color": "#95A5A6", "icon": "�", "label": log.role})
                status_cfg = STATUS_STYLE.get(log.status, STATUS_STYLE["pending"])
                st.markdown(
                    f"<div style='display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid #f0f0f0;'>"
                    f"<span style='color:{cfg['color']};font-size:1.1rem;'>{cfg['icon']}</span>"
                    f"<strong>{cfg['label']}</strong>"
                    f"<span style='color:{status_cfg['dot']};'>{status_cfg['text']}</span>"
                    f"<span style='margin-left:auto;color:#888;'>{log.duration:.1f}s</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

        # Tab 3: 共享记忆
        with tab_memory:
            if memory and memory.entries:
                st.markdown(
                    "##### Blackboard 共享记忆\n"
                    "每个 Agent 执行完后，LLM 将原始输出压缩为结构化摘要，"
                    "后续 Agent 只读取摘要，大幅减少 token 消耗。"
                )

                # 压缩率概览
                total_raw = sum(len(e.raw_result) for e in memory.entries.values())
                total_summary = sum(len(e.summary) for e in memory.entries.values())
                overall_compression = (1 - total_summary / max(total_raw, 1)) * 100

                st.info(
                    f"� **压缩效果**: 原始输出 {total_raw:,} 字符 → 摘要 {total_summary:,} 字符，"
                    f"整体压缩率 **{overall_compression:.0f}%**"
                )

                for entry in memory.entries.values():
                    render_memory_entry(entry)
            else:
                st.info("暂无记忆数据（首次任务尚未写入共享记忆）")

        # Tab 4: 完整报告
        with tab_report:
            st.markdown("##### 执行报告")
            st.markdown(data["report"])


if __name__ == "__main__":
    main()