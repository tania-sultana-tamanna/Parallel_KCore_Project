import io, os, subprocess
from collections import deque
from pathlib import Path
import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
FILES = {"DBLP": "dblp", "Amazon": "amazon", "LiveJournal": "lj"}
st.set_page_config(page_title="k-core explorer", layout="wide")


@st.cache_data(show_spinner="Loading graph…")
def load(key):
    edges = pd.read_csv(ROOT / "Datasets" / f"com-{key}.ungraph.txt", sep=r"\s+",
                        comment="#", names=["u", "v"])
    cores = pd.read_csv(ROOT / "results" / "eda" / f"{key}_core_numbers.csv")
    node = next(c for c in cores.columns if "node" in c.lower() or c.lower() == "id")
    core = next(c for c in cores.columns if "core" in c.lower())
    return edges, cores.set_index(node)[core]


@st.cache_data(show_spinner="Drawing sample…")
def draw(key, k, size):
    edges, core = load(key)
    keep = set(core[core >= k].index)
    e = edges[edges.u.isin(keep) & edges.v.isin(keep)]
    g = nx.from_pandas_edgelist(e, "u", "v")
    start = max(g, key=lambda n: (core[n], g.degree[n]))
    seen, queue = {start}, deque([start])
    while queue and len(seen) < size:
        for n in g[queue.popleft()]:
            if n not in seen and len(seen) < size:
                seen.add(n)
                queue.append(n)
    s = g.subgraph(seen)
    p = nx.spring_layout(s, seed=42)
    xs, ys = [], []
    for a, b in s.edges():
        xs += [p[a][0], p[b][0], None]
        ys += [p[a][1], p[b][1], None]
    fig = go.Figure([
        go.Scatter(x=xs, y=ys, mode="lines", hoverinfo="skip",
                   line=dict(width=0.5, color="rgba(128,128,128,0.35)")),
        go.Scatter(x=[p[n][0] for n in s], y=[p[n][1] for n in s], mode="markers",
                   text=[f"Node {n}<br>Core {core[n]}<br>Degree in {k}-core: {g.degree[n]}" for n in s],
                   hoverinfo="text",
                   marker=dict(size=8, color=[int(core[n]) for n in s], colorscale="Viridis",
                               showscale=True, colorbar=dict(title="Core")))])
    fig.update_layout(height=650, showlegend=False, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def benchmark(key, threads, runs):
    exe = ROOT / "build" / ("kcore.exe" if os.name == "nt" else "kcore")
    src = ROOT / "src" / "kcore.cpp"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        exe.parent.mkdir(exist_ok=True)
        subprocess.run(["g++", "-O3", "-std=c++17", "-fopenmp", str(src), "-o", str(exe)],
                       check=True, capture_output=True, text=True)
    out = subprocess.run([str(exe), str(ROOT / "Datasets" / f"com-{key}.ungraph.txt"), str(runs),
                          "0", *map(str, threads)], check=True, capture_output=True, text=True)
    return pd.read_csv(io.StringIO(out.stdout))


name = st.sidebar.selectbox("Dataset", list(FILES))
key = FILES[name]
st.title(f"k-core explorer: {name}")
if key == "lj":
    bench = st.container()
    st.info("LiveJournal is too large to draw here, so only the benchmark is available. "
            "Loading it can take several minutes.")
else:
    edges, core = load(key)
    explore, bench = st.tabs(["Explore cores", "Run benchmark"])

    with explore:
        top = int(core.max())
        k = st.slider("k", 1, top, min(2, top), key=f"k_{key}")
        keep = core[core >= k]
        kept_edges = (edges.u.map(core).ge(k) & edges.v.map(core).ge(k)).sum()
        a, b, c = st.columns(3)
        a.metric(f"Nodes in {k}-core", f"{len(keep):,}", f"{len(keep) / len(core):.1%} of graph", delta_color="off")
        b.metric("Edges in core", f"{kept_edges:,}")
        c.metric("Nodes peeled away", f"{len(core) - len(keep):,}")
        dist = core.value_counts().sort_index()
        fig = px.bar(x=dist.index, y=dist.values, log_y=True,
                     labels={"x": "Core number", "y": "Nodes (log scale)"})
        fig.update_traces(marker_color=["#0f766e" if x >= k else "#cbd5e1" for x in dist.index])
        st.plotly_chart(fig)
        size = st.select_slider("Nodes to draw", [100, 250, 500, 1000], 250)
        st.caption("A connected sample of the k-core, not the whole graph. Degrees in the sample can look lower than k.")
        st.plotly_chart(draw(key, k, size))
        st.download_button("Download node list", keep.to_csv(), f"{key}_{k}core.csv")

with bench:
    cpus = os.cpu_count() or 1
    options = sorted({1, 2, 4, 8, 16, cpus})
    threads = st.multiselect("Threads", options, [t for t in options if t <= cpus])
    runs = st.slider("Runs per setting", 3, 30, 10)
    st.caption(f"This machine has {cpus} logical CPUs. Times cover full core decomposition, not file loading.")
    if st.button("Run benchmark", type="primary", disabled=not threads):
        try:
            with st.spinner("Running…"):
                st.session_state[f"bench_{key}"] = benchmark(key, sorted(threads), runs)
        except FileNotFoundError:
            st.error("g++ was not found. Install it (MinGW-w64 on Windows) and add it to PATH.")
        except subprocess.CalledProcessError as err:
            st.error(err.stderr or "The benchmark program stopped unexpectedly.")
    df = st.session_state.get(f"bench_{key}")
    if df is not None:
        base = df.loc[df.threads == 0, "median_ms"].iloc[0]
        par = df[df.threads > 0].copy()
        par["speedup"] = base / par.median_ms
        par["efficiency_%"] = 100 * par.speedup / par.threads
        if df.correct.all():
            st.success("Every run matched the sequential core numbers.")
        else:
            st.error("Some runs did not match the sequential core numbers.")
        st.metric("Sequential median", f"{base:.1f} ms")
        for col, y, title in zip(st.columns(3), ["median_ms", "speedup", "efficiency_%"],
                                 ["Time (ms)", "Speedup", "Efficiency (%)"]):
            col.plotly_chart(px.line(par, x="threads", y=y, markers=True, title=title))
        st.dataframe(par.round(3), hide_index=True)
        st.download_button("Download results", df.to_csv(index=False), f"{key}_benchmark.csv")