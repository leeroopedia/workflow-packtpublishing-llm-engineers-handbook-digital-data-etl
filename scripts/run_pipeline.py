#!/usr/bin/env python3
"""
Run the Digital Data ETL pipeline from the command line.

Usage:
    python scripts/run_pipeline.py --config config/pipeline_config.yaml
    python scripts/run_pipeline.py --user "Paul Iusztin" --links https://medium.com/... https://github.com/...
    python scripts/run_pipeline.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml
from loguru import logger


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Digital Data ETL Pipeline — crawl digital content into MongoDB.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with a YAML config file
  python scripts/run_pipeline.py --config config/pipeline_config.yaml

  # Run with inline arguments
  python scripts/run_pipeline.py \\
      --user "Paul Iusztin" \\
      --links https://medium.com/decodingml/article-slug https://github.com/org/repo
        """,
    )
    parser.add_argument(
        "--config",
        type=str,
        help="Path to a YAML config file with 'parameters.user_full_name' and 'parameters.links'.",
    )
    parser.add_argument(
        "--user",
        type=str,
        help="Full name of the author to associate with crawled content.",
    )
    parser.add_argument(
        "--links",
        nargs="+",
        help="One or more URLs to crawl.",
    )

    args = parser.parse_args()

    # Resolve parameters from config file or CLI args
    if args.config:
        config_path = Path(args.config)
        if not config_path.exists():
            logger.error(f"Config file not found: {config_path}")
            sys.exit(1)

        with open(config_path) as f:
            config = yaml.safe_load(f)

        params = config.get("parameters", {})
        user_full_name = params.get("user_full_name")
        links = params.get("links", [])
    elif args.user and args.links:
        user_full_name = args.user
        links = args.links
    else:
        parser.error("Provide either --config or both --user and --links.")
        return

    if not user_full_name:
        logger.error("No user_full_name specified.")
        sys.exit(1)
    if not links:
        logger.error("No links specified.")
        sys.exit(1)

    logger.info(f"Starting Digital Data ETL for user: {user_full_name}")
    logger.info(f"Links to crawl: {len(links)}")

    # Import here to allow --help without requiring MongoDB connection
    from pipelines.digital_data_etl import run_pipeline

    result = run_pipeline(user_full_name=user_full_name, links=links)

    logger.info("Pipeline result:")
    logger.info(json.dumps(result, indent=2))

    if result["failed"] > 0:
        logger.warning(f"{result['failed']} link(s) failed to crawl. Check logs above for details.")


if __name__ == "__main__":
    main()
