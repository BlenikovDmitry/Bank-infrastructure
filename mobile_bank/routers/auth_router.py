from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
import jwt

# Создаем сам роутер, который искал FastAPI
router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
  if form_data.username == "admin" and form_data.password == "1234":
    token_data = {"sub": "1", "role": "admin"}
    access_token = jwt.encode(token_data, "SECRET_KEY", algorithm="HS256")
    return {"access_token": access_token, "token_type": "bearer"}

  if form_data.username == "user" and form_data.password == "1234":
    token_data = {"sub": "2", "role": "user"}
    access_token = jwt.encode(token_data, "SECRET_KEY", algorithm="HS256")
    return {"access_token": access_token, "token_type": "bearer"}

  raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Неверный логин или пароль",
      headers={"WWW-Authenticate": "Bearer"},
  )
