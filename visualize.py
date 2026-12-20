
import csv
import random
import re
from pathlib import Path
from collections import Counter, deque

import networkx as nx
import plotly.graph_objects as go
import plotly.express as px


# ==========================================
# PROJECT PATHS AND SETTINGS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASETS = {
    "DBLP": {
        "edge_file": BASE_DIR / "Datasets" / "com-dblp.ungraph.txt",
        "core_file": BASE_DIR / "results" / "eda" / "dblp_core_numbers.csv",
        "network_output": BASE_DIR / "results" / "visualizations" / "dblp_network.html",
        "distribution_output": BASE_DIR / "results" / "visualizations" / "dblp_core_distribution.html"
    },

    "Amazon": {
        "edge_file": BASE_DIR / "Datasets" / "com-amazon.ungraph.txt",
        "core_file": BASE_DIR / "results" / "eda" / "amazon_core_numbers.csv",
        "network_output": BASE_DIR / "results" / "visualizations" / "amazon_network.html",
        "distribution_output": BASE_DIR / "results" / "visualizations" / "amazon_core_distribution.html"
    }
}

SAMPLE_SIZE = 1000
RANDOM_SEED = 42


# ==========================================
# LOAD CORE NUMBERS
# ==========================================

def normalize_column(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def load_core_numbers(file_path):

    core_numbers = {}

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"No CSV header found in {file_path}")

        columns = {
            normalize_column(name): name
            for name in reader.fieldnames
        }

        node_column = None
        core_column = None

        for key, original in columns.items():

            if key in ("nodeid", "node", "originalnodeid", "id"):
                node_column = original

            if key in ("corenumber", "core", "coreness"):
                core_column = original

        if node_column is None or core_column is None:
            raise ValueError(
                f"Could not identify node/core columns in {file_path}. "
                f"Found columns: {reader.fieldnames}"
            )

        for row in reader:

            node = int(row[node_column])
            core = int(row[core_column])

            core_numbers[node] = core

    print(f"Loaded core numbers: {len(core_numbers)}")

    return core_numbers


# ==========================================
# LOAD GRAPH AS ADJACENCY LIST
# ==========================================

def load_graph(edge_file):

    adjacency = {}

    print("Loading graph edges...")

    with open(edge_file, "r", encoding="utf-8") as file:

        for line in file:

            line = line.strip()

            if not line or line.startswith("#"):
                continue

            parts = line.split()

            if len(parts) < 2:
                continue

            try:
                u = int(parts[0])
                v = int(parts[1])
            except ValueError:
                continue

            if u == v:
                continue

            adjacency.setdefault(u, []).append(v)
            adjacency.setdefault(v, []).append(u)

    print(f"Graph loaded: {len(adjacency)} nodes")

    return adjacency


# ==========================================
# SELECT A CONNECTED SAMPLE
# ==========================================

def select_connected_sample(adjacency, core_numbers, sample_size):

    available_nodes = [
        node for node in adjacency
        if node in core_numbers
    ]

    if not available_nodes:
        raise ValueError("No matching nodes found in the graph and core CSV.")

    # Find nodes with the highest core number.
    maximum_core = max(
        core_numbers[node] for node in available_nodes
    )

    highest_core_nodes = [
        node for node in available_nodes
        if core_numbers[node] == maximum_core
    ]

    # Select a high-core, high-degree starting node.
    random.seed(RANDOM_SEED)

    start_node = max(
        highest_core_nodes,
        key=lambda node: len(adjacency[node])
    )

    print(f"Maximum core number: {maximum_core}")
    print(f"Starting node: {start_node}")
    print(f"Starting node core number: {core_numbers[start_node]}")

    selected = {start_node}
    queue = deque([start_node])

    # Breadth-first search to collect connected nodes.
    while queue and len(selected) < sample_size:

        current = queue.popleft()

        neighbors = list(adjacency[current])

        # Visit lower-core neighbors first to include
        # different levels of the network.
        neighbors.sort(
            key=lambda node: (
                core_numbers.get(node, 0),
                -len(adjacency.get(node, []))
            )
        )

        for neighbor in neighbors:

            if neighbor not in selected and neighbor in core_numbers:

                selected.add(neighbor)
                queue.append(neighbor)

                if len(selected) >= sample_size:
                    break

    print(f"Connected sample selected: {len(selected)} nodes")

    return selected


# ==========================================
# CREATE NETWORK VISUALIZATION
# ==========================================

