from enum import Enum


class MemoryType(str, Enum):
    USER_PREFERENCE = "user_preference"
    PROJECT_CONTEXT = "project_context"
    DECISION = "decision"
    FACT = "fact"
    INSTRUCTION = "instruction"
