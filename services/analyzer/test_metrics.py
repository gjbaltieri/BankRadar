import pandas as pd
import pytest

from metrics import (
    ALL_BANKS,
    build_report_summary,
    calculate_highlights_ranking,
    calculate_ranking,
    calculate_source_matrix,
    calculate_weekly_variation,
    detect_daily_peaks,
)


def test_empty_dataframe_returns_all_banks_with_zero_mentions_and_zero_share():
    # Arrange
    df = pd.DataFrame(columns=["bank", "level", "body_occurrences"])

    # Act
    result = calculate_ranking(df)

    # Assert
    assert list(result.columns) == ["position", "bank", "mentions", "share_of_voice"]
    assert len(result) == len(ALL_BANKS)
    assert set(result["bank"]) == set(ALL_BANKS)
    assert (result["mentions"] == 0).all()
    assert (result["share_of_voice"] == 0.0).all()
    assert (result["position"] == 1).all()
    assert list(result["bank"]) == sorted(ALL_BANKS)


def test_completely_empty_dataframe_without_columns_returns_zeroed_ranking():
    # Arrange
    df = pd.DataFrame()

    # Act
    result = calculate_ranking(df)

    # Assert
    assert len(result) == len(ALL_BANKS)
    assert (result["mentions"] == 0).all()
    assert (result["share_of_voice"] == 0.0).all()


def test_counts_mentions_per_bank_including_destaque_and_citacao():
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Itaú", "level": "destaque"},
            {"bank": "Itaú", "level": "citacao"},
            {"bank": "Itaú", "level": "citacao"},
            {"bank": "Nubank", "level": "destaque"},
            {"bank": "Nubank", "level": "citacao"},
            {"bank": "Bradesco", "level": "citacao"},
        ]
    )

    # Act
    result = calculate_ranking(df)
    mentions_by_bank = dict(zip(result["bank"], result["mentions"]))

    # Assert
    assert mentions_by_bank["Itaú"] == 3
    assert mentions_by_bank["Nubank"] == 2
    assert mentions_by_bank["Bradesco"] == 1
    assert result.iloc[0]["bank"] == "Itaú"
    assert result.iloc[1]["bank"] == "Nubank"
    assert result.iloc[2]["bank"] == "Bradesco"


def test_share_of_voice_sums_approximately_100_percent():
    # Arrange
    df = pd.DataFrame(
        {
            "bank": [
                "Itaú",
                "Nubank",
                "Bradesco",
            ]
        }
    )

    # Act
    result = calculate_ranking(df)

    # Assert
    assert result["share_of_voice"].sum() == pytest.approx(100.0, abs=0.5)
    shares_by_bank = dict(zip(result["bank"], result["share_of_voice"]))
    assert shares_by_bank["Itaú"] == 33.3
    assert shares_by_bank["Nubank"] == 33.3
    assert shares_by_bank["Bradesco"] == 33.3


def test_share_of_voice_exact_percentages_and_sum():
    # Arrange
    df = pd.DataFrame(
        {
            "bank": [
                "Nubank",
                "Nubank",
                "Itaú",
                "Bradesco",
            ]
        }
    )

    # Act
    result = calculate_ranking(df)
    shares_by_bank = dict(zip(result["bank"], result["share_of_voice"]))

    # Assert
    assert result["share_of_voice"].sum() == pytest.approx(100.0, abs=0.1)
    assert shares_by_bank["Nubank"] == 50.0
    assert shares_by_bank["Itaú"] == 25.0
    assert shares_by_bank["Bradesco"] == 25.0


def test_tied_ranking_uses_positions_1_1_3_and_sorts_ties_alphabetically():
    # Arrange
    df = pd.DataFrame(
        {
            "bank": [
                "Nubank",
                "Nubank",
                "Nubank",
                "Bradesco",
                "Bradesco",
                "Bradesco",
                "Itaú",
            ]
        }
    )

    # Act
    result = calculate_ranking(df)

    # Assert
    top_three = result.iloc[:3]
    assert list(top_three["bank"]) == ["Bradesco", "Nubank", "Itaú"]
    assert list(top_three["mentions"]) == [3, 3, 1]
    assert list(top_three["position"]) == [1, 1, 3]
    assert result.iloc[3]["position"] == 4


