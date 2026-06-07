from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "体育赛事智能管理系统"
    
    DATABASE_URL: str = "sqlite:///./sports_event.db"
    
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    # 审批超时时间（小时）
    APPROVAL_TIMEOUT_HOURS: int = 2
    
    # 反兴奋剂抽检比例
    DOPING_TEST_RATIO: float = 0.1
    
    class Config:
        case_sensitive = True


settings = Settings()
