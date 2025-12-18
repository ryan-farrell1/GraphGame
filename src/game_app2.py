import dash
from dash import Dash, html, dcc, Output, Input, State, no_update
import dash_cytoscape as cyto
import networkx as nx

from src.graph_data import (
    normalize_positions, 
    assign_node_owners, 
    assign_node_positions,
    assign_computer_points,
    compute_edge_winners,
    nodes_pos_dict_from_graph,
    nodes_pos_from_cytoscape,
    update_nodes_from_cytoscape,
    node_positions_assigned
)
from src.cyto_graph import nx_to_cytoscape_elements, base_stylesheet

game_intro = """
Hello! Welcome to Graph Game. This is a simple game I've been thinking about. See if you can beat the computer. Good Luck.
"""

game_rules = """
Game Rules: A graph is randomly generated and its nodes are split between you (red) and the computer (blue). Each player
gets 6 points to distribute amongst their nodes as they like. The goal of the game is to use your points to influence and
win edges. A node's 'influence' on an edge is defined to be '# points on node' / 'degree of the node' (degree is the number
of edges connected to the node). Whichever player has a higher influence over an edge wins it. Whoever wins the most edges wins.
"""

app = Dash(__name__)

# Setup graph
G = nx.erdos_renyi_graph(n=9, p=0.5)
pos = normalize_positions(nx.spring_layout(G))
assign_node_owners(G)
assign_node_positions(G, pos)

for v in G.nodes:
    G.nodes[v]["points"] = 0

TOTAL_POINTS = 6
remaining_points = TOTAL_POINTS
result_text = ""
game_over = False

elements = nx_to_cytoscape_elements(G)

app.layout = html.Div(
    style={
        "display": "flex",
        "flexDirection": "column",
        "alignItems": "center",
        "justifyContent": "flex-start",
        "minHeight": "100vh",
        "padding": "20px",
        "background-color": "#81b4d6"
    },
    children=[
        html.H1("Graph Game", style={"marginBottom": "20px"}),

        html.P(game_intro, style={"fontSize": "14px", "width": "80vw","maxWidth": "800px", "textAlign": "justify", "marginBottom": "20px"}),

        html.P(game_rules, style={"fontSize": "14px", "width": "80vw","maxWidth": "800px", "textAlign": "justify", "marginBottom": "20px"}),

        html.Div(
            style={
                "display": "flex",
                "gap": "15px",
                "marginBottom": "20px"
            },
            children=[
            html.Button("New Graph", id="reset_graph_button"),
            html.Button("New Position", id="reset_position_button"),
            html.Button("Reset Game", id="reset_game_button"),
            html.Div(
                id="result-display",
                style={"fontSize": "22px", "fontWeight": "bold", "marginTop": "15px"},
            ),
        ]),

        html.Div(
            style={
                "display": "flex",
                "gap": "15px",
                "marginBottom": "20px"
            },
            children=[
            html.Button(
                "Submit",
                id="submit_button",
                style={"marginTop": "10px", "fontSize": "16px"},
            ),

            html.Div(
                id="remaining-points-display",
                style={
                    "fontSize": "16px",
                    "fontWeight": "bold",
                    "marginTop": "10px",
                },
            ),
            dcc.RadioItems(
                id="point-mode",
                options=[
                    {"label": "Add points", "value": "add"},
                    {"label": "Remove points", "value": "remove"},
                ],
                value="add",
                inline=True,
                style={"marginTop": "10px", "fontSize": "16px"},
            ),
            html.Button(
                "Re-Center Graph",
                id="recenter-button",
                style={"marginTop": "10px", "fontSize": "16px"},
            ),

        ]),

        html.Div(
            style={
                "width": "80vw",
                "maxWidth": "800px",
                "aspectRatio": "1 / 1",
                "border": "3px solid #ddd",
                "border-color": "#000000",
                "background-color": "#eaebca"
            },
            children=[
            cyto.Cytoscape(
                id="cyto-graph",
                elements=elements,
                stylesheet=base_stylesheet(),
                layout={"name": "preset"},
                style={"width": "100%", "height": "100%"},
                userZoomingEnabled=False,
                userPanningEnabled=False
            )
        ]),
    ]
)

