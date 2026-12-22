
import time


def invoke_with_retry(
    graph,
    initial_state: dict,
    max_retries: int = 2,
    retry_delay: int = 30
):
    """
    Retry transient API failures.
    Do not retry daily quota exhaustion.
    """

    for attempt in range(max_retries + 1):

        try:
            return graph.invoke(initial_state)

        except Exception as exc:

            error_message = str(exc).lower()

            is_rate_limit = (
                "429" in error_message
                or "rate_limit_exceeded" in error_message
            )

            is_daily_limit = (
                "requests per day" in error_message
                or "rpd" in error_message
            )

            if is_daily_limit:
                raise RuntimeError(
                    "Daily LLM request quota exhausted. "
                    "Evaluation case was not completed."
                ) from exc

            if not is_rate_limit or attempt == max_retries:
                raise

            time.sleep(retry_delay * (attempt + 1))

    raise RuntimeError("Graph invocation failed.")
