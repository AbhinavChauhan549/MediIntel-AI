
from app.agents.nodes.query_analyzer import analyze_research_query


article = {
    "title": "Physical Activity and Type 2 Diabetes",
    "abstract": (
        "This study examined the association between physical "
        "activity and type 2 diabetes. Participants with higher "
        "physical activity levels showed a lower prevalence of "
        "type 2 diabetes. Further research is required to establish "
        "causal relationships."
    ),
    "journal": "Test Journal",
    "publication_year": 2025
}


history = [
    {
        "role": "user",
        "content": (
            "What relationship did the study report "
            "between physical activity and diabetes?"
        )
    },
    {
        "role": "assistant",
        "content": (
            "The abstract reports that higher physical activity "
            "was associated with a lower prevalence of type 2 diabetes."
        )
    }
]


result = analyze_research_query({
    "article": article,
    "question": "What were its limitations?",
    "conversation_history": history
})


print("\nORIGINAL QUESTION:")
print(result["original_question"])

print("\nRESOLVED QUESTION:")
print(result["resolved_question"])

print("\nQUERY ANALYSIS:")
print(result["query_analysis"])
