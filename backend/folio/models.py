"""Request and response data models."""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from .settings import MAX_ANSWER_LENGTH, MAX_QUESTION_LENGTH, WINDOW

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION_LENGTH)]
Answer = Annotated[str, StringConstraints(min_length=1, max_length=MAX_ANSWER_LENGTH)]


class Turn(BaseModel):
    question: Question
    answer: Answer


class Message(BaseModel):
    question: Question
    turns: list[Turn] = Field(default_factory=list, max_length=WINDOW)
