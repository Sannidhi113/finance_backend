# Finance Data Processing and Access Control Backend

A production-ready REST API backend for a **Finance Dashboard System** built with **Python (Flask)** and **MySQL**.  
Designed as a backend developer internship assignment submission.

---

## Table of Contents
1. [Tech Stack](#tech-stack)
2. [Project Structure](#project-structure)
3. [Setup & Installation](#setup--installation)
4. [Running the Application](#running-the-application)
5. [Running Tests](#running-tests)
6. [API Reference](#api-reference)
7. [Role-Based Access Control](#role-based-access-control)
8. [Data Models](#data-models)
9. [Dashboard & Analytics APIs](#dashboard--analytics-apis)
10. [Assumptions & Design Decisions](#assumptions--design-decisions)
11. [Optional Enhancements Implemented](#optional-enhancements-implemented)

---

## Tech Stack

| Layer        | Technology                        |
|--------------|-----------------------------------|
| Language     | Python 3.10+                      |
| Framework    | Flask 3.0                         |
| ORM          | Flask-SQLAlchemy                  |
| Database     | MySQL (via PyMySQL driver)        |
| Auth         | JWT (Flask-JWT-Extended)          |
| Password     | Werkzeug PBKDF2-SHA256 hashing    |
| Testing      | pytest + SQLite in-memory         |

---

## Project Structure

```
finance_backend/
├── app/
│   ├── __init__.py            # App factory, extension init
│   ├── models/
│   │   ├── user.py            # User model + Role constants
│   │   └── record.py          # FinancialRecord model
│   ├── routes/
│   │   ├── auth.py            # /api/auth  — register, login, me
│   │   ├── users.py           # /api/users — admin user management
│   │   ├── records.py         # /api/records — CRUD + filtering
│   │   └── dashboard.py       # /api/dashboard — summary & analytics
│   ├── middleware/
│   │   └── access_control.py  # Role-based decorators
│   └── services/
│       └── seed.py            # Default admin seeder
├── tests/
│   └── test_app.py            # Unit & integration tests
├── config.py                  # Config (MySQL, JWT, secrets)
├── run.py                     # Entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup & Installation

### Prerequisites
- Python 3.10+
- MySQL 8.0+ running locally (or via Docker)
- pip

### 1. Clone / extract the project
```bash
cd finance_backend
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create the MySQL database
```sql
CREATE DATABASE finance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. Configure environment variables
```bash
cp .env.example .env
# Edit .env with your MySQL credentials and secret keys
```

`.env` file:
```
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DB=finance_db
SECRET_KEY=your-long-secret-key
JWT_SECRET_KEY=your-jwt-secret-key
```

---

## Running the Application

```bash
python run.py
```

The server starts at `http://localhost:5000`.

On first run, all tables are auto-created and a **default admin** user is seeded:

| Field    | Value          |
|----------|----------------|
| Username | `admin`        |
| Password | `Admin@1234`   |
| Role     | `admin`        |

> **Change the admin password immediately in production.**

---

## Running Tests

Tests use an in-memory SQLite database — no MySQL required.

```bash
pip install pytest
pytest tests/ -v
```

---

## API Reference

All protected routes require the header:
```
Authorization: Bearer <your_jwt_token>
```

### Auth — `/api/auth`

| Method | Endpoint           | Auth | Description                  |
|--------|--------------------|------|------------------------------|
| POST   | `/register`        | No   | Register a new user (viewer) |
| POST   | `/login`           | No   | Login and receive JWT token  |
| GET    | `/me`              | Yes  | Get current user info        |

#### POST `/api/auth/register`
```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "secret123"
}
```
Response `201`:
```json
{
  "message": "User registered successfully",
  "token": "<jwt>",
  "user": { "id": 2, "username": "alice", "role": "viewer", ... }
}
```

#### POST `/api/auth/login`
```json
{ "username": "admin", "password": "Admin@1234" }
```
Response `200`:
```json
{ "token": "<jwt>", "user": { ... } }
```

---

### Users — `/api/users` *(Admin only)*

| Method | Endpoint        | Description                       |
|--------|-----------------|-----------------------------------|
| GET    | `/`             | List all users (paginated)        |
| GET    | `/<id>`         | Get single user                   |
| PATCH  | `/<id>`         | Update role or active status      |
| DELETE | `/<id>`         | Deactivate a user (soft delete)   |

#### Query filters for `GET /api/users/`
- `?role=viewer|analyst|admin`
- `?is_active=true|false`
- `?page=1&per_page=20`

#### PATCH `/api/users/<id>`
```json
{ "role": "analyst", "is_active": true }
```

---

### Financial Records — `/api/records`

| Method | Endpoint   | Min Role | Description                    |
|--------|------------|----------|--------------------------------|
| GET    | `/`        | viewer   | List records (filtered)        |
| GET    | `/<id>`    | viewer   | Get single record              |
| POST   | `/`        | analyst  | Create a new record            |
| PUT    | `/<id>`    | analyst  | Update a record (partial OK)   |
| DELETE | `/<id>`    | admin    | Soft-delete a record           |

#### Query filters for `GET /api/records/`
- `?type=income|expense`
- `?category=salary`
- `?date_from=2024-01-01`
- `?date_to=2024-12-31`
- `?page=1&per_page=20`

#### POST `/api/records/`
```json
{
  "amount": 5000.00,
  "type": "income",
  "category": "Salary",
  "date": "2024-06-01",
  "notes": "June salary"
}
```
Response `201`:
```json
{
  "message": "Record created",
  "record": {
    "id": 1,
    "amount": 5000.0,
    "type": "income",
    "category": "Salary",
    "date": "2024-06-01",
    "notes": "June salary",
    "created_by": 1,
    "created_at": "...",
    "updated_at": "..."
  }
}
```

---

### Dashboard — `/api/dashboard`

| Method | Endpoint          | Min Role | Description                    |
|--------|-------------------|----------|--------------------------------|
| GET    | `/summary`        | viewer   | Total income, expense, balance |
| GET    | `/by-category`    | viewer   | Breakdown per category         |
| GET    | `/recent`         | viewer   | Latest N records               |
| GET    | `/monthly-trend`  | analyst  | Monthly trend by year          |
| GET    | `/weekly-trend`   | analyst  | Weekly trend (past N weeks)    |

#### GET `/api/dashboard/summary`
```json
{
  "total_income": 15000.0,
  "total_expenses": 6200.0,
  "net_balance": 8800.0
}
```

#### GET `/api/dashboard/monthly-trend?year=2024`
```json
{
  "year": 2024,
  "monthly_trend": [
    { "month": 1, "income": 5000.0, "expense": 2000.0, "net": 3000.0 },
    ...
  ]
}
```

#### GET `/api/dashboard/by-category?type=expense`
```json
[
  { "category": "Rent", "type": "expense", "total": 15000.0 },
  { "category": "Food", "type": "expense", "total": 3200.0 }
]
```

---

## Role-Based Access Control

Three roles with clearly enforced permissions:

| Action                          | Viewer | Analyst | Admin |
|---------------------------------|:------:|:-------:|:-----:|
| View dashboard summary          | ✅     | ✅      | ✅    |
| View recent activity            | ✅     | ✅      | ✅    |
| View records (list/detail)      | ✅     | ✅      | ✅    |
| View category totals            | ✅     | ✅      | ✅    |
| View monthly/weekly trends      | ❌     | ✅      | ✅    |
| Create financial records        | ❌     | ✅      | ✅    |
| Update financial records        | ❌     | ✅      | ✅    |
| Delete (soft) financial records | ❌     | ❌      | ✅    |
| Manage users (list/update/del)  | ❌     | ❌      | ✅    |

Access control is enforced via **decorator-based middleware** (`require_role`, `require_admin`, `require_analyst`, `require_viewer`) applied directly on route functions. Violations return `403 Forbidden` with a clear error message.

---

## Data Models

### User
| Column     | Type         | Notes                              |
|------------|--------------|------------------------------------|
| id         | INT PK       | Auto-increment                     |
| username   | VARCHAR(80)  | Unique, indexed                    |
| email      | VARCHAR(120) | Unique, indexed                    |
| password   | VARCHAR(255) | PBKDF2-SHA256 hashed               |
| role       | VARCHAR(20)  | viewer / analyst / admin           |
| is_active  | BOOLEAN      | Soft enable/disable                |
| created_at | DATETIME     |                                    |
| updated_at | DATETIME     | Auto-updated on change             |

### FinancialRecord
| Column     | Type           | Notes                            |
|------------|----------------|----------------------------------|
| id         | INT PK         | Auto-increment                   |
| amount     | DECIMAL(15,2)  | Must be > 0                      |
| type       | VARCHAR(10)    | income / expense                 |
| category   | VARCHAR(50)    |                                  |
| date       | DATE           | YYYY-MM-DD                       |
| notes      | TEXT           | Optional                         |
| is_deleted | BOOLEAN        | Soft delete flag                 |
| created_by | FK → users.id  |                                  |
| created_at | DATETIME       |                                  |
| updated_at | DATETIME       | Auto-updated on change           |

---

## Assumptions & Design Decisions

1. **JWT-based Auth**: Stateless token auth chosen over sessions for API usability and simplicity. Tokens expire after 12 hours.
2. **Soft Deletes**: Both users (`is_active=False`) and records (`is_deleted=True`) are soft-deleted to preserve data integrity and audit history.
3. **Role elevation via Admin**: New users always register as `viewer`. Only an admin can promote to `analyst` or `admin` via `PATCH /api/users/<id>`.
4. **Decimal precision**: Amounts stored as `DECIMAL(15, 2)` to avoid floating-point errors in financial calculations.
5. **Pagination**: All list endpoints support `?page` and `?per_page` to prevent large payload responses.
6. **Test isolation**: Tests run on SQLite in-memory so no MySQL setup is needed for CI/testing.
7. **App factory pattern**: Used `create_app()` to allow different configs per environment (dev, test, prod).

---

## Optional Enhancements Implemented

- ✅ **JWT Authentication** (token-based, 12h expiry)
- ✅ **Pagination** on all listing endpoints
- ✅ **Soft delete** for both users and financial records
- ✅ **Unit & integration tests** covering auth, RBAC, CRUD, validation, dashboard
- ✅ **Search/filter** by type, category, date range
- ✅ **Weekly and monthly trend** analytics

---

## Error Response Format

All errors follow a consistent JSON format:

```json
{ "error": "Human-readable error message" }
```
Or for validation errors:
```json
{ "errors": ["amount must be a positive number", "date must be in YYYY-MM-DD format"] }
```

HTTP status codes used:
- `200` OK, `201` Created
- `400` Bad Request (validation)
- `401` Unauthorized (missing/invalid token)
- `403` Forbidden (insufficient role)
- `404` Not Found
- `409` Conflict (duplicate username/email)
