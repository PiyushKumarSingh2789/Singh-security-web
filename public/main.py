from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from auth import hash_password
from database import Base, engine, get_db
from models import User
from schemas import UserRegister

app = FastAPI()

Base.metadata.create_all(bind=engine)


@app.post("/register")
def register(user: UserRegister, db: Session = Depends(get_db)):

    new_user = User(
        username=user.username,
        email=user.email,
        password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "data": {
            "id": new_user.id,
            "username": new_user.username,
            "email": new_user.email
        }
    }