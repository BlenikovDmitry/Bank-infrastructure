from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


# 1. Зависимость для любого авторизованного пользователя
def get_current_user(token: str = Depends(oauth2_scheme)):
  try:
    # Ваша логика декодирования JWT-токена и поиска юзера в БД
    payload = jwt.decode(token, "SECRET_KEY", algorithms=["HS256"])
    user_id = payload.get("sub")
    role = payload.get("role")  # Например, "user" или "admin"
    if user_id is None:
      raise HTTPException(
          status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный токен"
      )
    return {"id": user_id, "role": role}  # Или объект User из SQLAlchemy
  except jwt.PyJWTError:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Токен недействителен или истек",
    )


# 2. Зависимость только для админа (надстройка над первой)
def get_current_admin(current_user=Depends(get_current_user)):
  # Если используете объект SQLAlchemy, замените на current_user.role != "admin"
  if current_user.get("role") != "admin":
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Недостаточно прав (требуется роль админа)",
    )
  return current_user