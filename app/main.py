from fastapi import FastAPI

APP_VERSION = "1.1.0"

app = FastAPI(
    title="DevOps Hands-on Lab",
    description="Python FastAPI Application",
    version=APP_VERSION
)


@app.get("/")
def home():
    return {
        "message": "Welcome to my DevOps learning journey",
        "application": "devops-python-app"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/version")
def version():
    return {
        "version": APP_VERSION
    }