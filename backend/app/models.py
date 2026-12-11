"""Load all table definitions for Alembic and existing command-line entry points."""

from .conversations.knowledge import KnowledgeRule
from .conversations.models import Conversation, Message
from .model_base import Base
from .products.models import Product
from .tickets.models import Ticket
from .users.models import MANAGER_ROLE_ID, User

__all__ = ["Base", "Conversation", "KnowledgeRule", "Message", "Product", "Ticket", "MANAGER_ROLE_ID", "User"]
