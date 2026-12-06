from types import SimpleNamespace

import pandas as pd
import psycopg
import pytest

from database import load_mentions


EXPECTED_COLUMNS = [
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


class FakeCursor:
    def __init__(self, rows, columns, execute_error=None):
        self._rows = rows
        self.description = [SimpleNamespace(name=col) for col in columns]
        self._execute_error = execute_error
        self.executed_queries = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.closed = True
        return False

    def execute(self, query):
        self.executed_queries.append(query)
        if self._execute_error is not None:
            raise self._execute_error

    def fetchall(self):
        return self._rows


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.closed = True
        return False

    def cursor(self):
        return self._cursor


def test_load_mentions_returns_dataframe_from_database_rows(monkeypatch):
    # Arrange
    fake_url = "postgresql://user:pass@localhost:5432/bankradar"
    monkeypatch.setenv("DATABASE_URL", fake_url)

    rows = [
        (
            1,
            "Itaú amplia linha de crédito",
            "https://www.infomoney.com.br/mercados/itau",
            "InfoMoney",
            pd.Timestamp("2026-12-01 10:00:00"),
            None,
            "Itaú",
            "destaque",
            2,
        ),
        (
            2,
            "Bancos ampliam uso do Pix",
            "https://valor.globo.com/financas/pix",
            "Valor Econômico",
            pd.Timestamp("2026-12-02 11:00:00"),
            pd.Timestamp("2026-12-02 09:00:00"),
            "Nubank",
            "citacao",
            1,
        ),
    ]
    fake_cursor = FakeCursor(rows=rows, columns=EXPECTED_COLUMNS)
    fake_conn = FakeConnection(fake_cursor)
    connect_calls = []

    def fake_connect(url):
        connect_calls.append(url)
        return fake_conn

    monkeypatch.setattr(psycopg, "connect", fake_connect)

    # Act
    df = load_mentions()

    # Assert
    assert connect_calls == [fake_url]
    assert len(fake_cursor.executed_queries) == 1
    executed_sql = " ".join(fake_cursor.executed_queries[0].split())
    assert "FROM bankradar.mentions m" in executed_sql
    assert "JOIN bankradar.articles a ON a.id = m.article_id" in executed_sql
    assert fake_cursor.closed is True
    assert fake_conn.closed is True

    assert list(df.columns) == EXPECTED_COLUMNS
    assert len(df) == 2
    assert df.iloc[0]["bank"] == "Itaú"
    assert df.iloc[0]["level"] == "destaque"
    assert df.iloc[0]["body_occurrences"] == 2
    assert df.iloc[1]["bank"] == "Nubank"
    assert df.iloc[1]["level"] == "citacao"


def test_load_mentions_returns_empty_dataframe_preserving_columns_when_no_rows(monkeypatch):
    # Arrange
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/bankradar")
    fake_cursor = FakeCursor(rows=[], columns=EXPECTED_COLUMNS)
    fake_conn = FakeConnection(fake_cursor)
    monkeypatch.setattr(psycopg, "connect", lambda _url: fake_conn)

    # Act
    df = load_mentions()

    # Assert
    assert df.empty
    assert list(df.columns) == EXPECTED_COLUMNS
    assert fake_cursor.closed is True
    assert fake_conn.closed is True


def test_load_mentions_raises_value_error_when_database_url_is_missing(monkeypatch):
    # Arrange
    monkeypatch.delenv("DATABASE_URL", raising=False)
    connect_called = False

    def fake_connect(_url):
        nonlocal connect_called
        connect_called = True
        raise AssertionError("Não deveria tentar conectar sem DATABASE_URL")

    monkeypatch.setattr(psycopg, "connect", fake_connect)

    # Act & Assert
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_mentions()

    assert connect_called is False


def test_load_mentions_propagates_query_error_and_closes_context_managers(monkeypatch):
    # Arrange
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/bankradar")
    fake_cursor = FakeCursor(
        rows=[],
        columns=EXPECTED_COLUMNS,
        execute_error=RuntimeError("database connection lost"),
    )
    fake_conn = FakeConnection(fake_cursor)
    monkeypatch.setattr(psycopg, "connect", lambda _url: fake_conn)

    # Act & Assert
    with pytest.raises(RuntimeError, match="database connection lost"):
        load_mentions()

    assert fake_cursor.closed is True
    assert fake_conn.closed is True
