from pathlib import Path

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

env_path = Path(__file__).parent.resolve().joinpath(".env").as_posix()

class MySettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=env_path,
                                      extra="ignore")
    model_name: str = Field(description="Model's name",
                            min_length=1,
                            default="qwen2.5:7b",
                            examples=["qwen2.5:7b"])
    ollama_api_key:str = Field(default="ollama",
                               min_length=1,
                               description="Api key for requesting model",
                               examples=["ollama"])
    ollama_base_url:str = Field(default="http://localhost:11434/v1",
                            description="Url, where model listens",
                            min_length=1)
    request_timeout:float = Field(default=60.0,
                                  description="Timeout for request",
                                  ge=1)
    @field_validator("model_name", "ollama_api_key", "ollama_base_url")
    @classmethod
    def validate_length_str_fields(cls, value:str, info:ValidationInfo) -> str:
        checked_value = value.strip()
        if not checked_value:
            raise ValueError(f"Field {info.field_name} can't be empty")
        return checked_value


settings = MySettings()

