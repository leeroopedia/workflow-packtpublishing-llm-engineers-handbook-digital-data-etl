"""
GitHub repository crawler.

Clones a repository to a temporary directory, reads all source files into a
tree structure (path -> content), and persists the result as a
``RepositoryDocument``.
"""

import os
import shutil
import subprocess
import tempfile

from loguru import logger

from src.domain.documents import RepositoryDocument

from .base import BaseCrawler


class GithubCrawler(BaseCrawler):
    """Extracts source files from a GitHub repository URL.

    Args:
        ignore: Tuple of file extensions / directory prefixes to skip.
    """

    model = RepositoryDocument

    def __init__(self, ignore: tuple[str, ...] = (".git", ".toml", ".lock", ".png")) -> None:
        super().__init__()
        self._ignore = ignore

    def extract(self, link: str, **kwargs) -> None:
        """Clone a GitHub repo and save its file tree as a ``RepositoryDocument``.

        Args:
            link: GitHub repository URL (e.g. ``https://github.com/org/repo``).
            **kwargs: Must include ``user`` (``UserDocument``).
        """
        old_model = self.model.find(link=link)
        if old_model is not None:
            logger.info(f"Repository already exists in the database: {link}")
            return

        logger.info(f"Starting scraping GitHub repository: {link}")

        repo_name = link.rstrip("/").split("/")[-1]
        local_temp = tempfile.mkdtemp()

        try:
            os.chdir(local_temp)
            subprocess.run(["git", "clone", link], check=True)

            repo_path = os.path.join(local_temp, os.listdir(local_temp)[0])

            tree: dict[str, str] = {}
            for root, _, files in os.walk(repo_path):
                dir = root.replace(repo_path, "").lstrip("/")
                if dir.startswith(self._ignore):
                    continue
                for file in files:
                    if file.endswith(self._ignore):
                        continue
                    file_path = os.path.join(dir, file)
                    with open(os.path.join(root, file), "r", errors="ignore") as f:
                        tree[file_path] = f.read().replace(" ", "")

            user = kwargs["user"]
            instance = self.model(
                content=tree,
                name=repo_name,
                link=link,
                platform="github",
                author_id=user.id,
                author_full_name=user.full_name,
            )
            instance.save()

        except Exception:
            raise
        finally:
            shutil.rmtree(local_temp)

        logger.info(f"Finished scraping GitHub repository: {link}")
