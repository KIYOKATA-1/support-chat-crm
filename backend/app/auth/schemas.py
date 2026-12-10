from pydantic import BaseModel, Field, SecretStr


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr


class SessionResponse(BaseModel):
    username: str
    role_id: int
