from typing import Annotated, List

from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field


class State(BaseModel):
    messages: Annotated[List[AnyMessage], add_messages] = Field(default=list)
