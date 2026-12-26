// Usage: kcore <edgelist> <runs> <threads...>   Prints CSV. Threads 0 = sequential (Batagelj-Zaversnik).
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <unordered_map>
#include <vector>
#include <omp.h>
using namespace std;
using Graph = vector<vector<int>>;

Graph load(const char* path) {
    ifstream f(path);
    if (!f) { fprintf(stderr, "Cannot open %s\n", path); exit(1); }
    unordered_map<long long, int> id;
    Graph g; string line; long long a, b;
    auto get = [&](long long x) {
        auto r = id.emplace(x, (int)g.size());
        if (r.second) g.emplace_back();
        return r.first->second;
    };
    while (getline(f, line)) {
        if (line.empty() || line[0] == '#' || sscanf(line.c_str(), "%lld %lld", &a, &b) != 2 || a == b) continue;
        int u = get(a), v = get(b);
        g[u].push_back(v); g[v].push_back(u);
    }
    for (auto& n : g) { sort(n.begin(), n.end()); n.erase(unique(n.begin(), n.end()), n.end()); }
    return g;
}

vector<int> sequential(const Graph& g) {
    int n = g.size(), md = 0;
    vector<int> d(n), pos(n), vert(n);
    for (int i = 0; i < n; i++) md = max(md, d[i] = g[i].size());
    vector<int> bin(md + 2, 0);
    for (int x : d) bin[x + 1]++;
    for (int i = 1; i <= md + 1; i++) bin[i] += bin[i - 1];
    vector<int> next = bin;
    for (int v = 0; v < n; v++) { pos[v] = next[d[v]]++; vert[pos[v]] = v; }
    for (int i = 0; i < n; i++) {
        int v = vert[i];
        for (int u : g[v]) if (d[u] > d[v]) {
            int pw = bin[d[u]], w = vert[pw];
            swap(vert[pos[u]], vert[pw]); swap(pos[u], pos[w]);
            bin[d[u]]++; d[u]--;
        }
    }
    return d;
}

// Level-synchronous peeling: all vertices of the current level are removed in parallel waves.
vector<int> parallel(const Graph& g, int threads) {
    int n = g.size();
    vector<atomic<int>> d(n);
    vector<int> core(n, -1), alive(n);
    for (int i = 0; i < n; i++) { d[i] = g[i].size(); alive[i] = i; }
    while (!alive.empty()) {
        int k = n;
        for (int v : alive) k = min(k, d[v].load(memory_order_relaxed));
        vector<int> front, rest;
        for (int v : alive) if (d[v] <= k) front.push_back(v);
        while (!front.empty()) {
            vector<int> next;
            #pragma omp parallel num_threads(threads) if(front.size() > 256)
            {
                vector<int> local;
                #pragma omp for schedule(dynamic, 64) nowait
                for (int i = 0; i < (int)front.size(); i++) {
                    int v = front[i];
                    core[v] = k;
                    for (int u : g[v])
                        if (d[u].load(memory_order_relaxed) > k && d[u].fetch_sub(1) == k + 1)
                            local.push_back(u);
                }
                #pragma omp critical
                next.insert(next.end(), local.begin(), local.end());
            }
            front.swap(next);
        }
        for (int v : alive) if (core[v] < 0) rest.push_back(v);
        alive.swap(rest);
    }
    return core;
}

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "Usage: kcore <edgelist> <runs> <threads...>\n"); return 1; }
    Graph g = load(argv[1]);
    int runs = max(1, atoi(argv[2]));
    vector<int> truth = sequential(g);
    printf("threads,median_ms,min_ms,max_ms,max_core,correct\n");
    for (int a = 3; a < argc; a++) {
        int t = atoi(argv[a]);
        vector<double> ms; bool ok = true;
        for (int r = 0; r < runs; r++) {
            auto s = chrono::steady_clock::now();
            vector<int> c = t == 0 ? sequential(g) : parallel(g, t);
            ms.push_back(chrono::duration<double, milli>(chrono::steady_clock::now() - s).count());
            ok = ok && c == truth;
        }
        sort(ms.begin(), ms.end());
        double med = (ms[(runs - 1) / 2] + ms[runs / 2]) / 2;
        printf("%d,%.3f,%.3f,%.3f,%d,%d\n", t, med, ms.front(), ms.back(),
               truth.empty() ? 0 : *max_element(truth.begin(), truth.end()), (int)ok);
    }
}
