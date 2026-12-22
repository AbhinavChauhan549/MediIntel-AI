
from langgraph.graph import StateGraph, START, END

from app.agents.state import ResearchState

# Input guardrail
from app.agents.guardrails.input_guard import validate_research_input

# Research agents
from app.agents.nodes.query_analyzer import analyze_research_query
from app.agents.nodes.evidence_extractor import extract_research_evidence
from app.agents.nodes.critical_analyzer import analyze_research_evidence
from app.agents.nodes.response_generator import generate_research_response

# Output guardrails and correction
from app.agents.nodes.grounding_verifier import verify_research_grounding
from app.agents.nodes.answer_corrector import correct_research_answer
from app.agents.nodes.output_validator import validate_research_output


MAX_CORRECTION_ATTEMPTS = 1


def route_after_validation(state: ResearchState) -> str:
    if state.get("errors"):
        return "failed"

    return "success"


def route_after_grounding(state: ResearchState) -> str:

    grounding = state.get("grounding_result", {})

    # Accept only verified answers
    if grounding.get("grounded") is True:
        return "success"

    # Allow only one correction attempt
    attempts = state.get("correction_attempts", 0)

    if attempts < MAX_CORRECTION_ATTEMPTS:
        return "retry"

    return "failed"


def build_research_graph():

    workflow = StateGraph(ResearchState)

    # Register nodes
    workflow.add_node(
        "input_validation",
        validate_research_input
    )

    workflow.add_node(
        "query_analysis",
        analyze_research_query
    )

    workflow.add_node(
        "evidence_extraction",
        extract_research_evidence
    )

    workflow.add_node(
        "critical_analysis",
        analyze_research_evidence
    )

    workflow.add_node(
        "response_generation",
        generate_research_response
    )

    workflow.add_node(
        "grounding_verification",
        verify_research_grounding
    )

    workflow.add_node(
        "answer_correction",
        correct_research_answer
    )

    workflow.add_node(
        "output_validation",
        validate_research_output
    )

    # 1. Input validation
    workflow.add_edge(START, "input_validation")

    workflow.add_conditional_edges(
        "input_validation",
        route_after_validation,
        {
            "success": "query_analysis",
            "failed": END
        }
    )

    # 2. Research agent pipeline
    workflow.add_edge(
        "query_analysis",
        "evidence_extraction"
    )

    workflow.add_edge(
        "evidence_extraction",
        "critical_analysis"
    )

    workflow.add_edge(
        "critical_analysis",
        "response_generation"
    )

    # 3. First grounding verification
    workflow.add_edge(
        "response_generation",
        "grounding_verification"
    )

    # 4. Accept, retry, or reject
    workflow.add_conditional_edges(
        "grounding_verification",
        route_after_grounding,
        {
            "success": "output_validation",
            "retry": "answer_correction",
            "failed": END
        }
    )

    # 5. Correct the answer and verify again
    workflow.add_edge(
        "answer_correction",
        "grounding_verification"
    )

    # 6. Final structural validation
    workflow.add_conditional_edges(
        "output_validation",
        route_after_validation,
        {
            "success": END,
            "failed": END
        }
    )

    return workflow.compile()


research_graph = build_research_graph()
