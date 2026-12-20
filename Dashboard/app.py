
import streamlit as st
import pandas as pd
import plotly.express as px
import streamlit.components.v1 as components

from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Parallel K-Core Analysis",
    page_icon="🌐",
    layout="wide"
)

ROOT = Path(__file__).resolve().parent.parent

RESULTS = ROOT / "results"
VISUALIZATIONS = RESULTS / "visualizations"
EDA = RESULTS / "eda"


# ==========================================
# DATASET INFORMATION
# ==========================================

DATASETS = {
    "DBLP": {
        "nodes": 317080,
        "edges": 1049866,
        "avg_degree": 6.6221,
        "max_degree": 343,
        "density": 0.0000208847,
        "components": 1,
        "max_core": 113,
        "benchmark": RESULTS / "dblp_benchmark.csv",
        "network": VISUALIZATIONS / "dblp_network.html",
        "distribution": VISUALIZATIONS / "dblp_core_distribution.html",
        "core_csv": EDA / "dblp_core_distribution.csv"
    },

    "Amazon": {
        "nodes": 334863,
        "edges": 925872,
        "avg_degree": 5.5299,
        "max_degree": 549,
        "density": 0.0000165138,
        "components": 1,
        "max_core": 6,
        "benchmark": RESULTS / "amazon_benchmark.csv",
        "network": VISUALIZATIONS / "amazon_network.html",
        "distribution": VISUALIZATIONS / "amazon_core_distribution.html",
        "core_csv": EDA / "amazon_core_distribution.csv"
    }
}


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("🌐 K-Core Dashboard")

dataset_name = st.sidebar.selectbox(
    "Select Dataset",
    ["DBLP", "Amazon"]
)

dataset = DATASETS[dataset_name]

st.sidebar.markdown("---")

st.sidebar.write("**Project:**")
st.sidebar.write("Parallel K-Core Decomposition")

st.sidebar.write("**Algorithms:**")
st.sidebar.write("- Sequential")
st.sidebar.write("- OpenMP Parallel")


# ==========================================
# HEADER
# ==========================================

st.title("Parallel K-Core Decomposition")
st.caption(
    "Network analysis, visualization and sequential "
    "versus parallel performance comparison"
)

st.markdown("---")


# ==========================================
# DATASET OVERVIEW
# ==========================================

st.header(f"{dataset_name} Dataset Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Nodes",
    f"{dataset['nodes']:,}"
)

c2.metric(
    "Total Edges",
    f"{dataset['edges']:,}"
)

c3.metric(
    "Average Degree",
    dataset["avg_degree"]
)

c4.metric(
    "Maximum Core Number",
    dataset["max_core"]
)

with st.expander("More Dataset Statistics"):

    a, b, c = st.columns(3)

    a.metric("Maximum Degree", dataset["max_degree"])

    b.metric(
        "Network Density",
        f"{dataset['density']:.8f}"
    )

    c.metric(
        "Connected Components",
        dataset["components"]
    )


st.markdown("---")


# ==========================================
# TABS
# ==========================================

tab1, tab2, tab3, tab4 = st.tabs([
    "Network Visualization",
    "Core Distribution",
    "Performance Comparison",
    "About Project"
])


# ==========================================
# TAB 1: NETWORK VISUALIZATION
# ==========================================

with tab1:

    st.header(f"{dataset_name} Network Visualization")

    st.write(
        "Each node represents a researcher or product. "
        "Node colors represent their core numbers. "
        "Hover over nodes to inspect their information."
    )

    network_file = dataset["network"]

    if network_file.exists():

        with open(network_file, "r", encoding="utf-8") as file:

            html = file.read()

        components.html(
            html,
            height=800,
            scrolling=True
        )

        st.info(
            "This network graph uses a representative sample "
            "of up to 1,000 nodes. It is not the complete network."
        )

    else:

        st.error("Network visualization HTML file not found.")


# ==========================================
# TAB 2: CORE DISTRIBUTION
# ==========================================

