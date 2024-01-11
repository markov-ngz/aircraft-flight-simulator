from fastapi.testclient import TestClient
from app.main import app
from app import schemas, models
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings
from sqlalchemy import create_engine
from app.database import get_db, Base

# added _test to the database to connect to test databse
SQLALCHEMY_DATABASE_URL = f"postgresql://{settings.database_username}:{settings.database_password}@{settings.database_hostname}:{settings.database_port}/{settings.database_name}_test"

engine = create_engine(SQLALCHEMY_DATABASE_URL)

TestingSessionLocal = sessionmaker( bind=engine, autocommit=False, autoflush=False)

models.Base.metadata.create_all(bind=engine)

# Dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)



def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "welcome to my api"}

def test_login():
    response = client.post("/users",json={"email":"test3@gmail.com","password":"123"})
    new_user = schemas.UserOut(**response.json())
    assert response.status_code == 201
    assert new_user.email == "test3@gmail.com"