import networkx as nx
import plotly.graph_objects as go
import numpy as np
import random
from typing import cast


DEFAULT_NODE_COLORS = {
    "base": "rgb(84, 81, 92)",
    "user": "rgb(232, 89, 46)",
    "computer": "rgb(53, 124, 206)",
}

DEFAULT_EDGE_COLORS = {
    "base": "rgb(84, 81, 92)",
}

def nodes_pos_dict_from_graph(G:nx.Graph) -> dict:
    curr_pos = {}

    # if any(not hasattr(G.nodes[v], "pos") for v in G.nodes()):
    #     raise ValueError("Cannot get graph position when node positions are unassigned.")
    
    curr_pos = {v: G.nodes[v]["pos"] for v in G.nodes()}

    return curr_pos

def nodes_pos_from_cytoscape(G:nx.Graph, current_elements) -> dict:
    curr_pos = {}
    for el in current_elements:
        if "source" not in el["data"]:
            v = int(el["data"]["id"])
            curr_pos[v] = (el["position"]["x"] / 600, el["position"]["y"] / 600)
            # G.nodes[v]["pos"] = (el["position"]["x"] / 600, el["position"]["y"] / 600)
    
    return curr_pos

def update_nodes_from_cytoscape(G:nx.Graph, current_elements):
     for el in current_elements:
        if "source" not in el["data"]:
            v = int(el["data"]["id"])
            G.nodes[v]["pos"] = (el["position"]["x"] / 600, el["position"]["y"] / 600)


def normalize_positions(orig_pos: dict) -> dict:
    x, y = zip(*orig_pos.values())

    transformations = [
        np.array,
        lambda t: t - np.min(t),
        lambda t: t / np.max(t),
    ]

    try:
        for transform in transformations:
            x, y = map(transform, (x, y))
    except Exception:
        return orig_pos

    new_pos = {
        node: np.array(coord)
        for node, coord in zip(orig_pos, zip(x, y))
    }

    return new_pos


def assign_node_owners(G: nx.Graph):
    nodes = list(G.nodes)
    owners = ["user", "computer"]

    random.shuffle(nodes)
    random.shuffle(owners)

    half = len(G.nodes) // 2
    for v in nodes[:half]:
        G.nodes[v]["owner"] = owners[0]
    for v in nodes[half:]:
        G.nodes[v]["owner"] = owners[1]


def assign_node_positions(G: nx.Graph, pos: dict):
    if any(v not in G for v in pos):
        raise ValueError(
            "All of nodes nodes must be in graph to assign positions.\n\n"
            f"\tpos={pos}\n\tG={G}"
        )

    for v, coord in pos.items():
        G.nodes[v]["pos"] = coord


def node_owners_assigned(G: nx.Graph):
    return all("owner" in G.nodes[v] for v in G)


def node_positions_assigned(G: nx.Graph):
    return all("pos" in G.nodes[v] for v in G)


def assign_computer_points(G, total_points):
    computer_nodes = [v for v in G.nodes if G.nodes[v]["owner"] == "computer"]

    for v in computer_nodes:
        G.nodes[v]["points"] = 0

    for _ in range(total_points):
        v = random.choice(computer_nodes)
        G.nodes[v]["points"] += 1

def calculate_edge_influence(G, u, v):

    deg_u = G.degree[u]
    deg_v = G.degree[v]

    inf_u = G.nodes[u]["points"] / deg_u if deg_u > 0 else 0
    inf_v = G.nodes[v]["points"] / deg_v if deg_v > 0 else 0

    owner_u = G.nodes[u]["owner"]
    owner_v = G.nodes[v]["owner"]

    user_inf, computer_inf = 0, 0
    for inf, owner in [(inf_u, owner_u), (inf_v, owner_v)]:
        match owner:
            case "user":
                user_inf += inf
            case "computer":
                computer_inf += inf
            case _:
                pass
        
    return user_inf, computer_inf


def compute_edge_winners(G):
    user_edges = 0
    computer_edges = 0

    for u, v in G.edges():
        deg_u = G.degree[u]
        deg_v = G.degree[v]

        inf_u = G.nodes[u]["points"] / deg_u if deg_u > 0 else 0
        inf_v = G.nodes[v]["points"] / deg_v if deg_v > 0 else 0

        owner_u = G.nodes[u]["owner"]
        owner_v = G.nodes[v]["owner"]

        user_inf = 0
        comp_inf = 0

        if owner_u == "user":
            user_inf += inf_u
        else:
            comp_inf += inf_u

        if owner_v == "user":
            user_inf += inf_v
        else:
            comp_inf += inf_v

        if user_inf > comp_inf:
            G.edges[u, v]["winner"] = "user"
            user_edges += 1
        elif comp_inf > user_inf:
            G.edges[u, v]["winner"] = "computer"
            computer_edges += 1
        else:
            G.edges[u, v]["winner"] = "tie"

    return user_edges, computer_edges

    

