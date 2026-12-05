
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