def test_banks_without_mentions_remain_in_result_with_zero():
    # Arrange
    df = pd.DataFrame({"bank": ["Itaú", "Itaú"]})

    # Act
    result = calculate_ranking(df)
    zero_rows = result[result["bank"] != "Itaú"]

    # Assert
    assert len(result) == len(ALL_BANKS)
    assert len(zero_rows) == len(ALL_BANKS) - 1
    assert (zero_rows["mentions"] == 0).all()
    assert (zero_rows["share_of_voice"] == 0.0).all()


def test_unknown_banks_do_not_silently_affect_total_or_shares():
    # Arrange
    df = pd.DataFrame(
        {
            "bank": [
                "Itaú",
                "Nubank",
                "Banco Desconhecido",
                "Banco Desconhecido",
                "Outro Banco Inexistente",
            ]
        }
    )

    # Act
    result = calculate_ranking(df)
    shares_by_bank = dict(zip(result["bank"], result["share_of_voice"]))

    # Assert
    assert "Banco Desconhecido" not in set(result["bank"])
    assert "Outro Banco Inexistente" not in set(result["bank"])
    assert result["mentions"].sum() == 2
    assert shares_by_bank["Itaú"] == 50.0
    assert shares_by_bank["Nubank"] == 50.0
    assert result["share_of_voice"].sum() == pytest.approx(100.0, abs=0.1)


def test_only_unknown_banks_returns_zero_total_without_division_by_zero():
    # Arrange
    df = pd.DataFrame({"bank": ["Banco Desconhecido", "Fintech Aleatória"]})

    # Act
    result = calculate_ranking(df)

    # Assert
    assert result["mentions"].sum() == 0
    assert (result["share_of_voice"] == 0.0).all()
    assert (result["position"] == 1).all()


def test_supports_custom_all_banks_universe():
    # Arrange
    custom_banks = ["Nubank", "Itaú", "Santander"]
    df = pd.DataFrame({"bank": ["Nubank", "Nubank", "Bradesco"]})

    # Act
    result = calculate_ranking(df, all_banks=custom_banks)

    # Assert
    assert list(result["bank"]) == ["Nubank", "Itaú", "Santander"]
    assert list(result["mentions"]) == [2, 0, 0]
    assert list(result["share_of_voice"]) == [100.0, 0.0, 0.0]
    assert list(result["position"]) == [1, 2, 2]


def test_ranking_is_reproducible_and_does_not_mutate_input_dataframe():
    # Arrange
    df = pd.DataFrame({"bank": ["Santander", "Itaú", "Santander"]})
    original_copy = df.copy(deep=True)

    # Act
    first = calculate_ranking(df)
    second = calculate_ranking(df)

    # Assert
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(df, original_copy)


def test_all_banks_contains_14_unique_canonical_banks():
    # Arrange / Act / Assert
    assert len(ALL_BANKS) == 14
    assert len(set(ALL_BANKS)) == 14


def test_rn23_highlights_ranking_counts_only_destaque_and_recalculates_share_of_voice():
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Itaú", "level": "destaque"},
            {"bank": "Itaú", "level": "citacao"},
            {"bank": "Itaú", "level": "citacao"},
            {"bank": "Nubank", "level": "destaque"},
            {"bank": "Nubank", "level": "destaque"},
            {"bank": "Bradesco", "level": "citacao"},
            {"bank": "Santander", "level": "destaque"},
        ]
    )

    # Act
    general = calculate_ranking(df)
    highlights = calculate_highlights_ranking(df)
    highlights_mentions = dict(zip(highlights["bank"], highlights["mentions"]))
    highlights_shares = dict(zip(highlights["bank"], highlights["share_of_voice"]))

    # Assert
    assert general["mentions"].sum() == 7
    assert highlights["mentions"].sum() == 4
    assert highlights_mentions["Nubank"] == 2
    assert highlights_mentions["Itaú"] == 1
    assert highlights_mentions["Santander"] == 1
    assert highlights_mentions["Bradesco"] == 0
    assert highlights_shares["Nubank"] == 50.0
    assert highlights_shares["Itaú"] == 25.0
    assert highlights_shares["Santander"] == 25.0
    assert highlights_shares["Bradesco"] == 0.0
    assert highlights["share_of_voice"].sum() == pytest.approx(100.0, abs=0.1)