def get_node_trace(
    G: nx.Graph,
    node_size: float = 10.0,
) -> go.Scatter:

    if not node_positions_assigned(G):
        raise ValueError("Graph nodes need position assigned prior to plotting.")

    node_x, node_y, node_colors = [], [], []

    for v in G.nodes():
        x, y = G.nodes[v]["pos"]
        owner = G.nodes[v].get("owner", "base")
        color = DEFAULT_NODE_COLORS.get(owner, "black")

        node_x.append(x)
        node_y.append(y)
        node_colors.append(color)

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers",
        text="none",
        hoverinfo="none",
        marker=dict(
            size=node_size,
            color=node_colors,
            line=dict(width=1.0, color=DEFAULT_EDGE_COLORS.get("base", "black")),
        ),
    )

    return node_trace


def get_node_trace_highlighted(
    G: nx.Graph,
    node_size: float = 10.0,
    highlight_nodes: set | None = None,
) -> go.Scatter:

    if highlight_nodes is None:
        highlight_nodes = set()

    if not node_positions_assigned(G):
        raise ValueError("Graph nodes need position assigned prior to plotting.")

    node_x, node_y, node_colors, node_lines = [], [], [], []

    for v in G.nodes():
        x, y = G.nodes[v]["pos"]
        owner = G.nodes[v].get("owner", "base")
        color = DEFAULT_NODE_COLORS.get(owner, "black")
        points = G.nodes[v].get("points", 0)

        node_x.append(x)
        node_y.append(y)
        node_colors.append(color)

        line_color = (
            "orange"
            if v in highlight_nodes
            else DEFAULT_EDGE_COLORS.get("base", "black")
        )
        node_lines.append(line_color)

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=[
            f"Node {v}<br>{G.nodes[v].get('points', 0)} pts"
            for v in G.nodes()
        ],
        textposition="middle center",
        hoverinfo="text",
        marker=dict(
            size=node_size,
            color=node_colors,
            line=dict(width=2.0, color=node_lines),
        ),
    )

    return node_trace


def get_edge_trace(
    G: nx.Graph,
    edge_width: float = 2.0,
) -> go.Scatter:

    if not node_positions_assigned(G):
        raise ValueError("Graph nodes need position assigned prior to plotting.")

    edge_x, edge_y = [], []

    for u, v in G.edges():
        x0, y0 = G.nodes[u]["pos"]
        x1, y1 = G.nodes[v]["pos"]

        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        text="none",
        hoverinfo="none",
        line=dict(
            width=edge_width,
            color=DEFAULT_EDGE_COLORS.get("base", "black"),
        ),
    )

    return edge_trace


def make_graph_plot(
    G: nx.Graph,
    node_size: float = 10.0,
    edge_width: float = 2.0,
    margin: float = 0.05,
) -> go.Figure:

    node_trace = get_node_trace(G, node_size)
    edge_trace = get_edge_trace(G, edge_width)

    plot_range = [-margin, 1 + margin]

    fig = go.Figure()
    fig.add_trace(edge_trace)
    fig.add_trace(node_trace)

    fig.update_layout(
        showlegend=False,
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=plot_range,
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=plot_range,
            scaleanchor="x",
            scaleratio=1,
        ),
        plot_bgcolor="white",
        width=600,
        height=600,
    )

    return fig


def make_graph_plot_highlighted(
    G: nx.Graph,
    node_size: float = 10.0,
    edge_width: float = 2.0,
    margin: float = 0.05,
    highlight_nodes: set | None = None,
) -> go.Figure:

    node_trace = get_node_trace_highlighted(
        G, node_size, highlight_nodes or set()
    )
    edge_trace = get_edge_trace(G, edge_width)

    plot_range = [-margin, 1 + margin]

    fig = go.Figure()
    fig.add_trace(edge_trace)
    fig.add_trace(node_trace)

    fig.update_layout(
        showlegend=False,
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=plot_range,
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=plot_range,
            scaleanchor="x",
            scaleratio=1,
        ),
        plot_bgcolor="white",
        width=600,
        height=600,
    )

    return fig
