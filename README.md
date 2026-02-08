# Digital Data ETL Pipeline

> Crawl an author's digital footprint across Medium, LinkedIn, and GitHub into structured MongoDB documents for downstream LLM training pipelines.

## Overview

### What is this?

A data collection pipeline that gathers written content from multiple online platforms and stores it in a structured format. Given an author's name and a list of URLs, the pipeline automatically detects which platform each URL belongs to, extracts the content using the appropriate method, and saves everything to MongoDB as typed documents.

### Why use this?

Building LLM training datasets from an author's online presence requires collecting content scattered across different platforms, each with its own page structure and rendering behavior. Doing this manually is tedious and error-prone. This pipeline automates the entire process with platform-specific crawlers that handle JavaScript rendering (Medium, LinkedIn), Git cloning (GitHub), and HTML parsing (generic articles) — producing a clean, queryable document store that downstream feature engineering and dataset generation pipelines can consume directly.

### When to use this?

Use this pipeline when you need to populate a data warehouse with an author's digital content as the first step in an LLM fine-tuning workflow. It is the data ingestion layer that feeds into feature engineering, dataset generation, and model training stages.

**Example use cases:**
- Collecting all Medium articles by a specific author for LLM fine-tuning data
- Scraping GitHub repositories to build a code-aware training dataset
- Aggregating an author's blog posts from Substack and other platforms
- Building a MongoDB document store as input for a RAG (Retrieval-Augmented Generation) system

---

## Quick Start

### Prerequisites

- Python 3.10+
- MongoDB instance (local or remote)
- Chrome/Chromium browser (for Selenium-based crawlers — Medium and LinkedIn)
- Git (for GitHub repository crawling)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-packtpublishing-llm-engineers-handbook-digital-data-etl.git
cd workflow-packtpublishing-llm-engineers-handbook-digital-data-etl
pip install -r requirements.txt
```

### Environment Setup

Create a `.env` file (or set environment variables) for MongoDB connection:

```bash
DATABASE_HOST=mongodb://llm_engineering:llm_engineering@127.0.0.1:27017
DATABASE_NAME=twin
```

### Basic Usage

```bash
# Run with the example config file
python scripts/run_pipeline.py --config config/pipeline_config.yaml

# Or pass arguments directly
python scripts/run_pipeline.py \
    --user "Paul Iusztin" \
    --links https://medium.com/decodingml/an-end-to-end-framework-for-production-ready-llm-systems-by-building-your-llm-twin-2cc6bb01141f
```

---

## Project Structure

```
workflow-packtpublishing-llm-engineers-handbook-digital-data-etl/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── pipeline_config.yaml        # Default pipeline configuration
├── src/
│   ├── __init__.py
│   ├── settings.py                 # Environment-based configuration
│   ├── exceptions.py               # Custom exception classes
│   ├── db.py                       # MongoDB singleton connection
│   ├── domain/                     # Document models (MongoDB schemas)
│   │   ├── __init__.py
│   │   ├── base.py                 # NoSQLBaseDocument with CRUD operations
│   │   ├── documents.py            # UserDocument, ArticleDocument, PostDocument, RepositoryDocument
│   │   └── types.py                # DataCategory enum
│   ├── extractors/                 # Platform-specific crawlers
│   │   ├── __init__.py
│   │   ├── base.py                 # BaseCrawler and BaseSeleniumCrawler
│   │   ├── dispatcher.py           # URL-to-crawler routing
│   │   ├── medium.py               # Medium article extractor
│   │   ├── linkedin.py             # LinkedIn post extractor
│   │   ├── github.py               # GitHub repository extractor
│   │   └── custom_article.py       # Generic fallback extractor
│   └── loaders/                    # User resolution and persistence helpers
│       ├── __init__.py
│       └── user.py                 # get_or_create_user, split_user_full_name
├── pipelines/
│   ├── __init__.py
│   └── digital_data_etl.py         # Pipeline orchestration logic
└── scripts/
    └── run_pipeline.py             # CLI entry point
