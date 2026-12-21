from pydantic import BaseModel
from fastapi import FastAPI
from routers import user, admin

app = FastAPI()
app.include_router(user.router)
app.include_router(admin.router)


class Account(BaseModel):
    id: int
    balance: int

class Payment(BaseModel):
    id: int
    pay: int
    account_id: int


