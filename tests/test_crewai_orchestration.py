import sys
from types import ModuleType, SimpleNamespace

from ai.crewai_orchestrator import run_documentation_crew


class FakeAgent:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeTask:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeCrew:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        FakeCrew.last_agents = kwargs["agents"]
        FakeCrew.last_tasks = kwargs["tasks"]

    def kickoff(self):
        outputs = [
            SimpleNamespace(raw=f"output from task {index}")
            for index in range(5)
        ]
        return SimpleNamespace(raw="# Final document\n\nreview_status: pending_human_approval", tasks_output=outputs)


def test_crewai_orchestrator_builds_five_specialist_agents_and_sequential_tasks(monkeypatch):
    fake = ModuleType("crewai")
    fake.Agent = FakeAgent
    fake.Task = FakeTask
    fake.Crew = FakeCrew
    fake.LLM = lambda **kwargs: SimpleNamespace(**kwargs)
    fake.Process = SimpleNamespace(sequential="sequential")
    monkeypatch.setitem(sys.modules, "crewai", fake)

    markdown, logs = run_documentation_crew(
        job={
            "title": "Example release note",
            "content_type": "release_notes",
            "audience": "DevOps engineers",
            "product_area": "Verify",
            "target_channel": "GitLab docs",
            "expected_length": "short",
            "raw_inputs": "Prepare a source-grounded note.",
            "owner": "docs@example.com",
        },
        context_pack={
            "retrieved_references": [{
                "source_id": "SRC-DOC-1",
                "title": "Official docs",
                "snippet": "A supported fact.",
                "source_url": "https://docs.gitlab.com/",
            }],
            "verified_reference_facts": [{
                "claim": "A supported fact.",
                "source_id": "SRC-DOC-1",
                "source_url": "https://docs.gitlab.com/",
            }],
            "identified_gaps": [],
        },
        tone_profile="Concise and factual.",
        style_constraints="Do not invent facts.",
        prompts={"context_reader": {"version": "v-test"}},
        model_name="gemini/gemini-2.5-flash",
        api_key="test-key",
    )

    assert "Final document" in markdown
    assert len(logs) == 5
    assert all(log["framework"] == "CrewAI" for log in logs)
    assert len(FakeCrew.last_agents) == 5
    assert len(FakeCrew.last_tasks) == 5
    assert FakeCrew.last_tasks[-1].kwargs["context"] == FakeCrew.last_tasks[:-1]
