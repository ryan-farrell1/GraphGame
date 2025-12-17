import dash
from dash import Dash, html, dcc, Input, Output, State
from dash.exceptions import PreventUpdate
import dash_cytoscape as cyto
import networkx as nx
import numpy as np
import random

# -----------------------
# Graph setup helpers
# -----------------------

def normalize_positions(pos):
    xs, ys = zip(*pos.values())
    xs = np.array(xs)
    ys = np.array(ys)

    xs = (xs - xs.min()) / (xs.max() - xs.min())
    ys = (ys - ys.min()) / (ys.max() - ys.min())

    return {k: (xs[i], ys[i]) for i, k in enumerate(pos)}


def assign_node_owners(G):
    nodes = list(G.nodes)
    random.shuffle(nodes)
    half = len(nodes) // 2
    for v in nodes[:half]:
        G.nodes[v]["owner"] = "user"
    for v in nodes[half:]:
        G.nodes[v]["owner"] = "computer"


def build_elements(G, game_state):
    elements = []

    for v in G.nodes:
        node_id = str(v)
        points = game_state["nodes"][node_id]["points"]

        elements.append(
            {
                "data": {
                    "id": node_id,
                    "label": f"{node_id}\n({points})",
                    "owner": game_state["nodes"][node_id]["owner"],
                },
                "position": {
                    "x": 600 * G.nodes[v]["pos"][0],
                    "y": 600 * G.nodes[v]["pos"][1],
                },
            }
        )

    for u, v in G.edges:
        elements.append(
            {
                "data": {
                    "id": f"{u}-{v}",
                    "source": str(u),
                    "target": str(v),
                }
            }
        )

    return elements


def initial_game_state(G):
    return {
        "phase": "assign",
        "remaining_points": 6,
        "nodes": {
            str(v): {
                "owner": G.nodes[v]["owner"],
                "points": 0,
            }
            for v in G.nodes
        },
    }


# -----------------------
# Create graph
# -----------------------

G = nx.erdos_renyi_graph(n=9, p=0.5)
pos = normalize_positions(nx.spring_layout(G))
assign_node_owners(G)

for v in G.nodes:
    G.nodes[v]["pos"] = pos[v]


# -----------------------
# Dash app
# -----------------------

app = Dash(__name__)

app.layout = html.Div(
    style={
        "display": "flex",
        "flexDirection": "column",
        "alignItems": "center",
        "padding": "20px",
    },
    children=[
        html.H1("Graph Influence Game"),

        dcc.Store(id="game-state", data=initial_game_state(G)),

        html.Div(
            id="points-remaining",
            style={"fontSize": "18px", "marginBottom": "10px"},
        ),

        html.Div(
            style={
                "width": "80vw",
                "maxWidth": "800px",
                "paddingTop": "100%",
                "position": "relative",
                "border": "1px solid #ddd",
            },
            children=[
                html.Div(
                    style={
                        "position": "absolute",
                        "top": 0,
                        "left": 0,
                        "right": 0,
                        "bottom": 0,
                    },
                    children=[
                        cyto.Cytoscape(
                            id="cyto-graph",
                            elements=[],
                            layout={"name": "preset", "fit": True},
                            responsive=True,
                            style={
                                "width": "100%",
                                "height": "100%",
                            },
                            stylesheet=[
                                {
                                    "selector": "node",
                                    "style": {
                                        "width": 40,
                                        "height": 40,
                                        "label": "data(label)",
                                        "text-wrap": "wrap",
                                        "text-valign": "center",
                                        "text-halign": "center",
                                        "border-width": 2,
                                        "border-color": "#333",
                                        "color": "white",
                                        "font-size": 12,
                                    },
                                },
                                {
                                    "selector": '[owner = "user"]',
                                    "style": {
                                        "background-color": "#e8592e",
                                    },
                                },
                                {
                                    "selector": '[owner = "computer"]',
                                    "style": {
                                        "background-color": "#357cce",
                                    },
                                },
                                {
                                    "selector": "edge",
                                    "style": {
                                        "width": 2,
                                        "line-color": "#888",
                                    },
                                },
                            ],
                        )
                    ],
                )
            ],
        ),

        html.Div(
            style={"marginTop": "10px", "fontSize": "14px", "color": "#555"},
            children="Click red nodes to add points. Shift + click to remove.",
        ),
    ],
)


# -----------------------
# Callbacks
# -----------------------

@app.callback(
    Output("game-state", "data"),
    Input("cyto-graph", "tapNodeData"),
    State("game-state", "data"),
)
def update_points(tap_node, game_state):
    if not tap_node or game_state["phase"] != "assign":
        raise PreventUpdate

    node_id = tap_node["id"]
    node = game_state["nodes"][node_id]

    if node["owner"] != "user":
        raise PreventUpdate

    shift = tap_node.get("shiftKey", False)

    if shift:
        if node["points"] > 0:
            node["points"] -= 1
            game_state["remaining_points"] += 1
    else:
        if game_state["remaining_points"] > 0:
            node["points"] += 1
            game_state["remaining_points"] -= 1

    return game_state


@app.callback(
    Output("cyto-graph", "elements"),
    Output("points-remaining", "children"),
    Input("game-state", "data"),
)
def render_from_state(game_state):
    elements = build_elements(G, game_state)
    return elements, f"Remaining points: {game_state['remaining_points']}"


# -----------------------
# Run
# -----------------------

if __name__ == "__main__":
    app.run(debug=True)
