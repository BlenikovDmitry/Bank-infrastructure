from sqlalchemy.orm import DeclarativeBase, Mapped,mapped_column
from sqlalchemy import create_engine, ForeignKey

'''
При развертывании не забудь:
pip install psycopg2-binary - установить драйвер

Обновить строку подключения
Формат: postgresql+psycopg2://пользователь:пароль@хост:порт/имя_базы
engine = create_engine(
    "postgresql+psycopg2://postgres:your_password@localhost:5432/payment_db",
    echo=True,
)
Добавь ограничение на баланс(должен быть больше нуля)
'''
engine = create_engine("sqlite+pysqlite:///:memory:", echo = True)

class Base(DeclarativeBase):
    pass

class users(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key= True, autoincrement= True)
    email: Mapped[str] = mapped_column(unique=True)
    fullname: Mapped[str] = mapped_column(unique=True)
    is_active: Mapped[bool]


class accounts(Base):
    __tablename__ = 'accounts'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    balance: Mapped[int]
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))


class payment(Base):
    __tablename__ = 'payment'
    transaction_id: Mapped[str] = mapped_column(primary_key=True)
    #сделал поле внешним ключом, чтобы отклонять платежи по несуществующим счетам
    account_id: Mapped[int] = mapped_column(ForeignKey('accounts.id'))
    amount: Mapped[int]


class servants(Base):
    __tablename__ = 'servants'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    login: Mapped[str]
    password: Mapped[str]
    role: Mapped[str]

Base.metadata.create_all(engine)