def test_rn24_highlights_ranking_handles_ties_with_positions_1_1_3():
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Nubank", "level": "destaque"},
            {"bank": "Nubank", "level": "destaque"},
            {"bank": "Bradesco", "level": "destaque"},
            {"bank": "Bradesco", "level": "destaque"},
            {"bank": "Itaú", "level": "destaque"},
            {"bank": "Itaú", "level": "citacao"},
        ]
    )

    # Act
    result = calculate_highlights_ranking(df)
    top_three = result.iloc[:3]

    # Assert
    assert list(top_three["bank"]) == ["Bradesco", "Nubank", "Itaú"]
    assert list(top_three["mentions"]) == [2, 2, 1]
    assert list(top_three["position"]) == [1, 1, 3]


def test_highlights_ranking_empty_or_only_citacao_returns_zeroed_all_banks():
    # Arrange
    empty_df = pd.DataFrame(columns=["bank", "level"])
    only_citacao_df = pd.DataFrame(
        [
            {"bank": "Itaú", "level": "citacao"},
            {"bank": "Nubank", "level": "citacao"},
        ]
    )

    # Act
    from_empty = calculate_highlights_ranking(empty_df)
    from_only_citacao = calculate_highlights_ranking(only_citacao_df)

    # Assert
    for result in (from_empty, from_only_citacao):
        assert len(result) == len(ALL_BANKS)
        assert (result["mentions"] == 0).all()
        assert (result["share_of_voice"] == 0.0).all()
        assert (result["position"] == 1).all()


def test_rn28_source_matrix_cross_tabulates_mentions_by_bank_and_source():
    # Arrange
    df = pd.DataFrame(
        [
            {"bank": "Itaú", "source": "InfoMoney"},
            {"bank": "Itaú", "source": "InfoMoney"},
            {"bank": "Itaú", "source": "Valor Econômico"},
            {"bank": "Nubank", "source": "InfoMoney"},
            {"bank": "Bradesco", "source": "Valor Econômico"},
        ]
    )

    # Act
    matrix = calculate_source_matrix(df)

    # Assert
    assert list(matrix.index) == ["Bradesco", "Itaú", "Nubank"]
    assert list(matrix.columns) == ["InfoMoney", "Valor Econômico"]
    assert matrix.loc["Itaú", "InfoMoney"] == 2
    assert matrix.loc["Itaú", "Valor Econômico"] == 1
    assert matrix.loc["Nubank", "InfoMoney"] == 1
    assert matrix.loc["Nubank", "Valor Econômico"] == 0
    assert matrix.loc["Bradesco", "InfoMoney"] == 0
    assert matrix.loc["Bradesco", "Valor Econômico"] == 1
    assert matrix.values.sum() == len(df)


def test_source_matrix_empty_dataframe_returns_empty_dataframe():
    # Arrange
    empty_with_cols = pd.DataFrame(columns=["bank", "source"])
    empty_no_cols = pd.DataFrame()

    # Act
    res_with_cols = calculate_source_matrix(empty_with_cols)
    res_no_cols = calculate_source_matrix(empty_no_cols)

    # Assert
    assert res_with_cols.empty
    assert res_no_cols.empty