```

**Why this structure?** This is an ETL (Extract-Transform-Load) pipeline, so the code is organized around that pattern:
- **`extractors/`** — platform-specific data extraction (the "E" in ETL), using a dispatcher pattern to route URLs to the right crawler
- **`domain/`** — document models that define what gets stored (the schema)
- **`loaders/`** — user resolution and helpers for the "L" (load) phase; document persistence is handled by the domain models themselves via `save()` and `bulk_insert()`
- **`pipelines/`** — orchestration that ties the steps together
- **`scripts/`** — CLI entry points for running the pipeline

---

## Configuration

### YAML Config File

The pipeline reads from a YAML configuration file:

```yaml
parameters:
  user_full_name: "Paul Iusztin"
  links:
    - https://medium.com/decodingml/article-slug
    - https://github.com/org/repo

mongodb:
  host: "mongodb://llm_engineering:llm_engineering@127.0.0.1:27017"
  database: "twin"
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_HOST` | MongoDB connection URI | `mongodb://llm_engineering:llm_engineering@127.0.0.1:27017` |
| `DATABASE_NAME` | MongoDB database name | `twin` |
| `LINKEDIN_USERNAME` | LinkedIn login (deprecated) | `None` |
| `LINKEDIN_PASSWORD` | LinkedIn password (deprecated) | `None` |

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `user_full_name` | Author name to associate with crawled content | Required |
| `links` | List of URLs to crawl | Required |

---

## Detailed Usage

### Step-by-Step Guide

The pipeline executes five steps in sequence:

1. **User Resolution** — Looks up or creates a `UserDocument` in MongoDB for the specified author name
2. **Crawler Initialization** — Builds a `CrawlerDispatcher` with registered crawlers for LinkedIn, Medium, and GitHub
3. **Content Crawling** — Iterates through all URLs, dispatching each to the matching crawler:
   - **Medium** — Selenium renders the JS-heavy page, then BeautifulSoup extracts title/subtitle/content
   - **LinkedIn** — Selenium-based scraping (currently deprecated due to LinkedIn security changes)
   - **GitHub** — Clones the repo to a temp directory and reads all source files into a tree structure
   - **Other** — Falls back to `AsyncHtmlLoader` + `Html2TextTransformer` for generic HTML pages
4. **Document Persistence** — Each crawler saves extracted content as typed documents (`ArticleDocument`, `PostDocument`, `RepositoryDocument`) to MongoDB
5. **Reporting** — Logs per-domain success/failure counts and returns a summary dict

### Supported Platforms

| Platform | Crawler | Method | Document Type |
|----------|---------|--------|---------------|
| Medium | `MediumCrawler` | Selenium + BeautifulSoup | `ArticleDocument` |
| LinkedIn | `LinkedInCrawler` | Selenium (deprecated) | `PostDocument` |
| GitHub | `GithubCrawler` | `git clone` + file walk | `RepositoryDocument` |
| Other | `CustomArticleCrawler` | HTTP + Html2Text | `ArticleDocument` |

### Adding a Custom Crawler

To add support for a new platform:

1. Create a new file in `src/extractors/` (e.g., `twitter.py`)
2. Subclass `BaseCrawler` or `BaseSeleniumCrawler`
3. Set `model` to the appropriate document type
4. Implement the `extract(link, **kwargs)` method
5. Register it in the dispatcher:

```python
# In src/extractors/dispatcher.py
def register_twitter(self) -> "CrawlerDispatcher":
    self.register("https://twitter.com", TwitterCrawler)
    return self
```

---

## Development

### Running Locally

Start a MongoDB instance (e.g., via Docker):

```bash
docker run -d --name mongodb \
    -e MONGO_INITDB_ROOT_USERNAME=llm_engineering \
    -e MONGO_INITDB_ROOT_PASSWORD=llm_engineering \
    -p 27017:27017 \
    mongo:7.0
```

Then run the pipeline:

```bash
python scripts/run_pipeline.py --config config/pipeline_config.yaml
```

### Verifying Results

Connect to MongoDB and inspect the collections:

```bash
mongosh "mongodb://llm_engineering:llm_engineering@127.0.0.1:27017/twin"
> db.users.find()
> db.articles.find().limit(1)
> db.repositories.find().limit(1)
```

---

## References

- [LLM Engineers Handbook (Packt Publishing)](https://github.com/PacktPublishing/LLM-Engineers-Handbook) — Original source repository
- [Selenium Documentation](https://www.selenium.dev/documentation/)
- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [PyMongo Documentation](https://pymongo.readthedocs.io/)

---

## License

This project is provided for educational purposes as part of the LLM Engineers Handbook by Packt Publishing.
