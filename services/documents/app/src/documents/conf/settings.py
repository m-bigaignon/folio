from typing import Annotated, ClassVar, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

type PortRange = Annotated[int, Field(ge=0, le=65535)]


class Settings(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="DOCUMENTS_",
        env_file=".env",
        env_file_encoding="utf-8",
    )
    service_name: str = "documents"
    environment: Literal["dev", "prod"] = "prod"
    log_level: Literal["debug", "info", "warning", "error", "critical"] = "info"
    log_format: Literal["console", "json"] = "json"
    host: str = "localhost"
    port: PortRange = 8000
