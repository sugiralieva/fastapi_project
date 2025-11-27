from pydantic import BaseModel, EmailStr, validator
import re

class UserRegister(BaseModel):
    username: str
    email: EmailStr  # встроенная валидация email
    password: str

    @validator('username')
    def username_length(cls, v):
        if not (3 <= len(v) <= 20):
            raise ValueError('Логин должен быть от 3 до 20 символов')
        return v

    @validator('password')
    def password_complexity(cls, v):
        if len(v) < 8:
            raise ValueError('Пароль должен быть не менее 8 символов')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Пароль должен содержать хотя бы одну заглавную букву')
        if not re.search(r'\d', v):
            raise ValueError('Пароль должен содержать хотя бы одну цифру')
        if not re.search(r'[^\w\s]', v):
            raise ValueError('Пароль должен содержать хотя бы один специальный символ')
        return v
