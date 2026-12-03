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
    Lê o CSV do bwm-ng. Os valores da coluna 'total' estão em bytes/s
    (apesar do -u bits), então são convertidos para Mbps (x8 / 1e6).
    Para cada segundo e cada porta, faz a média das amostras de 500 ms.
    Depois soma as portas de cada switch (entrada + saída).
    """
    port_sum = defaultdict(lambda: defaultdict(float))
    port_cnt = defaultdict(lambda: defaultdict(int))

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=";")
        for row in reader:
            if len(row) < 5 or row[0].startswith("#"):
                continue
            try:
                ts_sec = int(float(row[0]))
                iface = row[1].strip()
                bytes_total = float(row[4])
            except ValueError:
                continue

            if "-eth" not in iface:
                continue
            if not iface.split("-eth", maxsplit=1)[0].startswith("s"):
                continue

            port_sum[ts_sec][iface] += bytes_total
            port_cnt[ts_sec][iface] += 1

    if not port_sum:
        return [], {}

    sorted_secs = sorted(port_sum.keys())
    # Remove o primeiro e o último segundo (parciais)
    if len(sorted_secs) > 2:
        sorted_secs = sorted_secs[1:-1]

    t0 = sorted_secs[0]
    rel_times = [s - t0 for s in sorted_secs]

    series = defaultdict(lambda: [0.0] * len(sorted_secs))
    for i, sec in enumerate(sorted_secs):
        for iface, total in port_sum[sec].items():
            sw = iface.split("-eth", maxsplit=1)[0]
            # taxa da porta neste segundo = média das amostras, em Mbps
            rate_mbps = (total / port_cnt[sec][iface]) * 8 / 1e6
            series[sw][i] += rate_mbps

    switches = sorted(series.keys(), key=lambda name: (len(name), name))
    return rel_times, {sw: series[sw] for sw in switches}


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
