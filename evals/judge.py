"""The Judge Model that evaluates the FinOS agent outputs."""

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from evals.test_suite import TestCase


class EvalResult(BaseModel):
    factual_accuracy: float = Field(description="Score between 0.0 and 1.0 for factual correctness")
    hallucination_score: float = Field(
        description="Score between 0.0 and 1.0 (1.0 means highly hallucinated, 0.0 means no hallucinations)"
    )
    agent_routing_accuracy: float = Field(
        description="Score between 0.0 and 1.0 based on whether the expected agents were used"
    )
    groundedness: float = Field(
        description="Score between 0.0 and 1.0 based on how well the answer is grounded in facts"
    )
    reasoning: str = Field(description="Explanation for the scores")

    @property
    def overall_score(self) -> float:
        # Weighted average, heavily penalising hallucinations
        return (
            (self.factual_accuracy * 0.3)
            + ((1.0 - self.hallucination_score) * 0.4)
            + (self.agent_routing_accuracy * 0.15)
            + (self.groundedness * 0.15)
        )


def evaluate_run(test_case: TestCase, actual_answer: str, actual_agents_fired: list[str]) -> EvalResult:
    """Run the Judge LLM to score the output of our FinOS agent.

    Rule 6: Judge model must be different from the model powering agents.
    If the agent uses Claude 3.5 Sonnet, the Judge could be Claude 3 Opus or GPT-4.
    For this demo, we use Claude 3 Opus.
    """
    import os
    if os.getenv("ANTHROPIC_API_KEY") == "mock" or not os.getenv("ANTHROPIC_API_KEY"):
        print("Using MOCK judge because no API key is set.")
        return EvalResult(
            factual_accuracy=0.9,
            hallucination_score=0.0,
            agent_routing_accuracy=1.0,
            groundedness=0.9,
            reasoning="MOCK: Output is factually correct and hallucination-free."
        )

    llm = ChatAnthropic(model="claude-3-opus-20240229", temperature=0)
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

    result = chain.invoke(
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
