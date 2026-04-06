from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import httpx
import os

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

FLASK_BASE = "http://127.0.0.1:5000"

async def flask_get(path, token=None):
    try:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{FLASK_BASE}{path}", headers=headers, timeout=10)
        return r.json() if r.status_code == 200 else None
    except:
        return None

async def flask_post(path, payload):
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(f"{FLASK_BASE}{path}", json=payload, timeout=10)
        return r.status_code, r.json()
    except Exception as e:
        return 500, {"error": str(e)}

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})

@app.post("/login")
async def do_login(request: Request, username: str = Form(...), password: str = Form(...)):
    status, data = await flask_post("/api/auth/login", {"username": username, "password": password})
    if status == 200:
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie("token", data["token"], httponly=True)
        resp.set_cookie("username", data["user"]["username"])
        resp.set_cookie("role", data["user"]["role"])
        return resp
    return templates.TemplateResponse("login.html", {
        "request": request,
        "error": data.get("error", "Login failed")
    })

@app.get("/logout")
async def logout():
    resp = RedirectResponse("/", status_code=302)
    resp.delete_cookie("token")
    resp.delete_cookie("username")
    resp.delete_cookie("role")
    return resp

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    token = request.cookies.get("token")
    if not token:
        return RedirectResponse("/", status_code=302)

    role = request.cookies.get("role", "viewer")

    summary  = await flask_get("/api/dashboard/summary", token) or {}
    recent   = await flask_get("/api/dashboard/recent?limit=10", token) or []
    category = await flask_get("/api/dashboard/by-category", token) or []
    rec_data = await flask_get("/api/records/?per_page=50", token) or {}
    records  = rec_data.get("records", []) if isinstance(rec_data, dict) else []

    monthly = []
    if role in ("analyst", "admin"):
        trend = await flask_get("/api/dashboard/monthly-trend", token) or {}
        monthly = trend.get("monthly_trend", []) if isinstance(trend, dict) else []

    users = []
    if role == "admin":
        u_data = await flask_get("/api/users/", token) or {}
        users = u_data.get("users", []) if isinstance(u_data, dict) else []

    return templates.TemplateResponse("dashboard.html", {
        "request":  request,
        "summary":  summary,
        "recent":   recent,
        "category": category,
        "records":  records,
        "monthly":  monthly,
        "users":    users,
        "username": request.cookies.get("username", "user"),
        "role":     role,
    })