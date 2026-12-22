
import logging
import re
import time
import html
from datetime import datetime
from typing import Any

import httpx


logger = logging.getLogger(__name__)

EUROPE_PMC_URL = (
    "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
)

TIMEOUT = httpx.Timeout(20.0)
MAX_RETRIES = 3

RETRYABLE_STATUS_CODES = {
    429, 500, 502, 503, 504
}


def make_request(params: dict[str, Any]) -> dict:
    """
    Send a request to Europe PMC.

    Retry temporary HTTP and network failures using
    exponential backoff.
    """

    headers = {
        "User-Agent": "MediIntel-AI/1.0",
        "Accept": "application/json"
    }

    with httpx.Client(
        timeout=TIMEOUT,
        headers=headers,
        follow_redirects=True
    ) as client:

        for attempt in range(MAX_RETRIES + 1):

            try:
                response = client.get(
                    EUROPE_PMC_URL,
                    params=params
                )

                if response.status_code in RETRYABLE_STATUS_CODES:

                    if attempt < MAX_RETRIES:
                        wait_time = 2 ** attempt

                        logger.warning(
                            "Europe PMC returned HTTP %s. "
                            "Attempt %s/%s. Retrying in %s seconds.",
                            response.status_code,
                            attempt + 1,
                            MAX_RETRIES + 1,
                            wait_time
                        )

                        time.sleep(wait_time)
                        continue

                    logger.error(
                        "Europe PMC failed after retries. "
                        "Status: %s | URL: %s | Response: %s",
                        response.status_code,
                        response.url,
                        response.text[:1000]
                    )

                    raise RuntimeError(
                        f"Europe PMC returned HTTP "
                        f"{response.status_code} after "
                        f"{MAX_RETRIES + 1} attempts. "
                        f"Response: {response.text[:500]}"
                    )

                response.raise_for_status()

                try:
                    return response.json()

                except ValueError as exc:
                    raise RuntimeError(
                        "Europe PMC returned invalid JSON."
                    ) from exc

            except httpx.RequestError as exc:

                if attempt < MAX_RETRIES:
                    wait_time = 2 ** attempt

                    logger.warning(
                        "Europe PMC network error: %s. "
                        "Retrying in %s seconds.",
                        exc,
                        wait_time
                    )

                    time.sleep(wait_time)
                    continue

                raise RuntimeError(
                    f"Europe PMC network request failed after "
                    f"{MAX_RETRIES + 1} attempts: {exc}"
                ) from exc

            except httpx.HTTPStatusError as exc:

                raise RuntimeError(
                    f"Europe PMC API returned HTTP "
                    f"{exc.response.status_code}: "
                    f"{exc.response.text[:500]}"
                ) from exc

    raise RuntimeError("Europe PMC request failed.")


def clean_abstract(abstract: str) -> str:
    """
    Remove HTML tags and decode HTML entities.
    """

    if not isinstance(abstract, str):
        return ""

    abstract = re.sub(
        r"<br\s*/?>",
        "\n",
        abstract,
        flags=re.IGNORECASE
    )

    abstract = re.sub(
        r"</p>|</h[1-6]>|</div>",
        "\n",
        abstract,
        flags=re.IGNORECASE
    )

    abstract = re.sub(
        r"<[^>]+>",
        "",
        abstract
    )

    abstract = html.unescape(abstract)

    return abstract.strip()


def extract_authors(item: dict) -> list[str]:
    """
    Extract author names from Europe PMC response.
    """

    author_list = item.get("authorList") or {}
    authors = author_list.get("author", [])

    if not isinstance(authors, list):
        return []

    return [
        author.get("fullName")
        for author in authors
        if isinstance(author, dict)
        and author.get("fullName")
    ]


def search_europe_pmc(
    query: str,
    max_results: int = 10
) -> list[dict[str, Any]]:
    """
    Search Europe PMC and normalize article metadata.
    """

    if not query or len(query.strip()) < 2:
        raise ValueError(
            "Search query must contain at least 2 characters."
        )

    if not isinstance(max_results, int) or not 1 <= max_results <= 100:
        raise ValueError(
            "max_results must be between 1 and 100."
        )

    params = {
        "query": query.strip(),
        "format": "json",
        "resultType": "core",
        "pageSize": max_results
    }

    data = make_request(params)

    results = (
        data.get("resultList", {}).get("result", [])
    )

    articles = []

    for item in results:

        title = (item.get("title") or "").strip()

        if not title:
            continue

        publication_year = item.get("pubYear")
        is_future_dated = False

        if publication_year:
            try:
                publication_year = int(publication_year)

                is_future_dated = (
                    publication_year > datetime.now().year
                )

            except (ValueError, TypeError):
                publication_year = None

        abstract = clean_abstract(
            item.get("abstractText") or ""
        )

        pmid = item.get("pmid")
        pmcid = item.get("pmcid")

        if pmid:
            article_url = (
                f"https://europepmc.org/article/MED/{pmid}"
            )

        elif pmcid:
            article_url = (
                f"https://europepmc.org/article/PMC/{pmcid}"
            )

        else:
            article_url = None

        journal_info = item.get("journalInfo") or {}
        journal = journal_info.get("journal") or {}

        article = {
            "source": "Europe PMC",
            "pmid": pmid,
            "pmcid": pmcid,
            "title": title,
            "abstract": abstract,
            "authors": extract_authors(item),
            "journal": (
                item.get("journalTitle")
                or journal.get("title")
            ),
            "publication_year": publication_year,
            "doi": item.get("doi"),
            "url": article_url,
            "is_future_dated": is_future_dated
        }

        articles.append(article)

    logger.info(
        "Europe PMC returned %s articles for query: %s",
        len(articles),
        query
    )

    return articles
