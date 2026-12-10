from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SERVER = "localhost"
DATABASE = "PokeDex"

DATABASE_URL = f"mssql+pyodbc://@{SERVER}/{DATABASE}?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"

engine = create_engine(DATABASE_URL, echo=True)

SessionLocal  = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal ()
    try:
        yield db
    finally:
        db.close()

# Prueba de conexion
# conexion = engine.connect()
# print("¡Conexión exitosa a SQL Server!")
# conexion.close()