def test_rn33_rn34_report_summary_empty_dataframe():
    # Arrange
    empty_with_cols = pd.DataFrame(columns=["article_id", "source", "collected_at"])
    empty_no_cols = pd.DataFrame()

    # Act
    res_with_cols = build_report_summary(empty_with_cols)
    res_no_cols = build_report_summary(empty_no_cols)

    # Assert
    expected = {
        "period_start": None,
        "period_end": None,
        "days_collected": 0,
        "insufficient_data": True,
        "active_sources": 0,
        "articles_analyzed": 0,
    }
    assert res_with_cols == expected
    assert res_no_cols == expected


def test_rn33_rn34_report_summary_same_day_returns_days_collected_1_and_insufficient_data():
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 08:00:00")},
            {"article_id": 2, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 19:30:00")},
        ]
    )

    # Act
    summary = build_report_summary(df)

    # Assert
    assert summary["days_collected"] == 1
    assert summary["insufficient_data"] is True
    assert summary["period_start"] == pd.Timestamp("2026-12-01 08:00:00")
    assert summary["period_end"] == pd.Timestamp("2026-12-01 19:30:00")


def test_rn34_report_summary_period_with_14_or_more_days_sets_insufficient_data_false():
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-11-10 09:00:00")},
            {"article_id": 2, "source": "Valor Econômico", "collected_at": pd.Timestamp("2026-11-29 18:00:00")},
        ]
    )

    # Act
    summary = build_report_summary(df)

    # Assert
    assert summary["days_collected"] == 20
    assert summary["insufficient_data"] is False


