
import csv
from pathlib import Path
from array import array
from collections import Counter
import matplotlib.pyplot as plt

# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "Datasets"
RESULT_DIR = BASE_DIR / "results" / "eda"

RESULT_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "DBLP": DATASET_DIR / "com-dblp.ungraph.txt",
    "Amazon": DATASET_DIR / "com-amazon.ungraph.txt"
}


# ==========================================
# READ EDGE FROM DATASET
# ==========================================

def read_edges(filename):

    with open(filename, "r", encoding="utf-8") as file:

        for line in file:

            if line.startswith("#"):
                continue

            parts = line.split()

            if len(parts) < 2:
                continue

            try:
                u = int(parts[0])
                v = int(parts[1])

                yield u, v

            except ValueError:
                continue


# ==========================================
# UNION FIND (CONNECTED COMPONENTS)
# ==========================================

def find(parent, node):

    root = node

    while parent[root] >= 0:
        root = parent[root]

    while node != root:

        next_node = parent[node]
        parent[node] = root
        node = next_node

    return root


def union(parent, u, v):

    root_u = find(parent, u)
    root_v = find(parent, v)

    if root_u == root_v:
        return

    # Union by size
    if parent[root_u] > parent[root_v]:
        root_u, root_v = root_v, root_u

    parent[root_u] += parent[root_v]
    parent[root_v] = root_u


# ==========================================
# ANALYZE ONE DATASET
# ==========================================

def analyze_dataset(name, filename):

    print("\n====================================")
    print("ANALYZING:", name)
    print("====================================")

    if not filename.exists():
        print("Dataset not found:", filename)
        return None

    # First pass: find maximum node ID and count edges
    max_node_id = -1
    edge_count = 0

    for u, v in read_edges(filename):

        max_node_id = max(max_node_id, u, v)
        edge_count += 1

    if max_node_id < 0:
        print("No valid edges found.")
        return None

    # Arrays indexed by original node ID
    degrees = array("I", [0]) * (max_node_id + 1)
    parent = array("i", [-1]) * (max_node_id + 1)

    # Second pass: calculate degrees and components
    for u, v in read_edges(filename):

        degrees[u] += 1
        degrees[v] += 1

        union(parent, u, v)

    # Only nodes appearing in an edge are counted
    active_degrees = [
        degrees[node]
        for node in range(max_node_id + 1)
        if degrees[node] > 0
    ]

    node_count = len(active_degrees)

    if node_count == 0:
        print("No active nodes found.")
        return None

    # Basic statistics
    total_degree = sum(active_degrees)

    average_degree = total_degree / node_count
    maximum_degree = max(active_degrees)
    minimum_degree = min(active_degrees)

    density = (
        (2 * edge_count) / (node_count * (node_count - 1))
        if node_count > 1 else 0
    )

    # Count connected components
    components = sum(
        1
        for node in range(max_node_id + 1)
        if degrees[node] > 0 and parent[node] < 0
    )

    # Degree distribution
    degree_frequency = Counter(active_degrees)

    # ======================================
    # PRINT RESULTS
    # ======================================

    print("Dataset:", name)
    print("Number of Nodes:", node_count)
    print("Number of Edges:", edge_count)
    print("Maximum Node ID:", max_node_id)
    print("Average Degree:", round(average_degree, 4))
    print("Minimum Degree:", minimum_degree)
    print("Maximum Degree:", maximum_degree)
    print("Network Density:", f"{density:.10f}")
    print("Connected Components:", components)

    # ======================================
    # SAVE DEGREE DISTRIBUTION
    # ======================================

    degree_file = RESULT_DIR / f"{name.lower()}_degree_distribution.csv"

    with open(degree_file, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow(["Degree", "Frequency"])

        for degree, frequency in sorted(degree_frequency.items()):
            writer.writerow([degree, frequency])

    # ======================================
    # GENERATE DEGREE DISTRIBUTION GRAPH
    # ======================================

    degrees_sorted = sorted(degree_frequency.keys())
    frequencies = [
        degree_frequency[d]
        for d in degrees_sorted
    ]

    plt.figure(figsize=(9, 6))

    plt.loglog(
        degrees_sorted,
        frequencies,
        marker="o",
        linestyle="none",
        markersize=4
    )

    plt.title(f"{name} Network Degree Distribution")
    plt.xlabel("Node Degree (log scale)")
    plt.ylabel("Number of Nodes (log scale)")
    plt.grid(True, which="both", linestyle="--", alpha=0.4)

    plt.tight_layout()

    graph_file = RESULT_DIR / f"{name.lower()}_degree_distribution.png"

    plt.savefig(graph_file, dpi=300)
    plt.close()

    # Return summary
    return {
        "Dataset": name,
        "Nodes": node_count,
        "Edges": edge_count,
        "Average Degree": round(average_degree, 4),
        "Minimum Degree": minimum_degree,
        "Maximum Degree": maximum_degree,
        "Density": density,
        "Connected Components": components
    }


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    summaries = []

    for name, filename in DATASETS.items():

        result = analyze_dataset(name, filename)

        if result is not None:
            summaries.append(result)

    # Save combined summary
    summary_file = RESULT_DIR / "eda_summary.csv"

    if summaries:

        with open(summary_file, "w", newline="") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=summaries[0].keys()
            )

            writer.writeheader()
            writer.writerows(summaries)

    print("\n====================================")
    print("EDA COMPLETED")
    print("====================================")

    print("Results saved in:", RESULT_DIR)


if __name__ == "__main__":
    main()
