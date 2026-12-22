
from app.agents.nodes.query_analyzer import analyze_research_query


test_state = {
    "question": (
        "What are the major risk factors "
        "associated with Type 2 diabetes?"
    ),
    "article": {
        "title": "Risk Factors Associated with Type 2 Diabetes",
        "abstract": "This is a test abstract."
    }
}

result = analyze_research_query(test_state)

print("\nQUERY ANALYSIS RESULT")
print("=====================")

for key, value in result["query_analysis"].items():
    print(f"\n{key}: {value}")
