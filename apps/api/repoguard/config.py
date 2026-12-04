from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://repoguard:repoguard@db/repoguard"
    redis_url: str = "redis://redis:6379/0"
    workspace: str = "/data"
    cookie_secure: bool = True
    frontend_origin: str = "http://localhost:3000"
    ai_provider: str = "openai"
    ai_api_key: str = ""
    ai_model: str = "gpt-4.1-mini"
    max_upload_bytes: int = 52428800
    max_repo_bytes: int = 536870912
    max_files: int = 50000
    max_file_bytes: int = 1048576
    process_timeout: int = 300
    session_hours: int = 24


settings = Settings()
