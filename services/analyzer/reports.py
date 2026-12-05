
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
