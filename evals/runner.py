"""CLI Runner for the FinOS Evaluation Harness.

Executes test suites, runs LLM-as-a-judge / offline grading, and outputs
comprehensive benchmark metric tables for CI/CD gates and README reporting.
"""

from __future__ import annotations

import argparse
import sys
import time
from uuid import uuid4

from finos.agents.graph import build_graph
from langchain_core.messages import HumanMessage

from evals.db import log_eval_run
from evals.judge import EvalResult, evaluate_run
from evals.test_suite import TestCase, get_full_suite, get_smoke_suite


def run_test(test_case: TestCase, graph) -> tuple[bool, EvalResult, int, list[str]]:
    """Run a single test case through the agent and evaluate it."""
    state = {
        "user_id": "test_eval_user",
        "messages": [HumanMessage(content=test_case.question)],
        "memory_context": [],
        "agents_fired": [],
        "autopilot_enabled": "autopilot" in test_case.question.lower(),
    }

    start_time = time.time()

    try:
        result = graph.invoke(state)
        actual_answer = str(result["messages"][-1].content)
        actual_agents_fired = result.get("agents_fired", [])
    except Exception as e:
        actual_answer = f"ERROR: {str(e)}"
        actual_agents_fired = []

    latency_ms = int((time.time() - start_time) * 1000)

    try:
        eval_result = evaluate_run(test_case, actual_answer, actual_agents_fired)
        passed = eval_result.overall_score >= 0.75

        log_eval_run(
            run_id=str(uuid4()),
            test_id=test_case.id,
            query=test_case.question,
            agents_fired=actual_agents_fired,
            answer=actual_answer,
            latency_ms=latency_ms,
            eval_result=eval_result,
        )
        return passed, eval_result, latency_ms, actual_agents_fired
    except Exception as e:
        fallback_res = EvalResult(
            factual_accuracy=0.0,
            hallucination_score=1.0,
            agent_routing_accuracy=0.0,
            groundedness=0.0,
            reasoning=f"Evaluation failed: {e}",
        )
        return False, fallback_res, latency_ms, actual_agents_fired


def main():
    parser = argparse.ArgumentParser(description="FinOS Evaluation Runner")
    parser.add_argument("--smoke", action="store_true", help="Run the quick smoke suite for CI")
    parser.add_argument("--full", action="store_true", help="Run the full 35-case test suite")
    args = parser.parse_args()

    if args.full:
        suite = get_full_suite()
        print(f"Starting FULL evaluation suite ({len(suite)} cases)...")
    elif args.smoke:
        suite = get_smoke_suite()
        print(f"Starting SMOKE evaluation suite ({len(suite)} cases)...")
    else:
        suite = get_smoke_suite()
        print(f"Defaulting to SMOKE evaluation suite ({len(suite)} cases)...")

    graph = build_graph()

    results: list[dict] = []
    passed_count = 0

    print("\n" + "=" * 90)
    print(f"{'TEST ID':<26} | {'CATEGORY':<14} | {'SCORE':<7} | {'STATUS':<8} | {'LATENCY':<8}")
    print("-" * 90)

    for test in suite:
        passed, eval_res, latency, actual_agents = run_test(test, graph)
        if passed:
            passed_count += 1

        status_str = "PASS" if passed else "FAIL"
        print(f"{test.id:<26} | {test.category:<14} | {eval_res.overall_score:<7.2f} | {status_str:<8} | {latency}ms")

        results.append(
            {
                "id": test.id,
                "category": test.category,
                "score": eval_res.overall_score,
                "factual": eval_res.factual_accuracy,
                "hallucination": eval_res.hallucination_score,
                "routing": eval_res.agent_routing_accuracy,
                "groundedness": eval_res.groundedness,
                "latency_ms": latency,
                "passed": passed,
            }
        )

    total = len(suite)
    pass_rate = (passed_count / total) * 100 if total > 0 else 0.0
    avg_score = sum(r["score"] for r in results) / total if total > 0 else 0.0
    avg_factual = sum(r["factual"] for r in results) / total if total > 0 else 0.0
    avg_hallucination = sum(r["hallucination"] for r in results) / total if total > 0 else 0.0
    avg_routing = sum(r["routing"] for r in results) / total if total > 0 else 0.0
    avg_latency = sum(r["latency_ms"] for r in results) / total if total > 0 else 0.0

    print("=" * 90)
    print("\n## 📊 FINOS EVALUATION REPORT")
    print(f"- **Pass Rate:** {passed_count}/{total} ({pass_rate:.1f}%)")
    print(f"- **Mean Quality Score:** {avg_score:.2f} / 1.00")
    print(f"- **Factual Accuracy:** {avg_factual * 100:.1f}%")
    print(f"- **Hallucination Rate:** {avg_hallucination * 100:.1f}%")
    print(f"- **Agent Routing Accuracy:** {avg_routing * 100:.1f}%")
    print(f"- **Mean Latency:** {avg_latency:.1f} ms")

    if pass_rate < 75.0:
        print("\n❌ GATE FAILED: Pass rate is below the 75% quality threshold!")
        sys.exit(1)
    else:
        print("\n✅ GATE PASSED: Production-grade quality criteria satisfied.")
        sys.exit(0)


if __name__ == "__main__":
    main()
