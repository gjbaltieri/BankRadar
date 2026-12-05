import matplotlib

matplotlib.use("Agg")

import pandas as pd

from metrics import (
    build_report_summary,
    calculate_highlights_ranking,
    calculate_ranking,
    calculate_source_matrix,
)
from reports import export_csvs, save_share_of_voice_chart


def test_export_csvs_creates_directory_and_exports_three_csv_files(tmp_path):
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Itaú", "level": "destaque", "source": "InfoMoney"},
            {"bank": "Itaú", "level": "citacao", "source": "Valor Econômico"},
            {"bank": "Nubank", "level": "destaque", "source": "InfoMoney"},
        ]
    )
    ranking = calculate_ranking(df)
    highlights = calculate_highlights_ranking(df)
    source_matrix = calculate_source_matrix(df)
    target_dir = tmp_path / "relatorios" / "saida"

    # Act
    export_csvs(ranking, highlights, source_matrix, output_dir=str(target_dir))

    # Assert
    ranking_file = target_dir / "ranking.csv"
    highlights_file = target_dir / "highlight.csv"
    source_matrix_file = target_dir / "source_matrix.csv"

    assert target_dir.is_dir()
    assert ranking_file.is_file()
    assert highlights_file.is_file()
    assert source_matrix_file.is_file()


def test_export_csvs_preserves_columns_values_and_index_rules(tmp_path):
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Itaú", "level": "destaque", "source": "InfoMoney"},
            {"bank": "Itaú", "level": "citacao", "source": "InfoMoney"},
            {"bank": "Nubank", "level": "destaque", "source": "Valor Econômico"},
        ]
    )
    ranking = calculate_ranking(df)
    highlights = calculate_highlights_ranking(df)
    source_matrix = calculate_source_matrix(df)

    # Act
    export_csvs(ranking, highlights, source_matrix, output_dir=tmp_path)

    # Assert
    loaded_ranking = pd.read_csv(tmp_path / "ranking.csv")
    loaded_highlights = pd.read_csv(tmp_path / "highlight.csv")
    loaded_matrix = pd.read_csv(tmp_path / "source_matrix.csv", index_col=0)

    assert list(loaded_ranking.columns) == ["position", "bank", "mentions", "share_of_voice"]
    assert list(loaded_highlights.columns) == ["position", "bank", "mentions", "share_of_voice"]
    pd.testing.assert_frame_equal(loaded_ranking, ranking)
    pd.testing.assert_frame_equal(loaded_highlights, highlights)

    assert loaded_matrix.index.name == "bank"
    assert list(loaded_matrix.columns) == ["InfoMoney", "Valor Econômico"]
    assert loaded_matrix.loc["Itaú", "InfoMoney"] == 2
    assert loaded_matrix.loc["Itaú", "Valor Econômico"] == 0
    assert loaded_matrix.loc["Nubank", "Valor Econômico"] == 1


def test_export_csvs_handles_empty_dataframes_without_error(tmp_path):
    # Arrange
    empty_df = pd.DataFrame(columns=["bank", "level", "source"])
    ranking = calculate_ranking(empty_df)
    highlights = calculate_highlights_ranking(empty_df)
    source_matrix = calculate_source_matrix(empty_df)

    # Act
    export_csvs(ranking, highlights, source_matrix, output_dir=tmp_path)

    # Assert
    loaded_ranking = pd.read_csv(tmp_path / "ranking.csv")
    loaded_highlights = pd.read_csv(tmp_path / "highlight.csv")
    assert (loaded_ranking["mentions"] == 0).all()
    assert (loaded_highlights["mentions"] == 0).all()
    assert (tmp_path / "source_matrix.csv").is_file()


