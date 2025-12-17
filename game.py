import random
import json

import networkx as nx
import plotly.graph_objects as go

from dash import Dash, dcc, html, Input, Output, State, ALL


# -----------------------------
# Game setup helpers
# -----------------------------

def new_game(n=8, p=0.4):
    G = nx.erdos_renyi_graph(n, p, seed=1)
    nodes = list(G.nodes())
    random.shuffle(nodes)

    half = n // 2
    for v in nodes[:half]:
        G.nodes[v]["owner"] = "user"
        G.nodes[v]["points"] = 0
    for v in nodes[half:]:
        G.nodes[v]["owner"] = "computer"
        G.nodes[v]["points"] = 0

    return G


def score_edges(G):
    for u, v in G.edges():
        iu = G.nodes[u]["points"] / G.degree(u)
        iv = G.nodes[v]["points"] / G.degree(v)

        if iu > iv:
            G.edges[u, v]["winner"] = G.nodes[u]["owner"]
        elif iv > iu:
            G.edges[u, v]["winner"] = G.nodes[v]["owner"]
        else:
            G.edges[u, v]["winner"] = "tie"


def make_figure(G):
    pos = nx.spring_layout(G, seed=2)

    # ---- edges ----
    edge_x, edge_y, edge_colors = [], [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

        w = G.edges[u, v].get("winner", "tie")
        edge_colors.append(
            "blue" if w == "user" else "red" if w == "computer" else "#aaa"
        )

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(width=2, color="#aaa"),
        hoverinfo="none",
    )

    # ---- nodes ----
    node_x, node_y, node_color, node_size, text = [], [], [], [], []

    for v in G.nodes():
        x, y = pos[v]
        node_x.append(x)
        node_y.append(y)

        owner = G.nodes[v]["owner"]
        pts = G.nodes[v]["points"]

        node_color.append("cornflowerblue" if owner == "user" else "salmon")
        node_size.append(10 + 4 * pts)
        text.append(f"Node {v}<br>Points: {pts}")

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers",
        marker=dict(size=node_size, color=node_color, line=dict(width=1)),
        text=text,
        hoverinfo="text",
    )

    return go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            showlegend=False,
            margin=dict(l=10, r=10, b=10, t=10),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                scaleanchor="x",
                scaleratio=1,
            ),
        ),
    )


# -----------------------------
# Dash app
# -----------------------------

app = Dash(__name__)

app.layout = html.Div(
    [
        dcc.Store(id="game-state"),

        html.H2("Graph Influence Game"),

        html.Div(
            [
                dcc.Graph(
                    id="graph",
                    style={"width": "600px", "height": "600px"},
                ),

                html.Div(
                    [
                        html.H4("Your Nodes"),
                        html.Div(id="controls"),
                        html.Button("Reveal", id="reveal"),
                    ],
                    style={"width": "250px", "marginLeft": "20px"},
                ),
            ],
            style={"display": "flex"},
        ),
    ]
)


# -----------------------------
# Callbacks
# -----------------------------

@app.callback(
    Output("game-state", "data"),
    Input("graph", "id"),
)
def init_game(_):
    G = new_game()
    return nx.node_link_data(G)


@app.callback(
    Output("controls", "children"),
    Input("game-state", "data"),
)
def build_controls(data):
    G = nx.node_link_graph(data)
    controls = []

    for v in G.nodes():
        if G.nodes[v]["owner"] == "user":
            controls.append(
                html.Div(
                    [
                        html.Label(f"Node {v}"),
                        dcc.Input(
                            id={"type": "points", "node": v},
                            type="number",
                            min=0,
                            value=0,
                        ),
                    ]
                )
            )

    return controls


@app.callback(
    Output("graph", "figure"),
    Input("game-state", "data"),
)
def update_graph(data):
    G = nx.node_link_graph(data)
    return make_figure(G)


@app.callback(
    Output("game-state", "data", allow_duplicate=True),
    Input("reveal", "n_clicks"),
    State({"type": "points", "node": ALL}, "value"),
    State({"type": "points", "node": ALL}, "id"),
    State("game-state", "data"),
    prevent_initial_call=True,
)
def reveal(_, values, ids, data):
    G = nx.node_link_graph(data)

    # user allocation
    for val, id_ in zip(values, ids):
        G.nodes[id_["node"]]["points"] = val or 0

    # computer random allocation
    comp_nodes = [v for v in G.nodes() if G.nodes[v]["owner"] == "computer"]
    total = 2 * len(G.nodes())
    for _ in range(total):
        G.nodes[random.choice(comp_nodes)]["points"] += 1

    score_edges(G)
    return nx.node_link_data(G)


# -----------------------------
# Run
# -----------------------------

if __name__ == "__main__":
    app.run(debug=True)
