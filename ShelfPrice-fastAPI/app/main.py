from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app import models, database
from app.routes import user , permission , auth , product
from app.core.middleware import setup_cors
from app.services.errors import ServiceError

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="FastAPI Backend Setup")
setup_cors(app)


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError):
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message}, headers=headers)

app.include_router(user.router)
app.include_router(permission.router)
app.include_router(auth.router)
app.include_router(product.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to FastAPI Backend!"}
