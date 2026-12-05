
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

    # Remove bancos sem menções e inverte a ordem para o líder ficar no topo
    data = ranking[ranking["mentions"] > 0].iloc[::-1]

    if data.empty:
        return None

    # Cria a figura
    fig, ax = plt.subplots(
        figsize=(12, max(4, len(data) * 0.6))
    )

    # Define as cores de fundo
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Destaca o banco líder
    colors = [
        "#16A34A" if bank == data.iloc[-1]["bank"] else "#2563EB"
        for bank in data["bank"]
    ]

    # Cria as barras horizontais
    bars = ax.barh(
        data["bank"],
        data["share_of_voice"],
        color=colors,
        height=0.65,
        alpha=0.9
    )

    # Define espaço à direita para os valores
    max_val = data["share_of_voice"].max()
    ax.set_xlim(0, max_val * 1.30 if max_val > 0 else 1)

    # Adiciona quantidade de menções e percentual
    for i, row in enumerate(data.itertuples()):
        ax.text(
            row.share_of_voice + (max_val * 0.02),
            i,
            f"{row.mentions} ({row.share_of_voice:.1f}%)",
            va="center",
            fontsize=9,
            color="#334155",
            fontweight="bold"
        )

    # Título principal
    ax.set_title(
        "Share of Voice por banco",
        fontsize=17,
        fontweight="bold",
        color="#1E293B",
        loc="left",
        pad=45
    )

    # Subtítulo com informações da coleta
    subtitle = (
        f"{summary['period_start'].strftime('%d/%m/%Y')} a "
        f"{summary['period_end'].strftime('%d/%m/%Y')} | "
        f"{summary['active_sources']} fontes | "
        f"{summary['articles_analyzed']} artigos"
    )

    # Alerta para períodos com menos de 14 dias
    if summary["insufficient_data"]:
        subtitle += " | Dados insuficientes (< 14 dias)"

    ax.text(
        0,
        1.02,
        subtitle,
        transform=ax.transAxes,
        fontsize=9,
        color="#64748B"
    )

    # Configuração dos eixos
    ax.set_xlabel(
        "Participação nas menções (%)",
        fontsize=10,
        color="#475569"
    )
    ax.set_ylabel("")

    ax.tick_params(
        axis="y",
        labelsize=10,
        length=0,
        colors="#334155"
    )

    ax.tick_params(
        axis="x",
        labelsize=9,
        colors="#64748B"
    )

    # Remove bordas desnecessárias
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)

    # Grade de referência atrás das barras
    ax.set_axisbelow(True)
    ax.grid(
        axis="x",
        linestyle="--",
        alpha=0.3,
        color="#94A3B8"
    )

    # Ajusta espaçamentos
    plt.tight_layout()

    # Cria diretório de saída
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Exporta o gráfico
    fig.savefig(
        out / "share_of_voice.png",
        dpi=200,
        bbox_inches="tight",
        facecolor=fig.get_facecolor()
    )

    # Libera memória
    plt.close(fig)