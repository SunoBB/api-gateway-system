from fastapi import FastAPI
from app.core.database import Base, engine
from app.modules.users.controllers import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="User Service")
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "healthy"}
