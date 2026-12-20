
#include <iostream>
#include <fstream>
#include <sstream>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <string>
#include <filesystem>

using namespace std;
namespace fs = std::filesystem;

void calculateCoreNumbers(const string& inputFile,
                          const string& datasetName) {

    cout << "\n====================================\n";
    cout << "Processing " << datasetName << "...\n";
    cout << "====================================\n";

    ifstream file(inputFile);

    if (!file.is_open()) {
        cerr << "ERROR: Cannot open file: "
             << inputFile << "\n";
        return;
    }

    // Step 1: Read the graph.
    // SNAP files contain comment/header lines starting with #.

    unordered_map<int, int> idToIndex;
    vector<int> originalIDs;
    vector<pair<int, int>> edges;

    string line;

    while (getline(file, line)) {

        if (line.empty() || line[0] == '#')
            continue;

        stringstream ss(line);

        int u, v;

        if (!(ss >> u >> v))
            continue;

        // Ignore self-loops.
        if (u == v)
            continue;

        if (idToIndex.find(u) == idToIndex.end()) {
            int index = (int)originalIDs.size();
            idToIndex[u] = index;
            originalIDs.push_back(u);
        }

        if (idToIndex.find(v) == idToIndex.end()) {
            int index = (int)originalIDs.size();
            idToIndex[v] = index;
            originalIDs.push_back(v);
        }

        edges.push_back({
            idToIndex[u],
            idToIndex[v]
        });
    }

    file.close();

    int n = (int)originalIDs.size();

    if (n == 0) {
        cerr << "ERROR: No graph data was loaded from "
             << inputFile << "\n";
        return;
    }

    // Step 2: Build adjacency list.

    vector<vector<int>> adj(n);

    for (const auto& edge : edges) {

        int u = edge.first;
        int v = edge.second;

        adj[u].push_back(v);
        adj[v].push_back(u);
    }

    // Step 3: Calculate original degrees.

    vector<int> originalDegree(n);

    for (int i = 0; i < n; i++) {
        originalDegree[i] = (int)adj[i].size();
    }

    // Step 4: Initialize degree array.

    vector<int> degree = originalDegree;

    int maxDegree = 0;

    for (int d : degree) {
        maxDegree = max(maxDegree, d);
    }

    // Step 5: Count vertices for each degree.

    vector<int> bin(maxDegree + 1, 0);

    for (int d : degree) {
        bin[d]++;
    }

    // Step 6: Calculate starting positions.

    int start = 0;

    for (int d = 0; d <= maxDegree; d++) {

        int count = bin[d];

        bin[d] = start;

        start += count;
    }

    // Step 7: Create sorted vertex ordering.

    vector<int> vert(n);
    vector<int> pos(n);

    for (int v = 0; v < n; v++) {

        pos[v] = bin[degree[v]];

        vert[pos[v]] = v;

        bin[degree[v]]++;
    }

    // Restore bin starting positions.

    for (int d = maxDegree; d >= 1; d--) {
        bin[d] = bin[d - 1];
    }

    bin[0] = 0;

    // Step 8: Batagelj-Zaversnik core decomposition.

    for (int i = 0; i < n; i++) {

        int v = vert[i];

        for (int u : adj[v]) {

            if (degree[u] > degree[v]) {

                int du = degree[u];

                int pu = pos[u];

                int pw = bin[du];

                int w = vert[pw];

                if (u != w) {

                    swap(vert[pu], vert[pw]);

                    pos[u] = pw;

                    pos[w] = pu;
                }

                bin[du]++;

                degree[u]--;
            }
        }
    }

    // Step 9: Calculate core number distribution.

    vector<int> coreCount(maxDegree + 1, 0);

    for (int c : degree) {
        coreCount[c]++;
    }

    // Step 10: Create output folder.

    fs::create_directories("results/eda");

    // Step 11: Save individual node core numbers.

    string nodeFile =
        "results/eda/" + datasetName + "_core_numbers.csv";

    ofstream nodeOut(nodeFile);

    nodeOut << "NodeID,OriginalDegree,CoreNumber\n";

    for (int i = 0; i < n; i++) {

        nodeOut << originalIDs[i] << ","
                << originalDegree[i] << ","
                << degree[i] << "\n";
    }

    nodeOut.close();

    // Step 12: Save core number distribution.

    string distributionFile =
        "results/eda/" + datasetName + "_core_distribution.csv";

    ofstream distributionOut(distributionFile);

    distributionOut << "CoreNumber,NumberOfNodes\n";

    for (int c = 0; c <= maxDegree; c++) {

        if (coreCount[c] > 0) {

            distributionOut << c << ","
                            << coreCount[c] << "\n";
        }
    }

    distributionOut.close();

    // Step 13: Display results.

    int maximumCore = *max_element(
        degree.begin(),
        degree.end()
    );

    cout << "\nDataset: " << datasetName << "\n";

    cout << "Number of Nodes: " << n << "\n";

    cout << "Number of Edges: " << edges.size() << "\n";

    cout << "Maximum Degree: " << maxDegree << "\n";

    cout << "Maximum Core Number: "
         << maximumCore << "\n";

    cout << "\nOutput files generated:\n";

    cout << nodeFile << "\n";

    cout << distributionFile << "\n";
}

int main() {

    calculateCoreNumbers(
        "Datasets/com-dblp.ungraph.txt",
        "dblp"
    );

    calculateCoreNumbers(
        "Datasets/com-amazon.ungraph.txt",
        "amazon"
    );

    cout << "\n====================================\n";
    cout << "CORE NUMBER CALCULATION COMPLETED!\n";
    cout << "====================================\n";

    return 0;
}

