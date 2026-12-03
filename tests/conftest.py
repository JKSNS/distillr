import pytest

from distillr.models import Item


@pytest.fixture
def paper_item():
    return Item(
        source="arxiv",
        title="A Grounded Agent for Vulnerability Triage",
        url="https://arxiv.org/abs/2601.00001",
        summary=(
            "We propose a retrieval-augmented agent that triages security findings. "
            "Our method combines static analysis with an LLM planner. "
            "We show a 22% improvement over prior baselines on a benchmark of 400 cases. "
            "The approach is evaluated across three codebases."
        ),
        authors=("A. Researcher", "B. Coauthor"),
        published="2026-07-14",
        tags=("cs.CR", "cs.AI"),
        kind="paper",
        metrics={"upvotes": 42.0},
    )


@pytest.fixture
def project_item():
    return Item(
        source="github",
        title="acme/fastrag",
        url="https://github.com/acme/fastrag",
        summary="acme/fastrag. A fast local retrieval library.",
        authors=("acme",),
        published="2026-07-13",
        tags=("python", "retrieval"),
        kind="project",
        metrics={"stars": 900.0},
    )
