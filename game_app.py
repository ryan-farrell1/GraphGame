import dash
from dash import Dash, html, dcc, Output, Input, State, callback_context
import plotly.graph_objects as go
import networkx as nx

from graph_data import (
    normalize_positions,
    assign_node_owners,
    assign_node_positions,
    make_graph_plot_highlighted,
)

app = Dash(__name__)

# Setup
G = nx.erdos_renyi_graph(n=9, p=0.5)
pos = normalize_positions(nx.spring_layout(G))
assign_node_owners(G)
assign_node_positions(G, pos)

# Initialize node/graph points
G["user points"] = 6
for node in G.nodes:
    G.nodes[node]["points"] = 0

# Initial figure
fig = make_graph_plot_highlighted(G)

# Layout
app.layout = html.Div(
    [
        html.H1("Graph Game", style={"text-align": "center"}),

        html.Div(
            [
                html.Button("New Graph", id="reset_graph_button", n_clicks=0),
                html.Button("New Position", id="reset_position_button", n_clicks=0),
            ]
        ),

        html.Br(),

        html.Div(
            id="point-display",
            children="Remaining Points: 6",
            style={"font-weight": "bold"},
        ),

        html.Br(),

        html.Div(
            [
                html.Button("-", id="add_point_button", n_clicks=0),
                html.Button("+", id="subtract_point_button", n_clicks=0),
            ]
        ),

        dcc.Graph(
            id="graph_plot",
            figure=fig,
            clear_on_unhover=True,
        ),

        html.Div(
            id="node-control-panel",
            style={"position": "absolute", "display": "none"},
        ),
    ]
)


@app.callback(
    Output("graph_plot", "figure"),
    [
        Input("graph_plot", "hoverData"),
        Input("graph_plot", "clickData"),
        Input("reset_graph_button", "n_clicks"),
        Input("reset_position_button", "n_clicks"),
    ],
    State("graph_plot", "figure"),
)
def update_graph_on_hover_click(
    hoverData,
    clickData,
    reset_graph,
    reset_pos,
    fig,
):
    ctx = callback_context
    triggered_id = (
        ctx.triggered[0]["prop_id"].split(".")[0]
        if ctx.triggered
        else None
    )

    global G

    if triggered_id == "reset_graph_button":
        G = nx.erdos_renyi_graph(n=9, p=0.5)
        pos = normalize_positions(nx.spring_layout(G))
        assign_node_owners(G)
        assign_node_positions(G, pos)
        for node in G.nodes:
            G.nodes[node]["points"] = 0

    elif triggered_id == "reset_position_button":
        pos = normalize_positions(nx.spring_layout(G))
        assign_node_positions(G, pos)

    highlighted_nodes = set()

    if hoverData:
        node_id = hoverData["points"][0]["text"]
        highlighted_nodes.add(node_id)

    if clickData:
        node_id = clickData["points"][0]["text"]
        highlighted_nodes.add(node_id)

    fig = make_graph_plot_highlighted(G, highlight_nodes=highlighted_nodes)
    return fig


if __name__ == "__main__":
    app.run(debug=True)
