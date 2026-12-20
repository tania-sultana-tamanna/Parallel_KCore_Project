
#include <iostream>
#include <fstream>
#include <string>
#include <sstream>
#include <vector>
#include <algorithm>
#include <unordered_set>
#include <omp.h>
#include <chrono>

using namespace std;
using namespace chrono;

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

    // STEP 2: Find unique nodes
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

    vector<int> nodes(unique_nodes.begin(), unique_nodes.end());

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
    cout << "Original Nodes: " << nodes.size() << endl;
    cout << "Original Edges: " << edge_count << endl;

    // STEP 4: Get k and thread count
    int k, num_threads;

    cout << "\nEnter k value: ";
    cin >> k;

    cout << "Enter number of threads (1, 2, 4, or 8): ";
    cin >> num_threads;

    if (k < 1 ||
        (num_threads != 1 && num_threads != 2 &&
         num_threads != 4 && num_threads != 8)) {

        cout << "Invalid input!" << endl;
        return 1;
    }

    omp_set_dynamic(0);
    omp_set_num_threads(num_threads);

    // STEP 5: START TIMER
    auto start = high_resolution_clock::now();

    // STEP 6: Calculate initial degrees
    vector<int> degree(num_nodes, 0);

    #pragma omp parallel for
    for (int i = 0; i < (int)nodes.size(); i++) {

        int node = nodes[i];
        degree[node] = adj[node].size();
    }

    // STEP 7: Initialize removed array
    vector<char> removed(num_nodes, 0);

    int remaining_nodes = nodes.size();

    int iteration = 0;

    // STEP 8: Parallel batch-removal algorithm
    while (true) {

        vector<int> current_batch;

        #pragma omp parallel
        {
            vector<int> local_batch;

            #pragma omp for nowait
            for (int i = 0; i < (int)nodes.size(); i++) {

                int node = nodes[i];

                if (!removed[node] && degree[node] < k) {
                    local_batch.push_back(node);
                }
            }

            #pragma omp critical
            {
                current_batch.insert(
                    current_batch.end(),
                    local_batch.begin(),
                    local_batch.end()
                );
            }
        }

        if (current_batch.empty()) {
            break;
        }

        iteration++;

        #pragma omp parallel for
        for (int i = 0; i < (int)current_batch.size(); i++) {
            removed[current_batch[i]] = 1;
        }

        remaining_nodes -= current_batch.size();

        #pragma omp parallel for
        for (int i = 0; i < (int)current_batch.size(); i++) {

            int node = current_batch[i];

            for (int neighbor : adj[node]) {

                if (!removed[neighbor]) {

                    #pragma omp atomic update
                    degree[neighbor]--;
                }
            }
        }
    }

    // STEP 9: Count remaining nodes
    int final_remaining = 0;

    #pragma omp parallel for reduction(+:final_remaining)
    for (int i = 0; i < (int)nodes.size(); i++) {

        int node = nodes[i];

        if (!removed[node]) {
            final_remaining++;
        }
    }

    remaining_nodes = final_remaining;

    // STEP 10: STOP TIMER
    auto stop = high_resolution_clock::now();

    double execution_time =
        duration<double, milli>(stop - start).count();

    // STEP 11: Display results
    cout << "\n========== PARALLEL K-CORE RESULTS =========="
         << endl;

    cout << "Selected k: " << k << endl;

    cout << "Number of Threads: "
         << num_threads << endl;

    cout << "Original Nodes: "
         << nodes.size() << endl;

    cout << "Original Edges: "
         << edge_count << endl;

    cout << "Iterations: "
         << iteration << endl;

    cout << "Removed Nodes: "
         << nodes.size() - remaining_nodes << endl;

    cout << "Remaining Nodes in "
         << k << "-Core: "
         << remaining_nodes << endl;

    cout << "Execution Time: "
         << execution_time << " ms" << endl;

    cout << "============================================="
         << endl;

    return 0;
}
