from fastapi import FastAPI, Request, Form, Response, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
import atexit
import uuid

from pydantic import ValidationError

from models import UserRegister

from database import Database
from fastapi import HTTPException


app = FastAPI()
db = Database("books.db")

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

sessions = {}

@atexit.register
def close_db():
    db.close()

def get_current_email(request: Request) -> str:
    session_id = request.cookies.get("session_id")
    if not session_id:
        return None
    return sessions.get(session_id)

def get_user_or_redirect(request: Request):
    email = get_current_email(request)
    if not email:
        return RedirectResponse("/login", status_code=303)
    user = db.get_user_by_email(email)
    if not user:
        return RedirectResponse("/login", status_code=303)
    return user


@app.get("/", response_class=HTMLResponse)
def read_index(request: Request, email: str = Depends(get_current_email)):
    books = db.get_books()

    return templates.TemplateResponse("index.html", {"request": request, "books": books, "email": email})

@app.get("/book", response_class=HTMLResponse)
def read_index(request: Request):
    return templates.TemplateResponse("book.html", {"request": request, "title": "Главная"})


@app.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    # Показываем форму регистрации
    return templates.TemplateResponse("register.html", {"request": request, "title": "Регистрация", "errors": {}})


@app.post("/register", response_class=HTMLResponse)
def register(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    errors = {}
    try:
        # Пробуем создать объект модели с данными из формы
        user = UserRegister(username=username, email=email, password=password)
    except ValidationError as e:
        # Если валидатор выдал ошибки, собираем их для отображения
        for err in e.errors():
            field = err['loc'][0]
            msg = err['msg']
            errors[field] = msg
        # Возвращаем форму с ошибками и сохранёнными значениями
        return templates.TemplateResponse("register.html", {
            "request": request,
            "title": "Регистрация",
            "errors": errors,
            "username": username,
            "email": email
        })

    # Если ошибок нет — регистрируем пользователя (логика регистрации)
    # Здесь, просто выводим подтверждение
    return templates.TemplateResponse("login.html", {"request": request, "title": "Успех", "user": user})

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login(request: Request, response: Response, email: str = Form(...), password: str = Form(...)):
    user = db.get_user_by_email(email)
    if not user or user["password"] != password:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Неверный логин или пароль"})
    # Генерируем session_id
    session_id = str(uuid.uuid4())
    sessions[session_id] = email
    response = RedirectResponse(url="/", status_code=302)
    response.set_cookie(key="session_id", value=session_id, httponly=True)
    return response

@app.get("/logout")
def logout(response: Response, request: Request):
    session_id = request.cookies.get("session_id")
    if session_id and session_id in sessions:
        del sessions[session_id]
    response = RedirectResponse(url="/", status_code=302)
    response.delete_cookie("session_id")
    return response

@app.get("/profile", response_class=HTMLResponse)
def profile(request: Request, email: str = Depends(get_current_email)):
    if not email:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("profile.html", {"request": request, "email": email})


@app.post("/cart/add")
def add_book_to_cart(request: Request, book_id: int = Form(...)):
    db.create_cart_table()
    user = get_user_or_redirect(request)
    if isinstance(user, RedirectResponse):
        return user  # ⬅ пользователь не авторизован
    db.add_to_cart(user["id"], book_id)
    return RedirectResponse("/cart", status_code=303)

@app.post("/cart/remove")
def remove_book_from_cart(request: Request, book_id: int = Form(...)):
    db.create_cart_table()
    user = get_user_or_redirect(request)
    if isinstance(user, RedirectResponse):
        return user
    db.remove_from_cart(user["id"], book_id)
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart", response_class=HTMLResponse)
def show_cart(request: Request):
    db.create_cart_table()
    user = get_user_or_redirect(request)
    if isinstance(user, RedirectResponse):
        return user
    cart_items = db.get_cart(user["id"])
    return templates.TemplateResponse("cart.html", {
        "request": request,
        "cart_items": cart_items,
        "name": user["name"]
    })


