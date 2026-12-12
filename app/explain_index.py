from app.database import engine
from sqlalchemy import text

with engine.connect() as connection:
    connection.execute(text("SET enable_seqscan = OFF"))

    result = connection.execute(
        text("""
            EXPLAIN ANALYZE
            SELECT *
            FROM posts
            WHERE agent_id = 1
        """)
    )

    print("\nExecution plan with sequential scans disabled:")
    for row in result:
        print(row[0])
