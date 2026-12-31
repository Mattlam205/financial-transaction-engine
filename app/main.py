from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routers import users

app = FastAPI()
app.include_router(users.router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # An error's input can include the entire request body, including passwords.
    detail = [
        {key: error[key] for key in ("loc", "msg", "type")}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get("/health", status_code = 200)
def health_check():
    return {
             "status": "healthy",
             "service": "financial-transaction-engine"
             }
