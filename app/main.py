from fastapi import FastAPI

app = FastAPI(
    title="userCenter",
    description="用户管理中心",
    version="1.0.0"
)


@app.get("/health")
def health():
    return {"status": "ok"}