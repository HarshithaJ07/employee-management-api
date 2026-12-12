

from fastapi import FastAPI, Request

from app.database import Base
from app.routers import employees, departments
import time


app = FastAPI(title="Employee API")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()

    response = await call_next(request)

    duration_ms = (time.time() - start) * 1000
    print(f"{request.method} {request.url.path} → {response.status_code} ({duration_ms:.1f} ms)")
    response.headers["X-Process-Time-ms"] = f"{duration_ms:.1f}"
    return response

app.include_router(employees.router)

app.include_router(departments.router)

from app.routers import auth, departments, employees
app.include_router(auth.router)

@app.get("/")
def root():
    return {"Message": "Employee API"}
