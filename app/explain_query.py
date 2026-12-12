from app.database import engine
from sqlalchemy import text

with engine.connect() as connection:
    result = connection.execute(
        text("""
            EXPLAIN ANALYZE
            SELECT *
            FROM posts
            WHERE agent_id = 1
        """)
    )

    print("\nQuery execution plan:")
    for row in result:
        print(row[0])
