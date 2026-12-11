"""Small runtime migrations for the prototype.

The project intentionally uses ``Base.metadata.create_all`` instead of Alembic.
These additive migrations keep an existing local SQLite/PostgreSQL database
working after the editorial schema gained new columns.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


MIGRATIONS = {
    "question_editorial": {
        "image_attribution": "TEXT",
    },
    "question_sources": {
        "quote": "TEXT DEFAULT ''",
    },
    "quiz_editorial": {
        "time_limit_seconds": "INTEGER DEFAULT 0",
    },
}


def ensure_runtime_schema(engine: Engine) -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, columns in MIGRATIONS.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, sql_type in columns.items():
                if name not in existing:
                    connection.execute(
                        text(f'ALTER TABLE {table} ADD COLUMN {name} {sql_type}')
                    )
