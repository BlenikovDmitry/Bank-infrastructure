from fastapi import FastAPI
from routers import user, admin, webhook

app = FastAPI()
app.include_router(user.router)
app.include_router(admin.router)
app.include_router(webhook.router)
