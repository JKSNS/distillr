# Checks the shipped example specs and their clip plans without rendering anything

from pathlib import Path

import pytest

from distillr import ctf_video, solve_video

SOLVE_DIR = Path(__file__).resolve().parent.parent / "examples" / "solve_of_the_day"
CTF_DIR = Path(__file__).resolve().parent.parent / "examples" / "ctf_of_the_day"


@pytest.mark.parametrize("spec_path", sorted(SOLVE_DIR.glob("*.json")))
def test_solve_specs_plan_six_clips(spec_path):
    spec = solve_video.SolveSpec.from_json(spec_path)
    clips = solve_video._clips(spec)
    # intro, problem, approach, code, complexity, outro
    assert len(clips) == 6
    assert all(c.narration.strip() for c in clips)
    assert spec.code.strip()


@pytest.mark.parametrize("spec_path", sorted(CTF_DIR.glob("*.json")))
def test_ctf_specs_align_narration_with_steps(spec_path):
    spec = ctf_video.CtfSpec.from_json(spec_path)
    # one stepN narration key per step
    for i in range(len(spec.steps)):
        assert f"step{i}" in spec.narration, f"missing step{i} in {spec_path.name}"
    clips = ctf_video._clips(spec)
    # intro, setup, each step, takeaway, flag
    assert len(clips) == 2 + len(spec.steps) + 2
    assert all(c.narration.strip() for c in clips)


def test_solve_code_is_runnable():
    # The shipped Maximum Subarray solution has to give the right answer
    spec = solve_video.SolveSpec.from_json(SOLVE_DIR / "maximum_subarray.json")
    ns = {}
    exec(spec.code, ns)  # noqa: S102
    fn = next(v for v in ns.values() if callable(v))
    assert fn([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
