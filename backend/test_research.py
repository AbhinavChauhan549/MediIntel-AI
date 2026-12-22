
from app.services.research.pubmed_service import search_pubmed
from app.services.research.europe_pmc_service import search_europe_pmc


def print_articles(provider, articles):

    print(f"\n{'=' * 60}")
    print(f"{provider} RESULTS")
    print(f"{'=' * 60}")

    if not articles:
        print("No articles found.")
        return

    for index, article in enumerate(articles, start=1):

        print(f"\nArticle {index}")
        print("Title:", article["title"])
        print("Authors:", article["authors"])
        print("Journal:", article["journal"])
        print("Year:", article["publication_year"])
        print("PMID:", article["pmid"])
        print("DOI:", article["doi"])
        print("Abstract:", article["abstract"][:500])
        print("URL:", article["url"])
        print("Future Dated:", article.get("is_future_dated"))


if __name__ == "__main__":

    query = "type 2 diabetes mellitus"

    print("Searching biomedical literature...")

    try:

        pubmed_results = search_pubmed(
            query=query,
            max_results=5
        )

        print_articles("PUBMED", pubmed_results)

    except RuntimeError as error:
        print("PubMed error:", error)

    try:

        europe_results = search_europe_pmc(
            query=query,
            max_results=5
        )

        print_articles("EUROPE PMC", europe_results)

    except RuntimeError as error:
        print("Europe PMC error:", error)