def create_network_visualization(
    dataset_name,
    adjacency,
    core_numbers,
    selected_nodes,
    output_file
):

    print("Building sampled network...")

    graph = nx.Graph()

    # Add sampled nodes with core number information.
    for node in selected_nodes:

        graph.add_node(
            node,
            core=core_numbers[node],
            degree=len(adjacency[node])
        )

    # Add edges only between selected nodes.
    for node in selected_nodes:

        for neighbor in adjacency[node]:

            if neighbor in selected_nodes and node < neighbor:
                graph.add_edge(node, neighbor)

    print(f"Visualization nodes: {graph.number_of_nodes()}")
    print(f"Visualization edges: {graph.number_of_edges()}")

    if graph.number_of_edges() == 0:
        raise ValueError("No edges found in the selected network.")

    print("Calculating node positions...")

    positions = nx.spring_layout(
        graph,
        seed=RANDOM_SEED,
        k=0.25,
        iterations=50
    )

    # Create edge coordinates.
    edge_x = []
    edge_y = []

    for u, v in graph.edges():

        x0, y0 = positions[u]
        x1, y1 = positions[v]

        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(width=0.6, color="rgba(120,120,120,0.25)"),
        hoverinfo="none",
        name="Connections"
    )

    # Node information.
    node_x = []
    node_y = []
    node_colors = []
    node_hover = []
    node_sizes = []

    for node in graph.nodes():

        x, y = positions[node]

        core = core_numbers[node]
        degree = len(adjacency[node])

        node_x.append(x)
        node_y.append(y)
        node_colors.append(core)

        node_sizes.append(
            min(5 + degree * 0.15, 12)
        )

        node_hover.append(
            f"Node ID: {node}<br>"
            f"Core Number: {core}<br>"
            f"Degree: {degree}"
        )

    minimum_core = min(node_colors)
    maximum_core = max(node_colors)

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers",
        hovertext=node_hover,
        hoverinfo="text",
        marker=dict(
            size=node_sizes,
            color=node_colors,
            colorscale="Viridis",
            cmin=minimum_core,
            cmax=maximum_core if maximum_core > minimum_core else minimum_core + 1,
            colorbar=dict(
                title=dict(text="Core Number"),
                thickness=18,
                len=0.75,
                x=1.02
            ),
            line=dict(width=0.5, color="white"),
            showscale=True
        ),
        name="Nodes"
    )

    fig = go.Figure(
        data=[edge_trace, node_trace]
    )

    fig.update_layout(
        title=dict(
            text=f"{dataset_name} Connected Network (Colored by Core Number)",
            x=0.5
        ),
        showlegend=False,
        hovermode="closest",
        plot_bgcolor="#EAF2F8",
        paper_bgcolor="white",
        margin=dict(l=20, r=100, t=70, b=20),
        height=800,
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False
        )
    )

    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig.write_html(str(output_file))

    print(f"Network visualization saved: {output_file}")


# ==========================================
# CREATE FULL CORE DISTRIBUTION CHART
# ==========================================

def create_core_distribution(
    dataset_name,
    core_numbers,
    output_file
):

    distribution = Counter(core_numbers.values())

    cores = sorted(distribution.keys())
    counts = [distribution[core] for core in cores]

    df = {
        "Core Number": cores,
        "Number of Nodes": counts
    }

    fig = px.bar(
        df,
        x="Core Number",
        y="Number of Nodes",
        title=f"{dataset_name} Full Core Number Distribution",
        labels={
            "Core Number": "Core Number",
            "Number of Nodes": "Number of Nodes"
        },
        color="Number of Nodes",
        color_continuous_scale="Viridis"
    )

    fig.update_layout(
        height=600,
        plot_bgcolor="white",
        paper_bgcolor="white",
        title_x=0.5,
        xaxis=dict(dtick=1),
        coloraxis_showscale=False
    )

    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig.write_html(str(output_file))

    print(f"Core distribution saved: {output_file}")


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    for dataset_name, paths in DATASETS.items():

        print("\n====================================")
        print(f"VISUALIZING: {dataset_name}")
        print("====================================")

        adjacency = load_graph(paths["edge_file"])

        core_numbers = load_core_numbers(paths["core_file"])

        selected_nodes = select_connected_sample(
            adjacency,
            core_numbers,
            SAMPLE_SIZE
        )

        create_network_visualization(
            dataset_name,
            adjacency,
            core_numbers,
            selected_nodes,
            paths["network_output"]
        )

        # This chart uses every node, not just the sample.
        create_core_distribution(
            dataset_name,
            core_numbers,
            paths["distribution_output"]
        )

        print(f"\n{dataset_name} visualization completed!")

    print("\n====================================")
    print("ALL VISUALIZATIONS COMPLETED!")
    print("====================================")


if __name__ == "__main__":
    main()
