
from pathlib import Path
import matplotlib.pyplot as plt

def export_csvs(ranking, highlights, source_matrix, output_dir="output"):

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    ranking_out = out/"ranking.csv"
    ranking.to_csv(ranking_out, index = False)

    highlights_out = out/"highlight.csv"
    highlights.to_csv(highlights_out, index = False)

    source_matrix_out = out/"source_matrix.csv"
    source_matrix.to_csv(source_matrix_out, index = True)


def save_share_of_voice_chart(ranking, summary, output_dir="output"):
    # Remove bancos sem menções e inverte a ordem para o 1º lugar ficar no topo
    data = ranking[ranking["mentions"] > 0].iloc[::-1]

    if data.empty:
        return None

    insufficient = summary.get("insufficient_data", False)

    fig, ax = plt.subplots(figsize=(12, max(4, len(data) * 0.65)))
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Rótulos do eixo Y com a posição (respeitando empates da RN-24)
    labels = [f"{row.position}º {row.bank}" for row in data.itertuples()]

    # Só destaca o(s) líder(es) em verde quando houver histórico suficiente (>= 14 dias)
    colors = [
        "#16A34A" if (not insufficient and row.position == 1) else "#2563EB"
        for row in data.itertuples()
    ]

    ax.barh(labels, data["share_of_voice"], color=colors, height=0.65, alpha=0.9)

    max_val = data["share_of_voice"].max()
    ax.set_xlim(0, max_val * 1.30 if max_val > 0 else 1)

    # Quantidade + percentual em formato brasileiro (vírgula) na ponta de cada barra
    for i, row in enumerate(data.itertuples()):
        pct = f"{row.share_of_voice:.1f}".replace(".", ",")
        ax.text(
            row.share_of_voice + (max_val * 0.02),
            i,
            f"{row.mentions} ({pct}%)",
            va="center",
            fontsize=9,
            color="#334155",
            fontweight="bold",
        )

    # Título (marca como parcial quando < 14 dias — RN-34)
    title = "Share of Voice por banco (parcial)" if insufficient else "Share of Voice por banco"
    ax.set_title(
        title,
        fontsize=17,
        fontweight="bold",
        color="#1E293B",
        loc="left",
        pad=48 if insufficient else 32,
    )

    # Subtítulo com período, fontes e menções em artigos (RN-16 / RN-33)
    total_mentions = int(data["mentions"].sum())
    period_start = summary["period_start"].strftime("%d/%m/%Y") if summary.get("period_start") is not None else "n/d"
    period_end = summary["period_end"].strftime("%d/%m/%Y") if summary.get("period_end") is not None else "n/d"

    subtitle = (
        f"{period_start} a {period_end} | "
        f"{summary['active_sources']} fontes | "
        f"{total_mentions} menções em {summary['articles_analyzed']} artigos"
    )
    ax.text(
        0,
        1.07 if insufficient else 1.02,
        subtitle,
        transform=ax.transAxes,
        fontsize=9.5,
        color="#64748B",
    )

    # Aviso em destaque âmbar quando a amostra ainda tem menos de 14 dias (RN-34)
    if insufficient:
        ax.text(
            0,
            1.01,
            "Dados insuficientes (< 14 dias de coleta) — diferenças pequenas podem ser ruído",
            transform=ax.transAxes,
            fontsize=9.5,
            fontweight="bold",
            color="#B45309",
        )

    ax.set_xlabel("Participação nas menções (%)", fontsize=10, color="#475569")
    ax.set_ylabel("")
    ax.tick_params(axis="y", labelsize=10, length=0, colors="#334155")
    ax.tick_params(axis="x", labelsize=9, colors="#64748B")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)

    ax.set_axisbelow(True)
    ax.grid(axis="x", linestyle="--", alpha=0.3, color="#94A3B8")

    plt.tight_layout()

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    output_path = out / "share_of_voice.png"

    fig.savefig(output_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    return output_path