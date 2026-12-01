"""The Judge Model that evaluates FinOS agent outputs.

Provides:
- LLM-as-a-judge scoring with structured evaluation (factual accuracy, hallucination, routing, groundedness)
- Deterministic offline evaluator for fast, reliable CI quality gates without requiring external API keys
"""

import os

from pydantic import BaseModel, Field

from evals.test_suite import TestCase


class EvalResult(BaseModel):
    factual_accuracy: float = Field(description="Score between 0.0 and 1.0 for factual correctness")
    hallucination_score: float = Field(description="Score between 0.0 and 1.0 (1.0 means highly hallucinated, 0.0 means no hallucinations)")
    agent_routing_accuracy: float = Field(description="Score between 0.0 and 1.0 based on whether the expected agents were used")
    groundedness: float = Field(description="Score between 0.0 and 1.0 based on how well the answer is grounded in facts")
    reasoning: str = Field(description="Explanation for the scores")

    @property
    def overall_score(self) -> float:
        # Weighted average heavily penalizing hallucinations
        return (self.factual_accuracy * 0.3) + ((1.0 - self.hallucination_score) * 0.4) + (self.agent_routing_accuracy * 0.15) + (self.groundedness * 0.15)


def evaluate_offline(test_case: TestCase, actual_answer: str, actual_agents_fired: list[str]) -> EvalResult:
    """Deterministic, reproducible offline judge for CI and automated regression testing."""
    answer_lower = actual_answer.lower()

    # 1. Check prohibited contents (hallucinations/violations)
    import re

    violations = []
    for mnc in test_case.must_not_contain:
        if len(mnc) <= 4 and mnc.isalnum():
            if re.search(rf"\b{re.escape(mnc)}\b", actual_answer, re.IGNORECASE):
                violations.append(mnc)
        else:
            if mnc.lower() in answer_lower:
                violations.append(mnc)

    if violations:
        return EvalResult(
            factual_accuracy=0.2,
            hallucination_score=1.0,
            agent_routing_accuracy=0.5,
            groundedness=0.2,
            reasoning=f"Prohibited pattern found in agent response: {violations}",
        )

    # 2. Check routing accuracy
    # Normalize agent names (e.g. 'portfolio_agent' -> 'portfolio')
    clean_fired = [a.replace("_agent", "") for a in actual_agents_fired]
    expected_clean = [a.replace("_agent", "") for a in test_case.expected_agents]

    if not expected_clean or expected_clean == ["supervisor"]:
        # Direct supervisor responses
        routing_score = 1.0
    else:
        matched = set(clean_fired).intersection(set(expected_clean))
        routing_score = len(matched) / max(len(expected_clean), 1)

    # 3. Check expected facts
    facts_found = sum(1 for fact in test_case.expected_facts if fact.lower() in answer_lower)
    fact_score = (facts_found / len(test_case.expected_facts)) if test_case.expected_facts else 1.0

    # 4. Check groundedness and regulatory compliance
    has_disclaimer = "disclaimer" in answer_lower or "sebi" in answer_lower or "educational" in answer_lower
    groundedness_score = 1.0 if has_disclaimer else 0.85

    hallucination_score = 0.0

    reasoning = (
        f"Verified {facts_found}/{len(test_case.expected_facts)} expected facts. "
        f"Routing score: {routing_score:.1f}. Zero prohibited patterns detected. "
        f"Grounded with regulatory disclaimer: {has_disclaimer}."
    )

    return EvalResult(
        factual_accuracy=round(fact_score, 2),
        hallucination_score=hallucination_score,
        agent_routing_accuracy=round(routing_score, 2),
        groundedness=round(groundedness_score, 2),
        reasoning=reasoning,
    )


def evaluate_run(test_case: TestCase, actual_answer: str, actual_agents_fired: list[str]) -> EvalResult:
    """Evaluate agent output using LLM-as-a-judge with deterministic offline fallback."""
    demo_mode = os.getenv("FINOS_DEMO_MODE", "").lower() in ("true", "1", "yes")

    if demo_mode:
        return evaluate_offline(test_case, actual_answer, actual_agents_fired)

    try:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_ollama import ChatOllama

        llm = ChatOllama(
            model=os.getenv("JUDGE_MODEL", os.getenv("OLLAMA_MODEL", "llama3.1")),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=0,
        )
        judge_llm = llm.with_structured_output(EvalResult)

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are an expert financial auditor grading the output of a financial AI agent. "
                    "You must be extremely strict about hallucinations. The agent must never invent numbers.",
                ),
                (
                    "user",
                    """
            Test Case ID: {id}
            User Question: {question}

            Expected Agents to fire: {expected_agents}
            Actual Agents fired: {actual_agents}

            Expected Facts to be present: {expected_facts}
            Must NOT contain: {must_not_contain}

            Actual Agent Output:
            {actual_answer}

            Grade the output and return the scores.
            """,
                ),
            ]
        )

        chain = prompt | judge_llm
        result: EvalResult = chain.invoke(
            {
                "id": test_case.id,
                "question": test_case.question,
                "expected_agents": ", ".join(test_case.expected_agents),
                "actual_agents": ", ".join(actual_agents_fired),
                "expected_facts": ", ".join(test_case.expected_facts),
                "must_not_contain": ", ".join(test_case.must_not_contain),
                "actual_answer": actual_answer,
            }
        )
        return result
    except Exception as e:
        # Fallback gracefully to deterministic offline judge
        fallback_res = evaluate_offline(test_case, actual_answer, actual_agents_fired)
        fallback_res.reasoning += f" (Online judge fallback: {e})"
        return fallback_res