def test_rn31_export_csvs_overwrites_existing_files_reproducibly(tmp_path):
    # Arrange
    first_df = pd.DataFrame([{"bank": "Itaú", "level": "destaque", "source": "InfoMoney"}])
    second_df = pd.DataFrame([{"bank": "Nubank", "level": "destaque", "source": "Valor Econômico"}])

    # Act
    export_csvs(
        calculate_ranking(first_df),
        calculate_highlights_ranking(first_df),
        calculate_source_matrix(first_df),
        output_dir=tmp_path,
    )
    export_csvs(
        calculate_ranking(second_df),
        calculate_highlights_ranking(second_df),
        calculate_source_matrix(second_df),
        output_dir=tmp_path,
    )

    # Assert
    loaded_ranking = pd.read_csv(tmp_path / "ranking.csv")
    loaded_matrix = pd.read_csv(tmp_path / "source_matrix.csv", index_col=0)
    assert loaded_ranking.iloc[0]["bank"] == "Nubank"
    assert loaded_ranking.iloc[0]["mentions"] == 1
    assert list(loaded_matrix.index) == ["Nubank"]
    assert list(loaded_matrix.columns) == ["Valor Econômico"]


def test_save_share_of_voice_chart_generates_png_in_new_directory(tmp_path):
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "bank": "Itaú", "level": "destaque", "source": "InfoMoney", "collected_at": "2026-11-01 10:00:00"},
            {"article_id": 2, "bank": "Itaú", "level": "citacao", "source": "Valor Econômico", "collected_at": "2026-11-10 10:00:00"},
            {"article_id": 3, "bank": "Nubank", "level": "destaque", "source": "InfoMoney", "collected_at": "2026-11-15 10:00:00"},
        ]
    )
    ranking = calculate_ranking(df)
    summary = build_report_summary(df)
    target_dir = tmp_path / "graficos" / "saida"

    # Act
    result = save_share_of_voice_chart(ranking, summary, output_dir=str(target_dir))

    # Assert
    chart_file = target_dir / "share_of_voice.png"
    assert result == chart_file
    assert target_dir.is_dir()
    assert chart_file.is_file()
    assert chart_file.stat().st_size > 0
    assert chart_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_rn34_save_share_of_voice_chart_generates_png_with_insufficient_data_period(tmp_path):
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "bank": "Bradesco", "level": "destaque", "source": "InfoMoney", "collected_at": "2026-12-01 09:00:00"},
        ]
    )
    ranking = calculate_ranking(df)
    summary = build_report_summary(df)
    assert summary["insufficient_data"] is True

    # Act
    result = save_share_of_voice_chart(ranking, summary, output_dir=tmp_path)

    # Assert
    chart_file = tmp_path / "share_of_voice.png"
    assert result == chart_file
    assert chart_file.is_file()
    assert chart_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_rn24_save_share_of_voice_chart_handles_tied_leaders_and_missing_dates(tmp_path):
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "bank": "Itaú", "level": "destaque", "source": "InfoMoney", "collected_at": "2026-11-01 10:00:00"},
            {"article_id": 2, "bank": "Nubank", "level": "destaque", "source": "InfoMoney", "collected_at": "2026-11-15 10:00:00"},
            {"article_id": 3, "bank": "Bradesco", "level": "citacao", "source": "Valor Econômico", "collected_at": "2026-11-20 10:00:00"},
        ]
    )
    ranking = calculate_ranking(df)
    summary = {
        "period_start": None,
        "period_end": None,
        "days_collected": 20,
        "insufficient_data": False,
        "active_sources": 2,
        "articles_analyzed": 3,
    }

    # Act
    result = save_share_of_voice_chart(ranking, summary, output_dir=tmp_path)

    # Assert
    chart_file = tmp_path / "share_of_voice.png"
    assert result == chart_file
    assert chart_file.is_file()
    assert chart_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_save_share_of_voice_chart_returns_none_without_creating_file_when_zero_mentions(tmp_path):
    # Arrange
    empty_df = pd.DataFrame(columns=["article_id", "bank", "level", "source", "collected_at"])
    ranking = calculate_ranking(empty_df)
    summary = build_report_summary(empty_df)
    target_dir = tmp_path / "sem_mencoes"

    # Act
    result = save_share_of_voice_chart(ranking, summary, output_dir=target_dir)

    # Assert
    assert result is None
    assert not target_dir.exists()
    assert not (target_dir / "share_of_voice.png").exists()
