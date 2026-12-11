from fastapi import FastAPI

app = FastAPI()

#Получить данные о себе(id, email, full_name)
@app.get('/user/get_user_data')
async def get_user_data():
    pass

#Получить список своих счетов и балансов
@app.get('/user/get_user_accounts')
async def get_user_accounts():
    pass

#Получить список своих платежей
@app.get('/user/get_user_payments')
async def get_user_payments():
    pass


#Получить данные о себе (id, email, full_name)
@app.get('/admin/get_admin_data')
async def get_admin_data():
    pass

#Создать/Удалить/Обновить пользователя
@app.get('/admin/admin_panel')
async def admin_panel():
    pass

#Получить список пользователей и список его счетов с балансами
@app.get('/admin/get_all_users')
async def et_all_users():
    pass