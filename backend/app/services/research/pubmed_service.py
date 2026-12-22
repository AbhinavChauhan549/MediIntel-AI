
import httpx

import xml.etree.ElementTree as ET

from typing import Any
from datetime import datetime


PUBMED_SEARCH_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
)

PUBMED_FETCH_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
)


def search_pubmed(
    query: str,
    max_results: int = 10
) -> list[dict[str, Any]]:

    if not query.strip():
        return []

    try:

        with httpx.Client(timeout=20.0) as client:

            # Step 1: Search PubMed
            search_response = client.get(
                PUBMED_SEARCH_URL,
                params={
                    "db": "pubmed",
                    "term": query,
                    "retmax": max_results,
                    "retmode": "json",
                    "sort": "relevance"
                }
            )

            search_response.raise_for_status()

            search_data = search_response.json()

            pmids = search_data.get(
                "esearchresult", {}
            ).get("idlist", [])

            if not pmids:
                return []

            # Step 2: Fetch article details
            fetch_response = client.get(
                PUBMED_FETCH_URL,
                params={
                    "db": "pubmed",
                    "id": ",".join(pmids),
                    "retmode": "xml"
                }
            )

            fetch_response.raise_for_status()

            root = ET.fromstring(fetch_response.text)

            articles = []

            # Step 3: Extract article information
            for article in root.findall(".//PubmedArticle"):

                medline = article.find("MedlineCitation")

                if medline is None:
                    continue

                article_data = medline.find("Article")

                if article_data is None:
                    continue

                pmid = medline.findtext("PMID")

                title = article_data.findtext(
                    "ArticleTitle", default=""
                )

                # Extract abstract
                abstract_parts = []

                for abstract_section in article_data.findall(
                    ".//Abstract/AbstractText"
                ):
                    text = "".join(abstract_section.itertext())
                    if text:
                        abstract_parts.append(text)

                abstract = " ".join(abstract_parts)

                # Extract authors
                authors = []

                for author in article_data.findall(
                    ".//AuthorList/Author"
                ):
                    collective_name = author.findtext(
                        "CollectiveName"
                    )

                    if collective_name:
                        authors.append(collective_name)
                        continue

                    last_name = author.findtext("LastName")
                    fore_name = author.findtext("ForeName")

                    author_name = " ".join(
                        part for part in [fore_name, last_name]
                        if part
                    )

                    if author_name:
                        authors.append(author_name)

                # Extract journal
                journal = article_data.findtext(
                    "Journal/Title"
                )

                # Extract publication year
                publication_year = (
                    article_data.findtext(
                        "Journal/JournalIssue/PubDate/Year"
                    )
                    or article_data.findtext(
                        "Journal/JournalIssue/PubDate/MedlineDate"
                    )
                )

                if publication_year:
                    # Handle values such as "2023 Jan" or "2023-2024"
                    year_match = publication_year[:4]

                    try:
                        publication_year = int(year_match)

                        is_future_dated = (
                            publication_year > datetime.now().year
                        )

                    except (ValueError, TypeError):
                        publication_year = None
                        is_future_dated = False

                else:
                    publication_year = None
                    is_future_dated = False

                # Extract DOI
                doi = None

                for article_id in article.findall(
                    ".//PubmedData/ArticleIdList/ArticleId"
                ):
                    if article_id.get("IdType") == "doi":
                        doi = article_id.text
                        break

                # Build article URL
                url = (
                    f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    if pmid
                    else "https://pubmed.ncbi.nlm.nih.gov/"
                )

                articles.append({

                    "source": "PubMed",

                    "pmid": pmid,

                    "title": title,

                    "abstract": abstract,

                    "authors": authors,

                    "journal": journal,

                    "publication_year": publication_year,

                    "is_future_dated": is_future_dated,

                    "doi": doi,

                    "url": url

                })

            return articles

    except (httpx.HTTPError, ET.ParseError, ValueError) as exc:

        raise RuntimeError(
            f"PubMed API request failed: {exc}"
        ) from exc
