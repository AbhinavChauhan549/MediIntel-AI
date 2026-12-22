
from app.agents.graph import research_graph


test_input = {
    "question": "",
    "article": {
        "title": "",
        "abstract": ""
    },
    "conversation_history": [],
    "errors": []
}

result = research_graph.invoke(test_input)

print("Validation errors:")
for error in result.get("errors", []):
    print("-", error)

assert len(result["errors"]) >= 1

print("\nInput guard test passed.")
