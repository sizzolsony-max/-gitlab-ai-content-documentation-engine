import sys
from types import ModuleType, SimpleNamespace

from ai.crewai_orchestrator import run_documentation_crew
from ai.prompts import AGENT_PROMPTS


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
        prompts=AGENT_PROMPTS,
        model_name="gemini/gemini-2.5-flash",
        api_key="test-key",
    )

    assert "Final document" in markdown
    assert len(logs) == 5
    assert all(log["framework"] == "CrewAI" for log in logs)
    assert len(FakeCrew.last_agents) == 5
    assert len(FakeCrew.last_tasks) == 5
    assert FakeCrew.last_tasks[-1].kwargs["context"] == FakeCrew.last_tasks[:-1]
    assert "SRC-DOC-1" in FakeCrew.last_tasks[1].kwargs["description"]
    assert "review_status: pending_human_approval" in FakeCrew.last_tasks[-1].kwargs["description"]



def test_installed_crewai_api_supports_agent_task_and_sequential_crew():
    from crewai import Agent, Crew, LLM, Process, Task

    llm = LLM(
        model="gemini/gemini-2.5-flash",
        api_key="test-key",
        temperature=0.2,
        timeout=45,
        max_tokens=4096,
    )
    agent = Agent(
        role="Technical documentation reviewer",
        goal="Review source-grounded documentation.",
        backstory="You are a careful technical reviewer.",
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=2,
    )
    task = Task(
        description="Review a short draft.",
        expected_output="A concise review.",
        agent=agent,
        context=None,
    )
    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=False,
        memory=False,
        cache=False,
    )

    assert crew.process == Process.sequential
    assert len(crew.agents) == 1
    assert len(crew.tasks) == 1
