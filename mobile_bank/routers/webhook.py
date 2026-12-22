from pydantic import BaseModel
from fastapi import FastAPI, HTTPException, status, APIRouter
import hashlib
import hmac
import create_database as base
from sqlalchemy.orm import Session
from sqlalchemy import update

from create_database import accounts

router = APIRouter(
    prefix='/webhook',
    tags = ['webhook']
)

'''
пример транзакции
"transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b", 
"user_id": 1, 
"account_id": 1, 
"amount": 100, 
"signature": 
"7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
'''

secret_key = '1234'
# модель для валидации запроса с вебхука
class webhookpayment(BaseModel):
    transaction_id: str
    user_id: int
    account_id: int
    amount: int
    signature: str


def check_signature(payment: webhookpayment, secret: str) -> bool:
    # Алфавитный порядок ключей: account_id, amount, transaction_id, user_id + secret_key
    raw_str = f"{payment.account_id}{payment.amount}{payment.transaction_id}{payment.user_id}{secret}"
    expected_sig = hashlib.sha256(raw_str.encode("utf-8")).hexdigest()

    return hmac.compare_digest(expected_sig, payment.signature)


'''
точка для вебхука
получаем данные от вебхука
пишем в базу данных транзакцию
обновляем баланс
'''


@router.post('/getpayment')
async def get_payment(payment: webhookpayment):
    if not check_signature(payment, secret_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid signature"
        )

    with Session(base.engine) as session:
        new_payment = base.payment(
            transaction_id = payment.transaction_id,
            account_id = payment.account_id,
            amount = payment.amount
        )
        session.add(new_payment)
        stmt = (
            update(accounts)
            .where(accounts.user_id == payment.user_id)
            .values(balance=accounts.balance + 500)
        )
        session.execute(stmt)
        session.commit()

    return {"result": "success"}


