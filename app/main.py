from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.api import auth, athletes, events, results, doping, venues

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="大型综合性体育赛事全流程管理与智能调度系统后端API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(athletes.router, prefix=settings.API_V1_STR)
app.include_router(events.router, prefix=settings.API_V1_STR)
app.include_router(results.router, prefix=settings.API_V1_STR)
app.include_router(doping.router, prefix=settings.API_V1_STR)
app.include_router(venues.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "message": "欢迎使用大型综合性体育赛事全流程管理与智能调度系统",
        "version": "1.0.0",
        "api_docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
