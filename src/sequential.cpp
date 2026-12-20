

#include <iostream>
#include <fstream>
#include <string>
#include <sstream>
#include <vector>
#include <algorithm>
#include <unordered_set>
#include <queue>
#include <chrono>

using namespace std;

int main() {

    // STEP 1: Load DBLP dataset
    string filename = "Datasets/com-amazon.ungraph.txt";
    ifstream file(filename);

    if (!file.is_open()) {
        cout << "Error: Cannot open dataset!" << endl;
        return 1;
    }

    string line;
    int u, v;
    int max_node_id = -1;

    unordered_set<int> unique_nodes;

    // STEP 2: Find unique nodes and maximum ID
    while (getline(file, line)) {

        if (line.empty() || line[0] == '#')
            continue;

        stringstream ss(line);

        if (!(ss >> u >> v))
            continue;

        max_node_id = max(max_node_id, max(u, v));

        unique_nodes.insert(u);
        unique_nodes.insert(v);
    }

    file.close();

    int num_nodes = max_node_id + 1;

    // STEP 3: Build adjacency list
    vector<vector<int>> adj(num_nodes);

    file.open(filename);

    if (!file.is_open()) {
        cout << "Error reopening dataset!" << endl;
        return 1;
    }

    int edge_count = 0;

    while (getline(file, line)) {

        if (line.empty() || line[0] == '#')
            continue;

        stringstream ss(line);

        if (!(ss >> u >> v))
            continue;

        adj[u].push_back(v);
        adj[v].push_back(u);

        edge_count++;
    }

    file.close();

    cout << "DBLP Graph Loaded Successfully!" << endl;
    cout << "Actual Nodes: " << unique_nodes.size() << endl;
    cout << "Total Edges: " << edge_count << endl;

    // STEP 4: Select k value
    int k;

    cout << "\nEnter k value: ";
    cin >> k;

    if (k < 1) {
        cout << "k must be at least 1!" << endl;
        return 1;
    }

    // START TIMER: K-core computation
    auto start = chrono::high_resolution_clock::now();

    // STEP 5: Calculate initial degrees
    vector<int> degree(num_nodes);

    for (int i = 0; i < num_nodes; i++) {
        degree[i] = adj[i].size();
    }

    // STEP 6: Initialize removed and queued arrays
    vector<bool> removed(num_nodes, false);
    vector<bool> in_queue(num_nodes, false);

    queue<int> q;

    // STEP 7: Add nodes with degree < k to queue
    for (int node : unique_nodes) {

        if (degree[node] < k) {
            q.push(node);
            in_queue[node] = true;
        }
    }

    // STEP 8: Sequential k-core decomposition
    int removed_count = 0;

    while (!q.empty()) {

        int current = q.front();
        q.pop();

        if (removed[current])
            continue;

        removed[current] = true;
        removed_count++;

        for (int neighbor : adj[current]) {

            if (!removed[neighbor]) {

                degree[neighbor]--;

                if (degree[neighbor] < k &&
                    !in_queue[neighbor]) {

                    q.push(neighbor);
                    in_queue[neighbor] = true;
                }
            }
        }
    }

    // STEP 9: Count remaining nodes
    int remaining_nodes = 0;

    for (int node : unique_nodes) {

        if (!removed[node]) {
            remaining_nodes++;
        }
    }

    // STOP TIMER
    auto stop = chrono::high_resolution_clock::now();

    double execution_time =
        chrono::duration<double, milli>(stop - start).count();

    // STEP 10: Display results
    cout << "\n========== K-CORE RESULTS ==========" << endl;

    cout << "Selected k: " << k << endl;

    cout << "Original Nodes: "
         << unique_nodes.size() << endl;

    cout << "Original Edges: "
         << edge_count << endl;

    cout << "Removed Nodes: "
         << removed_count << endl;

    cout << "Remaining Nodes in "
         << k << "-Core: "
         << remaining_nodes << endl;

    cout << "Execution Time: "
         << execution_time << " ms" << endl;

    cout << "===================================" << endl;

    return 0;
}
