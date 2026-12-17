"""LangGraph run graph persisted with pinned PostgresSaver checkpointer (BR3.8, FR17).

Rationale: the run lifecycle is a real LangGraph StateGraph whose super-steps
are checkpointed by `langgraph-checkpoint-postgres` under one opaque thread_id
per run. There is no MemorySaver/in-memory fallback; durable domain checkpoints
are also written at every major boundary.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.persistence.checkpoints import build_postgres_saver


class RunGraphState(TypedDict, total=False):
    run_id: str
    thread_id: str
    phase: str


PHASE_NODES: dict[str, str] = {
    "plan": "plan_step",
    "wait": "wait_step",
    "execute": "execute_step",
    "rework": "rework_step",
    "audit": "audit_step",
    "done": "done_step",
}


def build_run_graph(database: Any, orchestrator: Any) -> Any:
    """Compile the run graph bound to the PostgreSQL PostgresSaver checkpointer."""

    checkpointer = build_postgres_saver(database)
    builder: StateGraph[RunGraphState] = StateGraph(RunGraphState)

    async def dispatch(state: RunGraphState) -> dict[str, Any]:
        phase = await orchestrator.graph_route(state["run_id"])
        return {"phase": phase}

    builder.add_node("dispatch", dispatch)
    builder.set_entry_point("dispatch")

    for phase, node_name in PHASE_NODES.items():

        def make_node(phase_name: str) -> Any:
            async def node(state: RunGraphState) -> dict[str, Any]:
                await orchestrator.graph_execute_phase(phase_name, state["run_id"])
                return {"phase": phase_name}

            return node

        builder.add_node(node_name, make_node(phase))
        builder.add_edge(node_name, END)

    builder.add_conditional_edges(
        "dispatch",
        lambda state: (
            state.get("phase", "done")
            if state.get("phase", "done") in PHASE_NODES
            else "done"
        ),
        {phase: node_name for phase, node_name in PHASE_NODES.items()},
    )
    return builder.compile(checkpointer=checkpointer)
