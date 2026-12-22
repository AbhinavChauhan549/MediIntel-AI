
from app.services.research.research_chat_service import (
    answer_research_question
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

    print("Starting MediIntel Research Chatbot...")

    result = answer_research_question(
        article=sample_article,
        question="What is the main objective of this article?"
    )

    print("\nARTICLE:")
    print(result["article_title"])

    print("\nAI ANSWER:")
    print(result["answer"])

    print("\nANSWER BASIS:")
    print(result["answer_basis"])
