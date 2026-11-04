"""The runner's refusals and warnings. Nothing here calls a model."""

import argparse

import pytest

from jnana_bench import run


def args(**kw):
    return argparse.Namespace(no_judge=kw.get("no_judge", False))


def test_it_refuses_to_start_without_models_and_says_what_is_missing(capsys):
    assert run.main(["--agent", "jnana_pipeline", "--split", "smoke"]) == 2
    err = capsys.readouterr().err
    assert "--llm-agent" in err and "--llm-user" in err


def test_it_refuses_gemini_models_without_a_key_or_with_the_wrong_provider(capsys, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert run.main(["--agent", "jnana_pipeline", "--llm-agent", "gemini/x", "--llm-user", "gemini/y"]) == 2
    assert "GEMINI_API_KEY is not set" in capsys.readouterr().err


def test_judge_warnings_cover_each_way_the_judge_can_be_missing(monkeypatch):
    assert "No judge" in run.judge_warnings(args())[0]
    assert "--no-judge" in run.judge_warnings(args(no_judge=True))[0]

    monkeypatch.setenv("BENCH_JUDGE_MODEL", "anthropic/claude-x")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert "ANTHROPIC_API_KEY is not set" in run.judge_warnings(args())[0]

    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    assert run.judge_warnings(args()) == []

    monkeypatch.setenv("BENCH_AGENT_MODEL", "anthropic/claude-x")
    assert "model under test" in run.judge_warnings(args())[0]


def test_the_report_cli_passes_no_judge_through(monkeypatch, tmp_path):
    from jnana_bench import report

    calls = []
    monkeypatch.setattr(report.Results, "load", classmethod(lambda cls, path: object()))
    monkeypatch.setattr(report, "write_reports", lambda results, out, meta, use_judge=True: calls.append(use_judge) or {})
    report.main([str(tmp_path / "results.json"), "--no-judge"])
    report.main([str(tmp_path / "results.json")])
    assert calls == [False, True]
