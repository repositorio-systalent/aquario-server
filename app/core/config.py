from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    esp32_base_url: str = "http://192.168.15.106"
    panel_user: str = "admin"
    panel_pass: str = "admin123"

    mysql_host: str = "db"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "root123"
    mysql_database: str = "aquario_auto"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()