"""Evaluation Database Interface."""

from datetime import datetime, timezone
import json
from evals.judge import EvalResult

def log_eval_run(run_id: str, test_id: str, query: str, agents_fired: list[str], answer: str, latency_ms: int, eval_result: EvalResult):
    """Log the execution and the evaluation result to Redshift.
    
    In our local development environment, we mock this insertion.
    In production, this would execute an INSERT into the Redshift `agent_runs` 
    and a joined `eval_scores` table.
    """
    
    log_entry = {
        "run_id": run_id,
        "test_id": test_id,
        "query": query,
        "agents_fired": agents_fired,
        "answer": answer,
        "latency_ms": latency_ms,
        "scores": {
            "factual_accuracy": eval_result.factual_accuracy,
            "hallucination_score": eval_result.hallucination_score,
            "agent_routing_accuracy": eval_result.agent_routing_accuracy,
            "groundedness": eval_result.groundedness,
            "overall_score": eval_result.overall_score
        },
        "reasoning": eval_result.reasoning,
        "ts": datetime.now(timezone.utc).isoformat()
    }
    
    # In lieu of a real Redshift connection, we write to a local file for the React dashboard to read.
    # This fulfills the local eval mock requirements without crashing.
    log_file = "evals/results.jsonl"
    
    try:
        with open(log_file, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        print(f"Failed to write eval log to file: {e}")
        
    # Example Redshift connection block (disabled locally)
    # try:
    #     with get_pg_connection() as conn:
    #         with conn.cursor() as cur:
    #             cur.execute("INSERT INTO agent_runs ...", (...))
    #         conn.commit()
    # except Exception as exc:
    #     print(f"Redshift log error: {exc}")
