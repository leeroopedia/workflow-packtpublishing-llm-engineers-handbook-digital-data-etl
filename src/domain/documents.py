"""
Concrete document models persisted to MongoDB.

Each document type maps to a separate MongoDB collection:
- ``users``         -> UserDocument
- ``articles``      -> ArticleDocument
- ``posts``         -> PostDocument
- ``repositories``  -> RepositoryDocument
"""

from abc import ABC
from typing import Optional

from pydantic import UUID4, Field

from .base import NoSQLBaseDocument
from .types import DataCategory


class UserDocument(NoSQLBaseDocument):
    """Represents an author whose digital content is being crawled."""

    first_name: str
    last_name: str

    class Settings:
        name = "users"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Document(NoSQLBaseDocument, ABC):
    """Abstract base for all content documents (articles, posts, repositories)."""

    content: dict
    platform: str
    author_id: UUID4 = Field(alias="author_id")
    author_full_name: str = Field(alias="author_full_name")


class RepositoryDocument(Document):
    """A GitHub repository, stored as a file-tree mapping paths to contents."""

    name: str
    link: str

    class Settings:
        name = DataCategory.REPOSITORIES


class PostDocument(Document):
    """A social media post (e.g., from LinkedIn)."""

    image: Optional[str] = None
    link: str | None = None

    class Settings:
        name = DataCategory.POSTS


class ArticleDocument(Document):
    """A blog article (e.g., from Medium or Substack)."""

    link: str

    class Settings:
        name = DataCategory.ARTICLES
