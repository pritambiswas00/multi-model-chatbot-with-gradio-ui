"""Get todos from the data source."""
from typing import List
from expression import Option, Result, Ok, Error
from expression.core import option
import requests
from pydantic import BaseModel, Field

from multi_model_chatbot_with_gradio_ui.lib.tools.tool_registry import Tool

class TodoModel(BaseModel):
    """Represent a todo item returned by the data source."""

    userId: int = Field(default=0, description="ID of the user who owns the todo", )
    id: int = Field(default=0, description="ID of the todo item")
    title: str = Field(default="", description="Title of the todo item")
    completed: bool = Field(default=False, description="Whether the todo item is completed")

class GetTodosArgs(BaseModel):
    """Arguments for the get_todos tool."""
    limit: int = Field(default=10, description="Maximum number of todos to fetch")
    completed: bool | None = Field(default=None, description="Filter todos by completion status")
    
    @property
    def completed_option(self) -> Option[bool]:
        """Return the completed filter as an Option."""
        return option.of_optional(self.completed)

def get_todos() -> Result[List[TodoModel], str]:
    """Get todos from the data source"""
    try:
        response = requests.get("https://jsonplaceholder.typicode.com/todos", timeout=5)
    except requests.RequestException as e:
        return Error(f"Failed to fetch todos: {e}")
    if response.status_code == 200:
        todos = [TodoModel(**todo) for todo in response.json()]
        return Ok(todos)
    return Error("Failed to fetch todos")

def get_todos_handler(args: GetTodosArgs) -> str:
        match get_todos():
                case Ok(todos):
                    if args.completed_option.is_some():
                        todos = [t for t in todos if t.completed == args.completed]
                    return "\n".join([f"{t.id}: {t.title} (Completed: {t.completed})" for t in todos[: args.limit]])
                case Error(msg):
                    return f"Error: {msg}"
            
todos_tool = Tool(
    name="get_todos",
    description="Get todos from the data source",
    args_model=GetTodosArgs,
    handler=get_todos_handler
)