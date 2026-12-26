# Parallel k-core decomposition (OpenMP)

Sequential (Batagelj–Zaveršnik) and parallel level-synchronous core decomposition, with an interactive dashboard.

## Run
1. Put `com-dblp.ungraph.txt` and `com-amazon.ungraph.txt` (from https://snap.stanford.edu/data/) in `Datasets/`.
2. `pip install -r requirements.txt`
3. `python eda.py`, then compile and run `src/core_numbers.cpp` if `results/eda` is missing.
4. `streamlit run Dashboard/app.py` (needs `g++` with OpenMP on PATH).

Command line: `g++ -O3 -std=c++17 -fopenmp src/kcore.cpp -o kcore`, then
`./kcore Datasets/com-dblp.ungraph.txt 10 0 1 2 4 8` (0 = sequential).

## Data
| Graph | Nodes | Edges | Max core |
|---|---|---|---|
| DBLP | 317,080 | 1,049,866 | 113 |
| Amazon | 334,863 | 925,872 | 6 |
