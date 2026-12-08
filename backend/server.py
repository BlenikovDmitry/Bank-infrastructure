from fastapi import FastAPI, HTTPException, Query
from requests import Session
from sqlalchemy import create_engine, select
import create_database as base

import bdfunctions as bd
from typing import Optional
import config as conf
from datetime import datetime, timedelta, timezone
from typing import Annotated, List
import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import hashlib
import hmac



app = FastAPI()
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/postgres", echo=True)

@app.get('/test/database')
async def check_connection():
    with Session(engine) as session:
        query = select(base.users)
        users = session.scalars(query).all()
        for u in users:
            print(u.id, u.price, u.quantity)


"""
//////////////////////////////////////////////////////////////////////
блок авторизации
честно написала нейронка, я только проверял и добавил код дергающий пользователя из базы
!!! дописать кодирование/ декодирование пароля
"""
secret_key = '1234'
algo = 'HS256'
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="user/login")
#модель для проверки полномочий пользователя
class UserResponse(BaseModel):
    username: str
    role: str

#модель для логина пользователя
class UserLogin(BaseModel):
    login: str
    password: str
    role: str
    
@app.post('/user/login')
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    
    query = "select login, password, role from servants where login = %s"
    values = (form_data.username,)
    res =  bd.base_get_data_save(connection, query, values)
    if not res:
        raise HTTPException(status_code=404, detail="User not found")
    else:
        user = UserLogin(**res[0])
    
    if not user or form_data.password != user.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
        )
    
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    # ВАЖНО: Добавляем роль ("role") прямо в payload токена!
    payload = {
        "sub": user.login,
        "role": user.role, 
        "exp": expire
    }
    token = jwt.encode(payload, secret_key, algorithm=algo)

    return {"access_token": token, "token_type": "bearer"}

# Измененная базовая проверка: теперь она возвращает Pydantic-модель с ролью
async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> UserResponse:
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algo])
        username: str = payload.get("sub")
        role: str = payload.get("role")  # Достаем роль из JWT
        
        if username is None or role is None:
            raise HTTPException(status_code=401, detail="Невалидный токен")
            
        return UserResponse(username=username, role=role)
        
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Токен истек или невалиден")

# КЛАСС-ЗАВИСИМОСТЬ ДЛЯ ПРОВЕРКИ РОЛЕЙ
class RoleChecker:
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: Annotated[UserResponse, Depends(get_current_user)]):
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="У вас недостаточно прав для выполнения этой операции"
            )
        return current_user


"""
конец блока авторизиции
/////////////////////////////////////////////////////////////////////
"""

#пользователь - клиент
class User(BaseModel):
    id: int
    email: str
    fullname: str
    role_: str
    is_active: int

#пользователь для записи в БД
class User_Create(BaseModel):
    email: str
    fullname: str
    role_: str
    is_active: int
    
#пользователь для обновления записи в БД
class User_Patch(BaseModel):
    email: Optional[str] = None
    fullname: Optional[str] = None
    role_: Optional[str] = None
    is_active: Optional[int] = None
    
#счет
class Account(BaseModel):
    id: int
    balance: int

#платеж
class Payment(BaseModel):
    id: int
    pay: int
    account_id: int


users_list: list[User] = []
'''
создаем подключение и указываем флаг чтобы соединение создавалось только один раз
если БД упадет и подключение разорвется, то что будет?
'''
connection = None
flag = False
if not flag:
    connection = bd.base_connect()
    flag = True


@app.get('/')
async def root():
    return {
        'message': '1'
        }

