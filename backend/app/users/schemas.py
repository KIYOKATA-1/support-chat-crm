from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ClientCreate(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role_id: int
