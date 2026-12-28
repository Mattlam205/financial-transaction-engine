from fastapi import FastAPI

app = FastAPI()

@app.get("/health", status_code = 200)
def health_check():
    return {
             "status": "healthy",
             "service": "financial-transaction-engine"
             }
