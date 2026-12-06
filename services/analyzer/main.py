
from database import load_mentions
import pandas as pd
import matplotlib.pyplot as plt

from metrics import build_report_summary, calculate_highlights_ranking, calculate_ranking, calculate_source_matrix
from reports import export_csvs, save_share_of_voice_chart


def main(output_dir: str = "output"):
    # 1. Carregar os dados
    df = load_mentions()

    ranking = calculate_ranking(df)
    highlights = calculate_highlights_ranking(df)
    source_matrix = calculate_source_matrix(df)
    summary = build_report_summary(df)

    print("\n" + "=" * 50)
    print("          BANKRADAR - RELATÓRIO")
    print("=" * 50)

    print("\n[1] RANKING DE MENÇÕES")
    print("-" * 50)
    print(ranking.to_string(index=False))

    print("\n[2] RANKING DE DESTAQUES")
    print("-" * 50)
    print(highlights.to_string(index=False))

    print("\n[3] FONTES")
    print("-" * 50)
    print(source_matrix.to_string())

    print("\n" + "=" * 50)
    print("          FIM DO RELATÓRIO")
    print("=" * 50)

    print("\n[3] SUMMARY")
    print("-" * 50)

    for key, value in summary.items():
        print(f"{key}: {value}")


    export_csvs(ranking, highlights, source_matrix, output_dir=output_dir)
    save_share_of_voice_chart(ranking, summary, output_dir=output_dir)

if __name__ == "__main__":
    main()