with tab2:

    st.header(f"{dataset_name} Core Number Distribution")

    st.write(
        "This chart shows how many nodes belong to each "
        "core number in the complete dataset."
    )

    core_file = dataset["core_csv"]

    if core_file.exists():

        core_df = pd.read_csv(core_file)

        fig = px.bar(
            core_df,
            x="CoreNumber",
            y="NumberOfNodes",
            title=f"{dataset_name} Core Number Distribution",
            labels={
                "CoreNumber": "Core Number",
                "NumberOfNodes": "Number of Nodes"
            },
            hover_data={
                "CoreNumber": True,
                "NumberOfNodes": True
            }
        )

        fig.update_layout(
            template="plotly_white",
            xaxis=dict(dtick=1)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Core Distribution Data")

        st.dataframe(
            core_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.error("Core distribution CSV file not found.")


# ==========================================
# TAB 3: PERFORMANCE COMPARISON
# ==========================================

with tab3:

    st.header("Sequential vs Parallel Performance")

    st.write(
        "Compare execution time using different numbers "
        "of OpenMP threads."
    )

    benchmark_file = dataset["benchmark"]

    if benchmark_file.exists():

        df = pd.read_csv(benchmark_file)

        # Separate sequential and parallel results.
        sequential = df[
            df["Algorithm"] == "Sequential"
        ]

        parallel = df[
            df["Algorithm"] == "Parallel"
        ].copy()

        if not sequential.empty and not parallel.empty:

            sequential_time = sequential.iloc[0]["Average_ms"]

            # Calculate speedup and efficiency.
            parallel["Speedup"] = (
                sequential_time / parallel["Average_ms"]
            )

            parallel["Efficiency (%)"] = (
                parallel["Speedup"] /
                parallel["Threads"] * 100
            )

            st.metric(
                "Sequential Execution Time",
                f"{sequential_time:.2f} ms"
            )

            # Execution time chart.
            st.subheader("Execution Time Comparison")

            chart_data = df.copy()

            fig_time = px.bar(
                chart_data,
                x="Threads",
                y="Average_ms",
                color="Algorithm",
                barmode="group",
                title="Average Execution Time",
                labels={
                    "Threads": "Number of Threads",
                    "Average_ms": "Execution Time (ms)"
                }
            )

            fig_time.update_layout(
                template="plotly_white"
            )

            st.plotly_chart(
                fig_time,
                use_container_width=True
            )

            # Speedup chart.
            st.subheader("Parallel Speedup")

            fig_speedup = px.line(
                parallel,
                x="Threads",
                y="Speedup",
                markers=True,
                title="Speedup vs Number of Threads",
                labels={
                    "Threads": "Number of Threads",
                    "Speedup": "Speedup (x)"
                }
            )

            fig_speedup.update_layout(
                template="plotly_white"
            )

            st.plotly_chart(
                fig_speedup,
                use_container_width=True
            )

            # Efficiency chart.
            st.subheader("Parallel Efficiency")

            fig_efficiency = px.line(
                parallel,
                x="Threads",
                y="Efficiency (%)",
                markers=True,
                title="Parallel Efficiency vs Threads",
                labels={
                    "Threads": "Number of Threads",
                    "Efficiency (%)": "Efficiency (%)"
                }
            )

            fig_efficiency.update_layout(
                template="plotly_white"
            )

            st.plotly_chart(
                fig_efficiency,
                use_container_width=True
            )

            # Results table.
            st.subheader("Performance Results")

            display_df = parallel[
                [
                    "Threads",
                    "Average_ms",
                    "Speedup",
                    "Efficiency (%)"
                ]
            ].copy()

            display_df.columns = [
                "Threads",
                "Average Time (ms)",
                "Speedup (x)",
                "Efficiency (%)"
            ]

            st.dataframe(
                display_df.round(3),
                use_container_width=True,
                hide_index=True
            )

            st.info(
                "Speedup = Sequential execution time / "
                "Parallel execution time. "
                "Efficiency = Speedup / Number of threads × 100."
            )

            st.caption(
                "Results are based on previously collected benchmark "
                "measurements. Actual execution times can vary."
            )

        else:

            st.warning(
                "Sequential or parallel benchmark results are missing."
            )

    else:

        st.error("Benchmark CSV file not found.")


# ==========================================
# TAB 4: ABOUT PROJECT
# ==========================================

with tab4:

    st.header("About This Project")

    st.write(
        """
        This project implements and evaluates sequential and
        parallel k-core decomposition algorithms on large-scale
        real-world graph datasets.
        """
    )

    st.subheader("Project Objectives")

    st.markdown(
        """
        - Analyze real-world graph datasets.
        - Implement sequential k-core decomposition.
        - Implement OpenMP-based parallel k-core decomposition.
        - Calculate core numbers for every node.
        - Visualize graph structures and core distributions.
        - Compare execution time, speedup and parallel efficiency.
        """
    )

    st.subheader("Technologies Used")

    st.markdown(
        """
        - C++
        - OpenMP
        - Python
        - Streamlit
        - NetworkX
        - Plotly
        """
    )

    st.subheader("Datasets")

    st.write("1. DBLP Collaboration Network")
    st.write("2. Amazon Co-Purchasing Network")

    st.subheader("K-Core Definition")

    st.latex(
        r"\\text{Every node in a k-core has degree at least } k"
    )


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.caption(
    "Parallel K-Core Decomposition | Academic Project"
)
