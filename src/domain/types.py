"""Data category enumerations for document collections."""

from enum import StrEnum


class DataCategory(StrEnum):
    POSTS = "posts"
    ARTICLES = "articles"
    REPOSITORIES = "repositories"
