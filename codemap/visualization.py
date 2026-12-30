
from graphviz import Digraph


def build_dependency_graph(target, callees):
    """Build a directed graph of outgoing static call relationships."""

    graph = Digraph("CodeMap Dependencies")

    graph.attr(
        rankdir="LR",
        bgcolor="transparent",
        pad="0.3",
        nodesep="0.4",
        ranksep="0.8"
    )

    graph.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fontname="Arial",
        fontsize="11"
    )

    graph.node(
        "target",
        label=target["qualname"],
        fillcolor="#2563EB",
        fontcolor="white",
        color="#2563EB"
    )

    colors = {
        "Probable match": "#DCFCE7",
        "Ambiguous": "#FEF3C7",
        "Unresolved": "#E5E7EB"
    }

    borders = {
        "Probable match": "#16A34A",
        "Ambiguous": "#D97706",
        "Unresolved": "#6B7280"
    }

    for i, callee in enumerate(callees):

        node_id = f"callee_{i}"
        status = callee["status"]
        candidates = callee["candidates"]

        if candidates:
            name = candidates[0]["qualname"]
        else:
            name = callee["call"]

        label = (
            f"{name}\n"
            f"{status}\n"
            f"Call line: {callee['call_line']}"
        )

        if status == "Ambiguous":
            label += (
                f"\n{len(candidates)} possible definitions"
            )

        graph.node(
            node_id,
            label=label,
            fillcolor=colors.get(status, "#E5E7EB"),
            color=borders.get(status, "#6B7280"),
            fontcolor="#111827"
        )

        graph.edge(
            "target",
            node_id,
            color=borders.get(status, "#6B7280"),
            style=(
                "solid"
                if status == "Probable match"
                else "dashed"
            )
        )

    return graph
