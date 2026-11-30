import csv
import os
from collections import defaultdict

import matplotlib.pyplot as plt


RESULTS_DIR = "resultados"
PLOTS_DIR = "graficos"

SCENARIOS = [
    ("torus", "ospf", 1, "Torus 3x3 - OSPF (Exp 1: FCT)"),
    ("torus", "ecmp", 1, "Torus 3x3 - ECMP (Exp 1: FCT)"),
    ("torus", "ospf", 2, "Torus 3x3 - OSPF (Exp 2: Falha s4-s5)"),
    ("torus", "ecmp", 2, "Torus 3x3 - ECMP (Exp 2: Falha s4-s5)"),
    ("spineleaf", "ospf", 1, "Spine-Leaf - OSPF (Exp 1: FCT)"),
    ("spineleaf", "ecmp", 1, "Spine-Leaf - ECMP (Exp 1: FCT)"),
    ("spineleaf", "ospf", 2, "Spine-Leaf - OSPF (Exp 2: Falha s3-s1)"),
    ("spineleaf", "ecmp", 2, "Spine-Leaf - ECMP (Exp 2: Falha s3-s1)"),
]


def parse_bwm_csv(filepath):
    """
    Lê o CSV do bwm-ng (-u bits) e agrega a vazão total (Mbps) por switch ao longo do tempo.
    """
    raw_data = defaultdict(lambda: defaultdict(float))
    timestamps = []
    seen_ts = set()

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=";")
        for row in reader:
            if len(row) < 5 or row[0].startswith("#"):
                continue
            try:
                ts = float(row[0])
                iface = row[1].strip()
                bits_total = float(row[4])
            except ValueError:
                continue

            if "-eth" not in iface:
                continue

            sw = iface.split("-eth", maxsplit=1)[0]
            if not sw.startswith("s"):
                continue

            if ts not in seen_ts:
                seen_ts.add(ts)
                timestamps.append(ts)

            raw_data[ts][sw] += bits_total / 1e6  # converte bits/s para Mbps

    if not timestamps:
        return [], {}

    t0 = timestamps[0]
    rel_times = [t - t0 for t in timestamps]
    switches = sorted(
        {sw for ts_dict in raw_data.values() for sw in ts_dict},
        key=lambda name: (len(name), name),
    )

    series = {sw: [raw_data[t].get(sw, 0.0) for t in timestamps] for sw in switches}
    return rel_times, series


def plot_throughput_lines():
    """Gera os 8 gráficos de linha (Vazão vs. Tempo) com todos os switches."""
    os.makedirs(PLOTS_DIR, exist_ok=True)

    for topo, routing, exp, title in SCENARIOS:
        csv_path = os.path.join(RESULTS_DIR, f"{topo}_{routing}_exp{exp}_bwm.csv")
        times, series = parse_bwm_csv(csv_path)

        plt.figure(figsize=(10, 5))
        for sw, values in series.items():
            plt.plot(times, values, label=sw, linewidth=1.6)

        if exp == 2:
            plt.axvline(x=15, color="red", linestyle="--", linewidth=1.4, label="Queda do enlace (~15s)")

        plt.title(title, fontsize=12, fontweight="bold")
        plt.xlabel("Tempo (s)", fontsize=11)
        plt.ylabel("Vazão Agregada por Switch (Mbps)", fontsize=11)
        plt.grid(True, linestyle=":", alpha=0.6)
        plt.legend(ncol=3, fontsize=9, loc="upper right")
        plt.tight_layout()

        out_path = os.path.join(PLOTS_DIR, f"{topo}_{routing}_exp{exp}_vazao.png")
        plt.savefig(out_path, dpi=300)
        plt.close()
        print(f"Gráfico guardado: {out_path}")


def read_fct(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("fct_seconds="):
                return float(line.split("=", maxsplit=1)[1].strip())
    return 0.0


def plot_fct_bars():
    """Gera o gráfico de barras comparando o FCT do Experimento 1."""
    os.makedirs(PLOTS_DIR, exist_ok=True)

    combos = [
        ("Torus\nOSPF", "torus_ospf_exp1_fct.txt"),
        ("Torus\nECMP", "torus_ecmp_exp1_fct.txt"),
        ("Spine-Leaf\nOSPF", "spineleaf_ospf_exp1_fct.txt"),
        ("Spine-Leaf\nECMP", "spineleaf_ecmp_exp1_fct.txt"),
    ]

    labels = [c[0] for c in combos]
    values = [read_fct(os.path.join(RESULTS_DIR, c[1])) for c in combos]
    colors = ["#4C72B0", "#55A868", "#4C72B0", "#55A868"]

    plt.figure(figsize=(8, 5))
    bars = plt.bar(labels, values, color=colors, width=0.55, edgecolor="black")

    for bar, val in zip(bars, values):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{val:.2f} s",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    plt.title("Experimento 1: Tempo de Conclusão de Fluxo (FCT)", fontsize=12, fontweight="bold")
    plt.ylabel("FCT Total (segundos)", fontsize=11)
    plt.ylim(0, max(values) * 1.15)
    plt.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()

    out_path = os.path.join(PLOTS_DIR, "exp1_fct_comparacao.png")
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Gráfico guardado: {out_path}")


if __name__ == "__main__":
    plot_throughput_lines()
    plot_fct_bars()
