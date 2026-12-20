from pathlib import Path
from sqlalchemy import text
from src.config import BASE_DIR, get_engine

SQL_FILES = [
    #"sql/01_schema_ddl.sql",
    "sql/02_Cleaning_views.sql",
    "sql/03_cohort_clv.sql",
    "sql/04_ml_feature_mart.sql",
]


def run_sql_file(engine, rel_path: str) -> None:
    sql_path = BASE_DIR / rel_path
    if not sql_path.exists():
        print(f"Skipping (not found): {sql_path}")
        return

    raw_sql = sql_path.read_text(encoding="utf-8")
    statements = [s.strip() for s in raw_sql.split(";") if s.strip()]

    print(f"\nRunning {rel_path} ({len(statements)} statements)...")
    with engine.begin() as conn:
        for i, stmt in enumerate(statements, start=1):
            # Skip pure comment blocks
            non_comment_lines = [
                line for line in stmt.splitlines()
                if line.strip() and not line.strip().startswith("--")
            ]
            if not non_comment_lines:
                continue

            result = conn.execute(text(stmt))
            if result.returns_rows:
                rows = result.fetchmany(5)
                print(f"  [{i}] Preview ({len(rows)} row(s)): {rows}")
    print(f"Completed {rel_path} successfully.")


if __name__ == "__main__":
    engine = get_engine(include_db=True)
    for file_name in SQL_FILES:
        run_sql_file(engine, file_name)
    print("\nAll SQL scripts executed successfully!")