import networkx as nx
from typing import List, Dict
from src.graph_data import calculate_edge_influence

DEFAULT_NODE_COLORS = {
    "base": "#54515c",
    "user": "#e8592e",
    "computer": "#357cce",
}

DEFAULT_EDGE_COLOR = "#54515c"


def nx_to_cytoscape_elements(
        G: nx.Graph, 
        show_computer_points:bool=False,
        hover_edge_id=None
    ) -> List[Dict]:
    elements = []

    # Nodes
    for v in G.nodes():
        points = G.nodes[v]["points"]
        owner = G.nodes[v]["owner"]
        label = ""
        if owner == "user":
            label = str(points)
        elif owner == "computer" and show_computer_points:
            label = str(points)
        node = {
            "data": {
                "id": str(v),
                "label": label,
                "owner": owner,
                "points": points,
            },
            "position": {
                "x": 600 * G.nodes[v]["pos"][0],
                "y": 600 * G.nodes[v]["pos"][1],
            },
        }
        elements.append(node)

    # Edges
    for u, v in G.edges():
        winner = G.edges[u, v].get("winner", "none")
        label = ""
        if hover_edge_id == f"{u}-{v}":
            user_inf, comp_inf = calculate_edge_influence(G, u, v)
            label = f"({user_inf:.2f}r, {comp_inf:.2f}b)"
        edge = {
            "data": {
                "id": f"{u}-{v}",
                "source": str(u),
                "target": str(v),
                "winner": winner,
                "label": label
            }
        }
        elements.append(edge)

    return elements


def base_stylesheet():
    return [
        {
            "selector": "node",
            "style": {
                "width": 30,
                "height": 30,
                "label": "data(label)",
                "text-valign": "center",
                "text-halign": "center",
                "background-color": "data(owner)",
                "color": "white",
                "font-size": 12,
            },
        },
        {
            "selector": "edge",
            "style": {
                "label": "data(label)",
                "width": 2,
                "line-color": DEFAULT_EDGE_COLOR,
            },
        },
        {
            "selector": '[owner = "user"]',
            "style": {
                "background-color": DEFAULT_NODE_COLORS["user"],
            },
        },
        {
            "selector": '[owner = "computer"]',
            "style": {
                "background-color": DEFAULT_NODE_COLORS["computer"],
            },
        },
        {
            "selector": ".highlighted",
            "style": {
                "border-width": 4,
                "border-color": "orange",
            },
        },
        {
            "selector": '[winner = "user"]',
            "style": {
                "line-color": "#e8592e",
                "width": 4,
            },
        },
        {
            "selector": '[winner = "computer"]',
            "style": {
                "line-color": "#357cce",
                "width": 4,
            },
        },

    ]
