from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    source: str
    page: int


class GeneratedAnswer(BaseModel):
    answer: str
    references: list[SourceReference] = Field(default_factory=list)