'''
Пользовательская часть
+ Получить данные о себе(id, email, full_name) 
+ Получить список своих счетов и балансов 
+ Получить список своих платежей
'''
@app.get('/user')
async def get_user_info(
    user_access: Annotated[UserResponse, Depends(RoleChecker(["admin", "user"]))],
    user_id: Optional[int] = Query(None, description = "по ид пользователя"),
    fullname: Optional[str] = Query(None, description = "по имени пользователя")
    ):

    if user_id is None and fullname is None:
        raise HTTPException(status_code = 400, detail = 'нет ни id ни имени пользователя')

    
    if user_id is not None:
        query = "select * from users where id = %s and is_active = 1"
        values = (user_id,)
    else:
        query = "select * from users where fullname = %s and is_active = 1"
        values = (fullname,)
        
    '''
    находим пользователя, проводим валидацию, отдаем клиенту
    проверяем что пользователь видит только себя
    '''
    res =  bd.base_get_data_save(connection, query, values)
    if not res:
        raise HTTPException(status_code=404, detail="User not found")
    else:
        current_user = User(**res[0])
        #если в классе авторизации имя не совпадает с полученным из БД - выдаем ошибку пользователю независимо от роли(для админа есть свои ендпоинты)
        if user_access.username is not None and current_user.fullname != user_access.username and user_access.role != 'admin':
            raise HTTPException(status_code=403, detail="Вы можете запросить только себя")
        return {
            'message': current_user
            }

@app.get('/user/accounts')
async def get_user_accounts(
    user_access: Annotated[UserResponse, Depends(RoleChecker(["admin", "user"]))],
    user_id: Optional[int] = Query(None, description = "по ид пользователя")
    ):

    if user_id is None:
        raise HTTPException(status_code = 400, detail = 'нет ни id пользователя')
    '''
    найти все счета пользователя, заполнить сущность accounts и отдать клиенту
    accounts - список объектов класса Account
    '''
    query = "select * from accounts where user_id = %s"
    values = (user_id,)
    res =  bd.base_get_data_save(connection, query, values)
    if not res:
        raise HTTPException(status_code=404, detail="Accounts not found")
    else:
        current_user = unpack_data_accounts(res)
        return {
            'message': current_user
            }
'''
вспомогательная функция - распаковка результатов sql запросов для заполнения списка платежей юзера
'''
def unpack_data_payments(data):
    result = []
    for elem in data:
        tmp = Payment(**elem)
        result.append(tmp)
    return result

'''
вспомогательная функция - распаковка результатов sql запросов для заполнения списка счетов юзера
'''
def unpack_data_accounts(data):
    result = []
    for elem in data:
        tmp = Account(**elem)
        result.append(tmp)
    return result
        
    
    
@app.get('/user/payments')
async def get_user_payments(
    user_access: Annotated[UserResponse, Depends(RoleChecker(["admin", "user"]))],
    user_id: Optional[int] = Query(None, description = "по ид пользователя")
    ):

    if user_id is None:
        raise HTTPException(status_code = 400, detail = 'нет ни id пользователя')
    '''
    найти все платежи пользователя, заполнить сущность Payment и  отдать клиенту
    payments - список объектов класса Payment
    '''
    query = "SELECT p.id AS id, p.pay AS pay, p.account_id FROM payment p JOIN accounts a ON p.account_id = a.id JOIN users u ON a.user_id = u.id WHERE u.id = %s"
    values = (user_id,)
    res =  bd.base_get_data_save(connection, query, values)
    if not res:
        raise HTTPException(status_code=404, detail="Payments not found")
    else:
        current_user = unpack_data_payments(res)
        return {
            'message': current_user


            }
'''
Админская часть
+ создать пользователя
+ удалить пользователя
+ обновить пользователя
+ получить список пользователей с их балансами
'''
@app.post('/admin/user/create')
async def create_user(user: User_Create, user_access: Annotated[UserResponse, Depends(RoleChecker(["admin"]))]):
    '''
    метод создает пользователя в БД
    '''
    user = user.model_dump()
    query = "INSERT INTO users (email, fullname, role_, is_active) VALUES (%s, %s, %s, %s)"
    values = (user['email'], user['fullname'], user['role_'], user['is_active'])
    if user['role_'] in conf.user_roles:
        bd.base_post_data(connection, query, values)
        return { 'result': 'success'}
    else:
        raise HTTPException(status_code=400, detail="Invalid user role")
        

