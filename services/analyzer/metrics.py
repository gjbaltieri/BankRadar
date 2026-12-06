import pandas as pd


# Lista de bancos que devem aparecer nos rankings, mesmo sem menções
ALL_BANKS: list[str] = [
    "Banco do Brasil",
    "Bradesco",
    "Itaú",
    "Santander",
    "Caixa Econômica Federal",
    "Banco Safra",
    "BTG Pactual",
    "Banco Inter",
    "Nubank",
    "C6 Bank",
    "Banco BMG",
    "Banco Pan",
    "Sicredi",
    "Sicoob",
]


def calculate_ranking(
    df: pd.DataFrame,
    all_banks: list[str] = ALL_BANKS
) -> pd.DataFrame:

    # Conta as menções de cada banco; se não houver dados, inicia todos com zero
    if df.empty:
        counts = pd.Series(0, index=all_banks)
    else:
        # value_counts() conta as ocorrências e reindex() inclui bancos ausentes com zero
        counts = df["bank"].value_counts().reindex(all_banks, fill_value=0)

    # Cria o DataFrame inicial com o nome do banco e sua quantidade de menções
    ranking = pd.DataFrame({
        "bank": counts.index,
        "mentions": counts.values
    })

    # Calcula o total de menções para obter a participação percentual de cada banco
    total = ranking["mentions"].sum()

    # Calcula o Share of Voice (participação percentual nas menções)
    # Evita divisão por zero caso não existam menções
    if total > 0:
        ranking["share_of_voice"] = (
            ranking["mentions"] / total * 100
        ).round(1)
    else:
        ranking["share_of_voice"] = 0.0

    # Define a posição de cada banco no ranking; empates recebem a mesma posição
    ranking["position"] = ranking["mentions"].rank(
        method="min",
        ascending=False
    ).astype(int)

    # Ordena do maior número de menções para o menor
    # Em caso de empate, ordena alfabeticamente pelo nome do banco
    ranking = ranking.sort_values(
        by=["mentions", "bank"],
        ascending=[False, True],
    ).reset_index(drop=True)

    # Retorna somente as colunas necessárias e na ordem desejada
    return ranking[["position", "bank", "mentions", "share_of_voice"]]


def calculate_highlights_ranking(
    df: pd.DataFrame,
    all_banks: list[str] = ALL_BANKS
) -> pd.DataFrame:

    # Se não houver dados, retorna um ranking com todos os bancos zerados
    if df.empty:
        return calculate_ranking(df, all_banks)

    # Filtra somente os registros classificados como destaque
    highlights = df[df["level"] == "destaque"]

    # Reaproveita a função de ranking para calcular as posições e percentuais
    return calculate_ranking(highlights, all_banks)


def calculate_source_matrix(df: pd.DataFrame) -> pd.DataFrame:

    # Se não houver registros, retorna um DataFrame vazio
    if df.empty:
        return pd.DataFrame()

    # Cruza bancos e fontes, contando quantas menções existem em cada combinação
    return pd.crosstab(df["bank"], df["source"])

def build_report_summary(df) -> dict:

    if df.empty: 
        insufficient_data_summary = {
            "period_start" : None,
            "period_end": None,
            "days_collected": 0,
            "insufficient_data": True,
            "active_sources": 0,
            "articles_analyzed": 0
            }
        return insufficient_data_summary    
    period_start  = pd.to_datetime(df["collected_at"].min())
    period_end  = pd.to_datetime(df["collected_at"].max())
    days_collected  = (period_end.normalize() - period_start.normalize()).days + 1

    return {
    "period_start": period_start,
    "period_end": period_end,
    "days_collected": days_collected,
    "insufficient_data": days_collected < 14,
    "active_sources": int(df["source"].nunique()),
    "articles_analyzed": int(df["article_id"].nunique()),
}

TZ = "America/Sao_Paulo"
def _to_sao_paulo(value):
    if isinstance(value, pd.Series):
        return pd.Series([_to_sao_paulo(v) for v in value], index=value.index)

    ts = pd.Timestamp(value)
    return ts.tz_localize(TZ) if ts.tzinfo is None else ts.tz_convert(TZ)


def calculate_weekly_variation(
    df: pd.DataFrame,
    all_banks: list[str] = ALL_BANKS,
    reference_date=None,
) -> dict:
    # 1. Define as segundas-feiras da semana atual e da anterior
    ref = pd.Timestamp.now(tz=TZ) if reference_date is None else _to_sao_paulo(reference_date)
    current_start = ref.normalize() - pd.Timedelta(days=ref.weekday())
    previous_start = current_start - pd.Timedelta(days=7)
    next_start = current_start + pd.Timedelta(days=7)

    # 2. Conta menções por banco nas duas janelas de 7 dias
    if df.empty:
        prev_counts = pd.Series(0, index=all_banks)
        curr_counts = pd.Series(0, index=all_banks)
    else:
        dates = _to_sao_paulo(df["collected_at"])
        prev_df = df[(dates >= previous_start) & (dates < current_start)]
        curr_df = df[(dates >= current_start) & (dates < next_start)]
        prev_counts = prev_df["bank"].value_counts().reindex(all_banks, fill_value=0)
        curr_counts = curr_df["bank"].value_counts().reindex(all_banks, fill_value=0)

    # 3. Calcula a variação banco a banco
    rows = []
    for bank in all_banks:
        prev = int(prev_counts[bank])
        curr = int(curr_counts[bank])
        variation = "n/d" if prev < 5 else round((curr - prev) / prev * 100, 1)
        rows.append({
            "bank": bank,
            "previous_week": prev,
            "current_week": curr,
            "variation_pct": variation,
        })

    table = pd.DataFrame(rows).sort_values(
        by=["current_week", "bank"],
        ascending=[False, True],
    ).reset_index(drop=True)

    return {
        "current_week_start": current_start,
        "previous_week_start": previous_start,
        "is_partial": ref < next_start,
        "table": table,
    }

def detect_daily_peaks(df: pd.DataFrame, min_history_days: int = 14) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["date", "mentions", "baseline_mean", "std", "threshold", "is_peak"])
    results = []

    daily_mentions = _to_sao_paulo(df["collected_at"]).dt.normalize().value_counts().sort_index()
    all_days = pd.date_range(start=daily_mentions.index.min(),end=daily_mentions.index.max(),freq="D")
    daily_mentions = daily_mentions.reindex(all_days, fill_value=0)
    for i, (day, count) in enumerate(daily_mentions.items()):
        if i < min_history_days:
            results.append({
                "date": day,
                "mentions": int(count),
                "baseline_mean": None,
                "std": None,
                "threshold": None,
                "is_peak": False
            })
        else:
            history = daily_mentions.iloc[:i]

            mean = float(history.mean())
            std = float(history.std(ddof=0))
            threshold = mean + (2 * std)
            is_peak = bool(count > threshold and count > 0)

            results.append({
                "date": day,
                "mentions": int(count),
                "baseline_mean": mean,
                "std": std,
                "threshold": threshold,
                "is_peak": is_peak
            })

    return pd.DataFrame(results)