def test_rn34_report_summary_exact_14_day_boundary_sets_insufficient_data_false_and_13_true():
    # Arrange
    df_14_days = pd.DataFrame(
        [
            {"article_id": 1, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 23:00:00")},
            {"article_id": 2, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-14 01:00:00")},
        ]
    )
    df_13_days = pd.DataFrame(
        [
            {"article_id": 1, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 08:00:00")},
            {"article_id": 2, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-13 22:00:00")},
        ]
    )

    # Act
    summary_14 = build_report_summary(df_14_days)
    summary_13 = build_report_summary(df_13_days)

    # Assert
    assert summary_14["days_collected"] == 14
    assert summary_14["insufficient_data"] is False
    assert summary_13["days_collected"] == 13
    assert summary_13["insufficient_data"] is True


def test_rn33_report_summary_counts_unique_sources_and_unique_articles():
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 10, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 10:00:00")},
            {"article_id": 10, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-01 10:00:00")},
            {"article_id": 11, "source": "InfoMoney", "collected_at": pd.Timestamp("2026-12-02 10:00:00")},
            {"article_id": 12, "source": "Valor Econômico", "collected_at": pd.Timestamp("2026-12-03 10:00:00")},
            {"article_id": 12, "source": "Valor Econômico", "collected_at": pd.Timestamp("2026-12-03 10:00:00")},
        ]
    )

    # Act
    summary = build_report_summary(df)

    # Assert
    assert summary["active_sources"] == 2
    assert type(summary["active_sources"]) is int
    assert summary["articles_analyzed"] == 3
    assert type(summary["articles_analyzed"]) is int


def test_report_summary_converts_collected_at_strings_to_timestamps():
    # Arrange
    df = pd.DataFrame(
        [
            {"article_id": 1, "source": "InfoMoney", "collected_at": "2026-12-05T15:30:00"},
            {"article_id": 2, "source": "InfoMoney", "collected_at": "2026-12-01T09:15:00"},
            {"article_id": 3, "source": "Valor Econômico", "collected_at": "2026-12-03T12:00:00"},
        ]
    )

    # Act
    summary = build_report_summary(df)

    # Assert
    assert isinstance(summary["period_start"], pd.Timestamp)
    assert isinstance(summary["period_end"], pd.Timestamp)
    assert summary["period_start"] == pd.Timestamp("2026-12-01 09:15:00")
    assert summary["period_end"] == pd.Timestamp("2026-12-05 15:30:00")
    assert summary["days_collected"] == 5


def test_rn25_rn26_weekly_variation_empty_dataframe_returns_zeroed_table_with_nd():
    # Arrange
    empty_df = pd.DataFrame(columns=["bank", "collected_at"])

    # Act
    result = calculate_weekly_variation(empty_df, reference_date="2026-12-03 10:00:00")
    table = result["table"]

    # Assert
    assert result["current_week_start"] == pd.Timestamp("2026-11-30 00:00:00", tz="America/Sao_Paulo")
    assert result["previous_week_start"] == pd.Timestamp("2026-11-23 00:00:00", tz="America/Sao_Paulo")
    assert result["is_partial"] is True
    assert list(table.columns) == ["bank", "previous_week", "current_week", "variation_pct"]
    assert len(table) == len(ALL_BANKS)
    assert (table["previous_week"] == 0).all()
    assert (table["current_week"] == 0).all()
    assert (table["variation_pct"] == "n/d").all()


def test_rn25_weekly_variation_calculates_growth_drop_and_nd_when_previous_below_5():
    # Arrange
    prev_dates = ["2026-11-24 10:00:00"]
    curr_dates = ["2026-12-02 10:00:00"]
    rows = (
        [{"bank": "Itaú", "collected_at": prev_dates[0]}] * 5
        + [{"bank": "Itaú", "collected_at": curr_dates[0]}] * 8
        + [{"bank": "Nubank", "collected_at": prev_dates[0]}] * 10
        + [{"bank": "Nubank", "collected_at": curr_dates[0]}] * 7
        + [{"bank": "Bradesco", "collected_at": prev_dates[0]}] * 5
        + [{"bank": "Bradesco", "collected_at": curr_dates[0]}] * 5
        + [{"bank": "Santander", "collected_at": prev_dates[0]}] * 4
        + [{"bank": "Santander", "collected_at": curr_dates[0]}] * 10
        + [{"bank": "Banco Inter", "collected_at": curr_dates[0]}] * 3
    )
    df = pd.DataFrame(rows)

    # Act
    result = calculate_weekly_variation(df, reference_date="2026-12-03 12:00:00")
    table = result["table"]
    by_bank = table.set_index("bank")

    # Assert
    assert by_bank.loc["Itaú", "previous_week"] == 5
    assert by_bank.loc["Itaú", "current_week"] == 8
    assert by_bank.loc["Itaú", "variation_pct"] == 60.0

    assert by_bank.loc["Nubank", "previous_week"] == 10
    assert by_bank.loc["Nubank", "current_week"] == 7
    assert by_bank.loc["Nubank", "variation_pct"] == -30.0

    assert by_bank.loc["Bradesco", "variation_pct"] == 0.0
    assert by_bank.loc["Santander", "previous_week"] == 4
    assert by_bank.loc["Santander", "variation_pct"] == "n/d"
    assert by_bank.loc["Banco Inter", "previous_week"] == 0
    assert by_bank.loc["Banco Inter", "variation_pct"] == "n/d"

    assert list(table["bank"][:4]) == ["Santander", "Itaú", "Nubank", "Bradesco"]


def test_rn26_weekly_variation_uses_monday_to_sunday_in_sao_paulo_timezone():
    # Arrange
    df = pd.DataFrame(
        [
            # 2026-11-30 02:00 UTC == 2026-11-29 23:00-03:00 (domingo da semana anterior em SP)
            {"bank": "Itaú", "collected_at": pd.Timestamp("2026-11-30 02:00:00", tz="UTC")},
            # 2026-11-30 03:00 UTC == 2026-11-30 00:00-03:00 (segunda 00h da semana atual em SP)
            {"bank": "Itaú", "collected_at": pd.Timestamp("2026-11-30 03:00:00", tz="UTC")},
            # 2026-12-07 02:59 UTC == 2026-12-06 23:59-03:00 (domingo da semana atual em SP)
            {"bank": "Itaú", "collected_at": pd.Timestamp("2026-12-07 02:59:59", tz="UTC")},
            # Fora das duas janelas (semana mais antiga e semana seguinte)
            {"bank": "Itaú", "collected_at": pd.Timestamp("2026-11-23 02:59:59", tz="UTC")},
            {"bank": "Itaú", "collected_at": pd.Timestamp("2026-12-07 03:00:00", tz="UTC")},
        ]
    )

    # Act
    result = calculate_weekly_variation(df, reference_date="2026-12-06 20:00:00")
    by_bank = result["table"].set_index("bank")

    # Assert
    assert result["current_week_start"] == pd.Timestamp("2026-11-30 00:00:00", tz="America/Sao_Paulo")
    assert result["previous_week_start"] == pd.Timestamp("2026-11-23 00:00:00", tz="America/Sao_Paulo")
    assert result["is_partial"] is True
    assert by_bank.loc["Itaú", "previous_week"] == 1
    assert by_bank.loc["Itaú", "current_week"] == 2
    assert by_bank.loc["Itaú", "variation_pct"] == "n/d"


def test_rn26_weekly_variation_uses_current_sao_paulo_week_when_reference_is_none():
    # Arrange
    empty_df = pd.DataFrame(columns=["bank", "collected_at"])

    # Act
    result = calculate_weekly_variation(empty_df)

    # Assert
    assert result["current_week_start"].weekday() == 0
    assert str(result["current_week_start"].tz) == "America/Sao_Paulo"
    assert result["current_week_start"] - result["previous_week_start"] == pd.Timedelta(days=7)
    assert result["is_partial"] is True


def test_rn25_weekly_variation_ignores_unknown_banks_and_supports_custom_universe():
    # Arrange
    df = pd.DataFrame(
        [{"bank": "Banco Fictício", "collected_at": "2026-12-01 10:00:00"}] * 6
        + [{"bank": "Nubank", "collected_at": "2026-11-25 10:00:00"}] * 5
        + [{"bank": "Nubank", "collected_at": "2026-12-01 10:00:00"}] * 6
    )

    # Act
    result = calculate_weekly_variation(
        df,
        all_banks=["Nubank", "Itaú"],
        reference_date="2026-12-02 10:00:00",
    )
    table = result["table"]

    # Assert
    assert set(table["bank"]) == {"Nubank", "Itaú"}
    assert "Banco Fictício" not in set(table["bank"])
    by_bank = table.set_index("bank")
    assert by_bank.loc["Nubank", "variation_pct"] == 20.0
    assert by_bank.loc["Itaú", "variation_pct"] == "n/d"


def test_rn27_detect_daily_peaks_empty_dataframe_returns_expected_columns():
    # Arrange
    empty_df = pd.DataFrame(columns=["bank", "collected_at"])

    # Act
    result = detect_daily_peaks(empty_df)

    # Assert
    assert result.empty
    assert list(result.columns) == [
        "date",
        "mentions",
        "baseline_mean",
        "std",
        "threshold",
        "is_peak",
    ]


def test_rn27_detect_daily_peaks_never_marks_peak_with_less_than_14_prior_days():
    # Arrange
    rows = []
    start = pd.Timestamp("2026-11-01 10:00:00")
    for offset in range(14):
        day = start + pd.Timedelta(days=offset)
        count = 50 if offset == 13 else 1
        rows.extend([{"collected_at": day}] * count)
    df = pd.DataFrame(rows)

    # Act
    result = detect_daily_peaks(df)

    # Assert
    assert len(result) == 14
    assert result["baseline_mean"].isna().all()
    assert result["std"].isna().all()
    assert result["threshold"].isna().all()
    assert (result["is_peak"] == False).all()  # noqa: E712


def test_rn27_detect_daily_peaks_detects_peak_above_mean_plus_2_std_and_ignores_equal():
    # Arrange: 14 dias com média = 3.0 e desvio padrão (ddof=0) = 1.0 -> threshold = 5.0
    start = pd.Timestamp("2026-11-01 10:00:00")
    rows = []
    for offset in range(14):
        day = start + pd.Timedelta(days=offset)
        count = 2 if offset < 7 else 4
        rows.extend([{"collected_at": day}] * count)

    day_15_equal = start + pd.Timedelta(days=14)
    day_16_peak = start + pd.Timedelta(days=15)
    rows.extend([{"collected_at": day_15_equal}] * 5)
    rows.extend([{"collected_at": day_16_peak}] * 10)
    df = pd.DataFrame(rows)

    # Act
    result = detect_daily_peaks(df)

    # Assert
    day_15_row = result.iloc[14]
    assert day_15_row["mentions"] == 5
    assert day_15_row["baseline_mean"] == pytest.approx(3.0)
    assert day_15_row["std"] == pytest.approx(1.0)
    assert day_15_row["threshold"] == pytest.approx(5.0)
    assert bool(day_15_row["is_peak"]) is False

    day_16_row = result.iloc[15]
    assert day_16_row["mentions"] == 10
    assert day_16_row["threshold"] < 10
    assert bool(day_16_row["is_peak"]) is True


def test_rn22_rn27_detect_daily_peaks_fills_missing_days_with_zero_in_daily_series():
    # Arrange: dia 1 com 2 menções, 13 dias vazios (2..14), dia 15 com 0? não — dia 15 com 1 e dia 16 com 5
    start = pd.Timestamp("2026-11-01 10:00:00")
    df = pd.DataFrame(
        [
            {"collected_at": start},
            {"collected_at": start},
            {"collected_at": start + pd.Timedelta(days=14)},
            {"collected_at": start + pd.Timedelta(days=15)},
            {"collected_at": start + pd.Timedelta(days=15)},
            {"collected_at": start + pd.Timedelta(days=15)},
            {"collected_at": start + pd.Timedelta(days=15)},
            {"collected_at": start + pd.Timedelta(days=15)},
        ]
    )

    # Act
    result = detect_daily_peaks(df)

    # Assert
    assert len(result) == 16
    assert list(result["mentions"].iloc[1:14]) == [0] * 13
    assert bool(result.iloc[14]["is_peak"]) is False  # 1 <= threshold (~1.23)
    assert bool(result.iloc[15]["is_peak"]) is True


def test_rn26_rn27_detect_daily_peaks_groups_days_using_sao_paulo_timezone():
    # Arrange: 2026-11-01 02:00 UTC == 2026-10-31 23:00-03:00 (dia anterior em SP)
    rows = [
        {"collected_at": pd.Timestamp("2026-11-01 02:00:00", tz="UTC")},
        {"collected_at": pd.Timestamp("2026-11-01 03:00:00", tz="UTC")},
    ]
    start = pd.Timestamp("2026-11-02 10:00:00", tz="UTC")
    for offset in range(3):
        rows.append({"collected_at": start + pd.Timedelta(days=offset)})
    df = pd.DataFrame(rows)

    # Act
    result = detect_daily_peaks(df, min_history_days=3)

    # Assert
    expected_dates = [
        pd.Timestamp("2026-10-31 00:00:00", tz="America/Sao_Paulo"),
        pd.Timestamp("2026-11-01 00:00:00", tz="America/Sao_Paulo"),
        pd.Timestamp("2026-11-02 00:00:00", tz="America/Sao_Paulo"),
        pd.Timestamp("2026-11-03 00:00:00", tz="America/Sao_Paulo"),
        pd.Timestamp("2026-11-04 00:00:00", tz="America/Sao_Paulo"),
    ]
    assert list(result["date"]) == expected_dates
    assert list(result["mentions"]) == [1, 1, 1, 1, 1]
    assert result.iloc[3]["baseline_mean"] == pytest.approx(1.0)
    assert result.iloc[3]["std"] == pytest.approx(0.0)
    assert bool(result.iloc[3]["is_peak"]) is False
