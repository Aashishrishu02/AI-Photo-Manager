from sqlalchemy import text
from database.session import engine, Base, DATABASE_URL
import models.models  # Import models to register them on Base.metadata

def init_db():
    print("Initializing database...")
    
    # Check if we are running PostgreSQL and enable pgvector
    if not DATABASE_URL.startswith("sqlite"):
        print("Enabling pgvector extension if not exists...")
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            conn.commit()
            
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Database initialization completed successfully!")

if __name__ == "__main__":
    init_db()
