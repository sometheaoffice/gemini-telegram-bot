"""
WorkflowState: an explicit enum describing what the bot is currently
expecting from a given user. Checked at the top of message handling
to decide how to interpret the user's next input.
"""

from enum import Enum, auto


class WorkflowState(Enum):
    IDLE = auto()                  # normal state — free chat with Gemini
    WAITING_FOR_AUDIO = auto()     # bot has asked for / is expecting an audio file
    WAITING_FOR_TEXT = auto()      # bot is expecting a specific text reply (not free chat)
    WAITING_CONFIRMATION = auto()  # bot asked a yes/no question, awaiting answer
    PROCESSING = auto()            # a request (e.g. Gemini call) is actively in-flight
    ERROR = auto()                 # last operation failed; user may need to be informed/reset