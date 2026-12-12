from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from typing import Optional
import create_database as base

app = FastAPI()
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/postgres", echo=True)

class User(BaseModel):
    email: Optional[str] = None
    fullname: Optional[str] = None
    role_: Optional[str] = None
    is_active: Optional[int] = None

class Account(BaseModel):
    id: int
    balance: int

class Payment(BaseModel):
    id: int
    pay: int
    account_id: int


#Получить данные о себе(email, full_name)
@app.get('/user/get_user_data')
async def get_user_data(username: str):
    with Session(engine) as session:
        statement = select(base.users).filter_by(fullname = username)
        rows = session.scalar(statement)

    if rows is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return {
        'fullname': rows.fullname,
        'email': rows.email
    }

#Получить список своих счетов и балансов
@app.get('/user/get_user_accounts')
async def get_user_accounts(id: int):
    with Session(engine) as session:
        statement = select(base.accounts).filter_by(user_id = id)
        rows = session.scalar(statement)
    return rows

#Получить список своих платежей
@app.get('/user/get_user_payments')
async def get_user_payments(id: int):
    with Session(engine) as session:
        statement = (
            select(base.payment)
            .join(base.accounts)
            .where(base.accounts.user_id == id)
        )
        # Получаем список всех объектов payment для этого пользователя
        user_payments = session.scalars(statement).all()
    return user_payments


#Получить данные о себе (email, full_name)
@app.get('/admin/get_admin_data')
async def get_admin_data():
    pass

#Создать/Удалить/Обновить пользователя
@app.get('/admin/admin_panel')
async def admin_panel():
    pass

#Получить список пользователей и список его счетов с балансами
@app.get('/admin/get_all_users')
async def get_all_users():
    pass