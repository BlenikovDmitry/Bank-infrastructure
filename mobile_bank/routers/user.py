from fastapi import APIRouter, Depends
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
import create_database as base
from routers.dependencies import get_current_user

router = APIRouter(
    prefix='/user',
    tags = ['user'],
    dependencies=[Depends(get_current_user)]
)

#Получить данные о себе(email, full_name)
@router.get('/get_user_data')
def get_user_data(username: str):
    with Session(base.engine) as session:
        statement = select(base.users).filter_by(fullname = username)
        rows = session.scalar(statement)

    if rows is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return {
        'fullname': rows.fullname,
        'email': rows.email
    }

#Получить список своих счетов и балансов
@router.get('/get_user_accounts')
def get_user_accounts(id: int):
    with Session(base.engine) as session:
        statement = select(base.accounts).filter_by(user_id = id)
        rows = session.scalars(statement).all()
    return rows

#Получить список своих платежей
@router.get('/get_user_payments')
def get_user_payments(id: int):
    with Session(base.engine) as session:
        statement = (
            select(base.payment)
            .join(base.accounts)
            .where(base.accounts.user_id == id)
        )
        # Получаем список всех объектов payment для этого пользователя
        user_payments = session.scalars(statement).all()
    return user_payments
