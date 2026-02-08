"""
User resolution utilities.

Splits a full name string into first/last components and resolves or creates
the corresponding ``UserDocument`` in MongoDB.
"""

from loguru import logger

from src.domain.documents import UserDocument
from src.exceptions import ImproperlyConfigured


def split_user_full_name(user: str | None) -> tuple[str, str]:
    """Split a full name into (first_name, last_name).

    For names with more than two tokens, all tokens except the last are
    treated as the first name (e.g. ``"Jean Pierre Dupont"`` -> ``("Jean Pierre", "Dupont")``).

    Args:
        user: Full name string.

    Returns:
        Tuple of (first_name, last_name).

    Raises:
        ImproperlyConfigured: If the name is None or empty.
    """
    if user is None:
        raise ImproperlyConfigured("User name is empty")

    name_tokens = user.split(" ")
    if len(name_tokens) == 0:
        raise ImproperlyConfigured("User name is empty")
    elif len(name_tokens) == 1:
        first_name, last_name = name_tokens[0], name_tokens[0]
    else:
        first_name, last_name = " ".join(name_tokens[:-1]), name_tokens[-1]

    return first_name, last_name


def get_or_create_user(user_full_name: str) -> UserDocument:
    """Resolve a user by full name, creating a new record if needed.

    Args:
        user_full_name: The author's full name (e.g. ``"Paul Iusztin"``).

    Returns:
        The existing or newly created ``UserDocument``.
    """
    logger.info(f"Getting or creating user: {user_full_name}")

    first_name, last_name = split_user_full_name(user_full_name)
    user = UserDocument.get_or_create(first_name=first_name, last_name=last_name)

    logger.info(f"Resolved user: id={user.id}, name={user.full_name}")
    return user
