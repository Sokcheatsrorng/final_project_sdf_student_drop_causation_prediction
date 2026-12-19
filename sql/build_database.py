"""Build the SQLite database and export query results for the project."""

import re
import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "sdf_dropout.db"
SURVEY_PATH = ROOT / "data" / "cleaned" / "cleaned_survey.csv"
SQL_DIRECTORY = ROOT / "sql"
RESULTS_PATH = ROOT / "docs" / "sql_window_results.md"
POWER_BI_EXPORT_DIRECTORY = ROOT / "powerbi" / "star_schema_csv"

SCHEMA_FILES = ("01_ddl_3nf.sql", "02_star_schema.sql")
TABLES_TO_COUNT = (
    "respondent",
    "fact_survey_response",
    "fact_dropout_reason",
    "response_reason",
)
TABLES_TO_EXPORT = (
    "dim_date",
    "dim_gender",
    "dim_study_year",
    "dim_origin",
    "dim_funding_source",
    "dim_living",
    "dim_transport",
    "dim_study_style",
    "dim_dropout_reason",
    "dim_risk_status",
    "fact_survey_response",
    "fact_dropout_reason",
)


def load_schema(connection: sqlite3.Connection) -> None:
    """Create and populate the normalized and star schemas."""
    for filename in SCHEMA_FILES:
        script = (SQL_DIRECTORY / filename).read_text(encoding="utf-8")
        connection.executescript(script)
    connection.commit()


def write_window_query_results(connection: sqlite3.Connection) -> None:
    """Run each window query and save its results as Markdown tables."""
    sql = (SQL_DIRECTORY / "03_window_functions.sql").read_text(encoding="utf-8")
    queries = (
        query
        for query in re.split(r";\s*\n", sql)
        if "SELECT" in query.upper()
    )

    results = []
    for query in queries:
        heading_match = re.search(r"--\s*(Q\w+\.[^\n]*)", query)
        heading = heading_match.group(1) if heading_match else "Query"
        frame = pd.read_sql_query(query, connection)
        results.append(f"### {heading}\n\n{frame.to_markdown(index=False)}\n")

    RESULTS_PATH.write_text("\n".join(results), encoding="utf-8")


def export_power_bi_tables(connection: sqlite3.Connection) -> None:
    """Write star-schema tables as CSV files for Power BI."""
    POWER_BI_EXPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for table in TABLES_TO_EXPORT:
        frame = pd.read_sql_query(f"SELECT * FROM {table}", connection)
        frame.to_csv(POWER_BI_EXPORT_DIRECTORY / f"{table}.csv", index=False)


def main() -> None:
    """Build the database, report row counts, and export analytics files."""
    DATABASE_PATH.unlink(missing_ok=True)

    with sqlite3.connect(DATABASE_PATH) as connection:
        survey = pd.read_csv(SURVEY_PATH)
        survey.to_sql("stg_survey", connection, index=False)

        load_schema(connection)
        write_window_query_results(connection)
        export_power_bi_tables(connection)

        for table in TABLES_TO_COUNT:
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count}")


if __name__ == "__main__":
    main()
