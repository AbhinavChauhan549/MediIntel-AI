
from app.agents.graph import research_graph


article = {
    "title": "Physical Activity and Type 2 Diabetes",
    "authors": "Not available",
    "journal": "Not available",
    "publication_year": "Not available",
    "source": "PubMed",
    "pmid": "Not available",
    "doi": "Not available",
    "url": "Not available",
    "abstract": """
    This study examined the association between physical
    activity and type 2 diabetes.

    Higher physical activity was associated with a lower
    prevalence of type 2 diabetes.

    Further research is required to establish causation.
    """
}


conversation_history = [
    {
        "role": "user",
        "content": (
            "What is the relationship between physical activity "
            "and type 2 diabetes?"
        )
    },
    {
        "role": "assistant",
        "content": (
            "Higher physical activity was associated with a lower "
            "prevalence of type 2 diabetes. Further research is "
            "required to establish causation."
        )
    }
]


initial_state = {
    "article": article,

    "question": "What were its limitations?",

    "conversation_history": conversation_history,

    "correction_attempts": 0,

    "errors": []
}


print("\nSTARTING MULTI-TURN RESEARCH GRAPH...\n")

result = research_graph.invoke(initial_state)


print("\n========== MULTI-TURN GRAPH RESULTS ==========")

print("\nORIGINAL QUESTION:")
print(result.get("original_question"))

print("\nRESOLVED QUESTION:")
print(result.get("resolved_question"))

print("\nQUERY ANALYSIS:")
print(result.get("query_analysis"))

print("\nEXTRACTED EVIDENCE:")
print(result.get("extracted_evidence"))

print("\nCRITICAL ANALYSIS:")
print(result.get("critical_analysis"))

print("\nFINAL RESEARCH ANSWER:")
print(result.get("research_answer"))

print("\nGROUNDING RESULT:")
print(result.get("grounding_result"))

print("\nCORRECTION ATTEMPTS:")
print(result.get("correction_attempts"))

print("\nVALIDATION ERRORS:")
print(result.get("errors"))


# Assertions
assert result.get("resolved_question"), (
    "Question resolution failed."
)

assert result.get("extracted_evidence"), (
    "Evidence extraction failed."
)

assert result.get("critical_analysis"), (
    "Critical analysis failed."
)

assert result.get("research_answer"), (
    "Response generation failed."
)

assert result.get("grounding_result", {}).get("grounded") is True, (
    "Final answer did not pass grounding verification."
)

assert result.get("errors") == [], (
    "Output validation failed."
)

print("\nALL MULTI-TURN GRAPH TESTS PASSED")
