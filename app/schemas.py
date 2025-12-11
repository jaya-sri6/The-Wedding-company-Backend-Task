from pydantic import BaseModel, Field, constr, validator
from typing import Optional
import re


class OrgCreateRequest(BaseModel):
    organization_name: constr(strip_whitespace=True, min_length=1)
    email: str
    password: constr(min_length=6, max_length=72)

    @validator('email')
    def email_must_be_valid(cls, v):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError('invalid email format')
        return v


class OrgUpdateRequest(BaseModel):
    organization_name: constr(strip_whitespace=True, min_length=1)
    new_organization_name: Optional[constr(strip_whitespace=True, min_length=1)] = None
    email: Optional[str] = None
    password: Optional[constr(min_length=6, max_length=72)] = None

    @validator('email', pre=True, always=True)
    def email_must_be_valid(cls, v):
        if v is None:
            return v
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError('invalid email format')
        return v


class OrgGetRequest(BaseModel):
    organization_name: constr(strip_whitespace=True, min_length=1)


class AdminLoginRequest(BaseModel):
    email: str
    password: constr(min_length=6, max_length=72)

    @validator('email')
    def email_must_be_valid(cls, v):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError('invalid email format')
        return v
