"""
Digital Data ETL Pipeline.

Orchestrates the end-to-end flow: resolve the target author, build the
crawler dispatcher, crawl every configured URL, and report results.

This module is framework-agnostic. It can be called from the CLI entry
point or integrated into an orchestrator like ZenML or Airflow.
"""

from urllib.parse import urlparse

from loguru import logger
from tqdm import tqdm

from src.domain.documents import UserDocument
from src.extractors.dispatcher import CrawlerDispatcher
from src.loaders.user import get_or_create_user


def run_pipeline(user_full_name: str, links: list[str]) -> dict:
    """Execute the full Digital Data ETL pipeline.

    Args:
        user_full_name: The target author's full name (e.g. ``"Paul Iusztin"``).
        links: List of URLs to crawl (Medium, LinkedIn, GitHub, or generic).

    Returns:
        A dict with crawl statistics::

            {
                "total": 10,
                "successful": 8,
                "failed": 2,
                "by_domain": {
                    "medium.com": {"successful": 3, "total": 3},
                    "decodingml.substack.com": {"successful": 5, "total": 7},
                }
            }
    """
    # Step 1: User resolution
    logger.info("Step 1/5: Resolving user...")
    user = get_or_create_user(user_full_name)

    # Step 2: Crawler initialization
    logger.info("Step 2/5: Initializing crawlers...")
    dispatcher = (
        CrawlerDispatcher.build()
        .register_linkedin()
        .register_medium()
        .register_github()
    )

    # Step 3 & 4: Content crawling + document persistence
    logger.info(f"Step 3-4/5: Crawling {len(links)} link(s)...")
    metadata: dict = {}
    successful_crawls = 0

    for link in tqdm(links, desc="Crawling"):
        success, domain = _crawl_link(dispatcher, link, user)
        successful_crawls += success
        metadata = _add_to_metadata(metadata, domain, success)

    # Step 5: Pipeline reporting
    logger.info(f"Step 5/5: Pipeline complete. Successfully crawled {successful_crawls}/{len(links)} links.")

    return {
        "total": len(links),
        "successful": successful_crawls,
        "failed": len(links) - successful_crawls,
        "by_domain": metadata,
    }


def _crawl_link(dispatcher: CrawlerDispatcher, link: str, user: UserDocument) -> tuple[bool, str]:
    """Dispatch a single URL to the appropriate crawler.

    Returns:
        A tuple of (success: bool, domain: str).
    """
    crawler = dispatcher.get_crawler(link)
    crawler_domain = urlparse(link).netloc

    try:
        crawler.extract(link=link, user=user)
        return (True, crawler_domain)
    except Exception as e:
        logger.error(f"An error occurred while crawling {link}: {e!s}")
        return (False, crawler_domain)


def _add_to_metadata(metadata: dict, domain: str, successful_crawl: bool) -> dict:
    """Accumulate per-domain crawl statistics."""
    if domain not in metadata:
        metadata[domain] = {}
    metadata[domain]["successful"] = metadata[domain].get("successful", 0) + successful_crawl
    metadata[domain]["total"] = metadata[domain].get("total", 0) + 1
    return metadata
