from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
import create_database as base
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends
from typing import Optional
from pydantic import BaseModel

from routers.dependencies import get_current_admin

router = APIRouter(
    prefix='/admin',
    tags = ['admin'],
    dependencies=[Depends(get_current_admin)]
)

class User(BaseModel):
    id: int
    email: Optional[str] = None
    fullname: Optional[str] = None
    is_active: Optional[bool] = None

class UserCreate(BaseModel):
    email: str
    fullname: str
    is_active: bool = True

#Получить данные о себе (email, full_name) - по сути дублируем пользовательский вызов
@router.get('/get_admin_data')
def get_admin_data(username: str):
    with Session(base.engine) as session:
        statement = select(base.users).filter_by(fullname = username)
        rows = session.scalar(statement)

    if rows is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return {
        'fullname': rows.fullname,
        'email': rows.email
    }

#Создать/Удалить/Обновить пользователя
#лучше разбить на несколько
@router.post('/create_user')
def create_user(user:UserCreate):
    with Session(base.engine) as session:
        new_user = base.users(
            fullname = user.fullname,
            email = user.email,
            is_active = user.is_active
        )
        session.add(new_user)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=400,
                detail="Пользователь с таким email или fullname уже существует"
            )
    return {"status": "success"}


@router.delete('/delete_user')
def delete_user(username: str):
    with Session(base.engine) as session:
        statement = select(base.users).where(base.users.fullname == username)
        user = session.scalar(statement)

        if user is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        if not user.is_active:
            raise HTTPException(status_code=400, detail="Пользователь уже деактивирован")

        user.is_active = False
        session.commit()

    return {"status": "success", "detail": f"Пользователь {username} деактивирован"}

@router.patch('/update_user')
def update_user(user_data: User):
    with Session(base.engine) as session:
        # 1. Ищем пользователя по user_data.id
        statement = select(base.users).where(base.users.id == user_data.id)
        db_user = session.scalar(statement)

        if db_user is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        # 2. Исключаем id (его не обновляем) и непереданные поля
        update_fields = user_data.model_dump(exclude_unset=True, exclude={"id"})

        if not update_fields:
            raise HTTPException(status_code=400, detail="Не переданы данные для обновления")

        # 3. Обновляем только переданные поля
        for key, value in update_fields.items():
            setattr(db_user, key, value)

        try:
            session.commit()
            session.refresh(db_user)
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=400,
                detail="Пользователь с таким email или fullname уже существует"
            )

    return db_user

#Получить список пользователей и список его счетов с балансами
#лучше разбить на несколько(просмотр всех пользователей, просмотр всех счетов конкретного пользователя)
#просмотр транзакций конкретного пользователя
@router.get('/get_users')
def get_users():
    with Session(base.engine) as session:
        statement = select(base.users)
        rows = session.scalars(statement).all()
    return rows

@router.get('/get_balances')
def get_balances(username: str):
    with Session(base.engine) as session:
        statement = (
            select(base.accounts)
            .join(base.users)
            .where(base.users.fullname == username)
        )
        rows = session.scalars(statement).all()
    return rows

@router.get('/get_transactions')
def get_transactions(user_id: int):
    with Session(base.engine) as session:
        statement = (
            select(base.payment)
            .join(base.accounts, base.payment.account_id == base.accounts.id)
            .where(base.accounts.user_id == user_id)
        )
        user_payments = session.scalars(statement).all()

    return user_payments

@router.post('/open_account')
def open_account(user_id: int):
    with Session(base.engine) as session:
        new_account = base.accounts(
            balance = 0,
            user_id = user_id
        )
        session.add(new_account)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        raise HTTPException(
            status_code=400,
            detail="У пользователя уже есть счет"
        )