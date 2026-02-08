"""
URL-to-crawler dispatcher.

Routes incoming URLs to the correct platform-specific crawler by matching
the URL against registered domain patterns. Falls back to
``CustomArticleCrawler`` when no pattern matches.
"""

import re
from urllib.parse import urlparse

from loguru import logger

from .base import BaseCrawler
from .custom_article import CustomArticleCrawler
from .github import GithubCrawler
from .linkedin import LinkedInCrawler
from .medium import MediumCrawler


class CrawlerDispatcher:
    """Registry that maps URL patterns to crawler classes.

    Usage::

        dispatcher = (
            CrawlerDispatcher.build()
            .register_linkedin()
            .register_medium()
            .register_github()
        )
        crawler = dispatcher.get_crawler("https://medium.com/some-article")
    """

    def __init__(self) -> None:
        self._crawlers: dict[str, type[BaseCrawler]] = {}

    @classmethod
    def build(cls) -> "CrawlerDispatcher":
        """Factory method that returns a fresh, empty dispatcher."""
        return cls()

    def register_medium(self) -> "CrawlerDispatcher":
        """Register the Medium article crawler."""
        self.register("https://medium.com", MediumCrawler)
        return self

    def register_linkedin(self) -> "CrawlerDispatcher":
        """Register the LinkedIn post crawler."""
        self.register("https://linkedin.com", LinkedInCrawler)
        return self

    def register_github(self) -> "CrawlerDispatcher":
        """Register the GitHub repository crawler."""
        self.register("https://github.com", GithubCrawler)
        return self

    def register(self, domain: str, crawler: type[BaseCrawler]) -> None:
        """Register a crawler for a given domain URL.

        Args:
            domain: A URL whose netloc identifies the target platform.
            crawler: The crawler class to instantiate for matching URLs.
        """
        parsed_domain = urlparse(domain)
        domain = parsed_domain.netloc
        self._crawlers[r"https://(www\.)?{}/*".format(re.escape(domain))] = crawler

    def get_crawler(self, url: str) -> BaseCrawler:
        """Return an instantiated crawler for the given URL.

        Falls back to ``CustomArticleCrawler`` if no registered pattern matches.
        """
        for pattern, crawler in self._crawlers.items():
            if re.match(pattern, url):
                return crawler()

        logger.warning(f"No crawler found for {url}. Defaulting to CustomArticleCrawler.")
        return CustomArticleCrawler()
