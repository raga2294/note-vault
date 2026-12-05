from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class NoteBase(BaseModel):
    title: str = Field(max_length=200, min_length=1)
    content: str = " " 
    is_pinned: bool = False 

class NoteCreate(NoteBase):
    pass 

class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200, min_length=1)
    content: str | None = None
    is_pinned: bool | None = None  

class NoteRead(NoteBase):

    model_config = ConfigDict(from_attribute=True)

    id: int
    user_id: int 
    created_at: datetime
    updated_at: datetime 
    deleted_at: datetime | None = None 