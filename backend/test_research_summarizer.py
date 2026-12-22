
from app.services.research.summarizer import (
    summarize_research_article
)


sample_article = {
    "source": "PubMed",
    "title": "Pharmacological approaches to the prevention of type 2 diabetes mellitus.",
    "authors": [
        "Priyanka Majety",
        "Faustina Alejandra Lozada Orquera",
        "Dinesh Edem",
        "Osama Hamdy"
    ],
    "journal": "Frontiers in Endocrinology",
    "publication_year": 2023,
    "pmid": "36967777",
    "doi": "10.3389/fendo.2023.1118848",
    "url": "https://pubmed.ncbi.nlm.nih.gov/36967777/",
    "abstract": (
        "About 1 in 10 adults worldwide are estimated to have "
        "diabetes mellitus. They are at risk of developing "
        "life-threatening complications resulting in reduced "
        "quality of life, increased mortality and higher healthcare "
        "costs. The ability to prevent or delay type 2 diabetes "
        "mellitus by modifying some of its risk factors has been "
        "hypothesized for decades."
    )
}


if __name__ == "__main__":

    print("Generating research article summary...")

    result = summarize_research_article(sample_article)

    print("\nARTICLE:")
    print(result["article_title"])

    print("\nSUMMARY:")
    print(result["summary"])

    print("\nSUMMARY BASIS:")
    print(result["summary_basis"])
