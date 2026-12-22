from app.core.llm import llm

# Keep the existing variable name so existing graph nodes
# that import research_llm do not need to be rewritten.
research_llm = llm