@app.delete('/admin/user/delete')
async def delete_user(
    user_access: Annotated[UserResponse, Depends(RoleChecker(["admin"]))],
    user_id: Optional[int] = Query(None, description = "по ид пользователя"),
    fullname: Optional[str] = Query(None, description = "по имени пользователя")
    ):
    '''
    метод переводит пользователя из состояния is_active = 1 в состояние is_active = 0
    такой метод нужен для того, чтобы вести архивные данные
    '''

    if user_id is None and fullname is None:
        raise HTTPException(status_code = 400, detail = 'нет ни id ни имени пользователя')

    # Меняем логику с DELETE на UPDATE
    if user_id is not None:
        query = "UPDATE users SET is_active = %s WHERE id = %s"
        values = (0, user_id)
    else:
        query = "UPDATE users SET is_active = %s WHERE fullname = %s"
        values = (0, fullname)
    '''
    метод находит пользователя по id и удаляет его из БД
    '''
    bd.delete_user(connection, query, values)
    return { 'result': 'success'}
    
@app.patch('/admin/user/update')
async def patch_user(
    user_access: Annotated[UserResponse, Depends(RoleChecker(["admin"]))],
    patched_user: User_Patch,
    user_id: Optional[int] = Query(None, description = "по ид пользователя"),
    fullname: Optional[str] = Query(None, description = "по имени пользователя")
    ):
    '''
    метод изменяет уже созданного пользователя
    '''
    '''
    проверяем, введены ли имя пользователя или id пользователя и проверяем, верно ли введена роль
    '''
    if user_id is None and fullname is None:
        raise HTTPException(status_code = 400, detail = 'нет ни id ни имени пользователя')
    if patched_user.role_ not in conf.user_roles:
        raise HTTPException(status_code=400, detail="Invalid user role")
    '''
    метод находит пользователя по id или по имени пользователя и обновляет поля
    '''
    changes = patched_user.model_dump(exclude_unset = True)
    set_clause = ", ".join([f"{key} = %s" for key in changes.keys()])
    if user_id is not None:
        query = f"UPDATE users SET {set_clause} WHERE id = %s"
        values = list(changes.values()) + [user_id]
    if fullname is not None:
        query = f"UPDATE users SET {set_clause} WHERE fullname = %s"
        values = list(changes.values()) + [fullname]
        
    bd.base_post_data(connection, query, values)
    return { 'result': 'success'}

@app.get('/admin/user/get/users')
async def get_all_users(user_access: Annotated[UserResponse, Depends(RoleChecker(["admin"]))]):
    '''
    метод выводит список всех пользователей и их балансов
    '''
    query = "select u.id, u.fullname, u.email, a.balance from users u left join accounts a on a.user_id = u.id where u.is_active != 0"
    res =  bd.base_get_data_save(connection, query)
    if not res:
        raise HTTPException(status_code=404, detail="Payments not found")
    else:
        return {
            'message': res

            }

'''
пример транзакции
"transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b", 
"user_id": 1, 
"account_id": 1, 
"amount": 100, 
"signature": 
"7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
'''
#модель для валидации запроса с вебхука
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
@app.post('/webhook/getpayment')
async def get_payment(payment: webhookpayment):
    if not check_signature(payment, secret_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid signature"
        )
    query = "INSERT INTO payment (transaction_id, user_id, account_id, amount) VALUES (%s, %s, %s, %s)"
    values = (payment.transaction_id, payment.user_id, payment.account_id, payment.amount)
    bd.base_post_data(connection, query, values)

    query = "UPDATE accounts SET balance = balance + %s WHERE user_id = %s AND id = %s"
    values = (payment.amount, payment.user_id, payment.account_id)
    bd.base_post_data(connection, query, values)
    
    
    return {"result": "success"}