@app.callback(
    Output("cyto-graph", "elements"),
    Output("cyto-graph", "stylesheet"),
    Output("remaining-points-display", "children"),
    Output("result-display", "children"),
    Input("cyto-graph", "tapNodeData"),
    State("cyto-graph", "elements"),
    Input("point-mode", "value"),
    Input("reset_graph_button", "n_clicks"),
    Input("reset_position_button", "n_clicks"),
    Input("reset_game_button", "n_clicks"),
    Input("submit_button", "n_clicks"),
    Input("cyto-graph", "mouseoverEdgeData"),
    Input('recenter-button', 'n_clicks')
) # TODO - Add button to re-normalize graph positioning on screen
def update_graph(tap, current_elements, mode, reset_graph, reset_pos, reset_game, submit, hover_edge, recenter):
    global G, remaining_points, result_text, game_over

    if current_elements: # Updating node positions from user movements
        update_nodes_from_cytoscape(G, current_elements)

    stylesheet = base_stylesheet()
    show_computer_points = False

    ctx = dash.callback_context
    if not ctx.triggered:
        # SAFE default return
        points_text = f"Remaining points: {remaining_points}"
        return nx_to_cytoscape_elements(G, show_computer_points), stylesheet, points_text, result_text

    trigger_full = ctx.triggered[0]["prop_id"]
    trigger = trigger_full.split(".")[0]
    show_computer_points = trigger == "submit_button"

    # --------------------
    # RESET GRAPH
    # --------------------
    if trigger == "reset_graph_button":
        G = nx.erdos_renyi_graph(n=9, p=0.5)
        pos = normalize_positions(nx.spring_layout(G))
        assign_node_owners(G)
        assign_node_positions(G, pos)

        for v in G.nodes:
            G.nodes[v]["points"] = 0

        remaining_points = TOTAL_POINTS
        result_text = ""
        game_over = False

    # --------------------
    # RESET OWNERS / POSITIONS
    # --------------------
    elif trigger == "reset_position_button":
        game_over = False
        assign_node_owners(G)
        result_text = ""
        for v in G.nodes:
            G.nodes[v]["points"] = 0
        
        remaining_points = TOTAL_POINTS
        
        for u, v in G.edges():
            if "winner" in G.edges[u, v]:
                del G.edges[u, v]["winner"]

    # --------------------
    # RESET GAME
    # --------------------
    elif trigger == "reset_game_button":
        game_over = False
        result_text = ""
        for v in G.nodes:
            G.nodes[v]["points"] = 0
        
        remaining_points = TOTAL_POINTS
        
        for u, v in G.edges():
            if "winner" in G.edges[u, v]:
                del G.edges[u, v]["winner"]

    # --------------------
    # NODE CLICK
    # --------------------
    elif trigger_full == "cyto-graph.tapNodeData" and tap is not None:
        v = int(tap["id"])
        node = G.nodes[v]

        if node["owner"] == "user":
            if mode == "add" and remaining_points > 0:
                node["points"] += 1
                remaining_points -= 1

            elif mode == "remove" and node["points"] > 0:
                node["points"] -= 1
                remaining_points += 1

        stylesheet.append(
            {
                "selector": f'node[id = "{tap["id"]}"]',
                "style": {
                    "border-width": 4,
                    "border-color": "orange",
                },
            }
        )
    # --------------------
    # SUBMIT
    # --------------------
    elif trigger == "submit_button":
        # Assign random points to computer nodes
        assign_computer_points(G, TOTAL_POINTS)
        game_over = True

        # Compute edge influence + winners
        user_edges, computer_edges = compute_edge_winners(G)
        
        if user_edges > computer_edges:
            result_text = f"You win! ({user_edges}–{computer_edges})"
        elif computer_edges > user_edges:
            result_text = f"Computer wins! ({computer_edges}–{user_edges})"
        else:
            result_text = f"It's a tie! ({user_edges}–{computer_edges})"

    # --------------------
    # RECENTER GRAPH
    # --------------------
    elif trigger == "recenter-button":
        update_nodes_from_cytoscape(G, current_elements)
        curr_pos = nodes_pos_from_cytoscape(G, current_elements)
        norm_pos = normalize_positions(curr_pos)
        assign_node_positions(G, norm_pos)

    # --------------------
    # ALWAYS RETURN
    # --------------------
    hover_edge_id = None
    if trigger_full == "cyto-graph.mouseoverEdgeData" and hover_edge is not None and game_over:
        hover_edge_id = hover_edge.get("id", None)
    elements = nx_to_cytoscape_elements(G, show_computer_points, hover_edge_id)
    points_text = f"Remaining points: {remaining_points}"
    return elements, stylesheet, points_text, result_text


if __name__ == "__main__":
    app.run(debug=True)