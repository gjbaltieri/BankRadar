import matplotlib

matplotlib.use("Agg")

import pandas as pd
import pytest

import main as main_module


def test_main_executes_pipeline_exports_csvs_and_chart(monkeypatch, tmp_path, capsys):
    # Arrange
    sample_df = pd.DataFrame(
        [
            {
                "article_id": 1,
                "title": "Itaú amplia crédito",
                "url": "https://www.infomoney.com.br/mercados/itau",
                "source": "InfoMoney",
                "collected_at": pd.Timestamp("2026-11-01 10:00:00"),
                "published_at": None,
                "bank": "Itaú",
                "level": "destaque",
                "body_occurrences": 2,
            },
            {
                "article_id": 2,
                "title": "Nubank e Itaú crescem no trimestre",
                "url": "https://valor.globo.com/financas/nubank",
                "source": "Valor Econômico",
                "collected_at": pd.Timestamp("2026-11-16 14:00:00"),
                "published_at": None,
                "bank": "Nubank",
                "level": "citacao",
                "body_occurrences": 1,
            },
        ]
    )
    monkeypatch.setattr(main_module, "load_mentions", lambda: sample_df)

    # Act
    main_module.main(output_dir=str(tmp_path))
    stdout = capsys.readouterr().out

    # Assert
    assert (tmp_path / "ranking.csv").is_file()
    assert (tmp_path / "highlight.csv").is_file()
    assert (tmp_path / "source_matrix.csv").is_file()
    assert (tmp_path / "share_of_voice.png").is_file()

    assert "BANKRADAR - RELATÓRIO" in stdout
    assert "[1] RANKING DE MENÇÕES" in stdout
    assert "[2] RANKING DE DESTAQUES" in stdout
    assert "SUMMARY" in stdout
    assert "days_collected: 16" in stdout
    assert "insufficient_data: False" in stdout


def test_main_handles_empty_dataframe_exports_csvs_without_chart(monkeypatch, tmp_path, capsys):
    # Arrange
    empty_df = pd.DataFrame(
        columns=[
            "article_id",
            "title",
            "url",
            "source",
            "collected_at",
            "published_at",
            "bank",
            "level",
            "body_occurrences",
        ]
    )
    monkeypatch.setattr(main_module, "load_mentions", lambda: empty_df)

    # Act
    main_module.main(output_dir=str(tmp_path))
    stdout = capsys.readouterr().out

    # Assert
    assert (tmp_path / "ranking.csv").is_file()
    assert (tmp_path / "highlight.csv").is_file()
    assert (tmp_path / "source_matrix.csv").is_file()
    assert not (tmp_path / "share_of_voice.png").exists()

    assert "days_collected: 0" in stdout
    assert "insufficient_data: True" in stdout


def test_main_propagates_error_when_load_mentions_fails(monkeypatch, tmp_path):
    # Arrange
    def fail_load():
        raise ValueError("DATABASE_URL não definida no .env")

    monkeypatch.setattr(main_module, "load_mentions", fail_load)
    target_dir = tmp_path / "nao_deve_criar"

    # Act & Assert
    with pytest.raises(ValueError, match="DATABASE_URL"):
        main_module.main(output_dir=str(target_dir))

    assert not target_dir.exists()
