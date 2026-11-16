import os
import shutil

import pytest

os.environ["DEMO_TODAY"] = "2026-10-14"  # tests run on one fixed date, before config reads it

import config  # noqa: E402
from llm import client  # noqa: E402


@pytest.fixture(autouse=True)
def _step_modes_never_call_azure(monkeypatch):
    """pytest never calls the real model (AGENTS, SPEC 13): no test sees the key, so every step-screen mode falls back
    unless the test installs a FakeLLM with client.set_llm. (Found 2026-10-27: a test that created a kit before
    installing its FakeLLM reached Azure.)"""
    from rag import embeddings

    for name in ("GW_AZURE_OPENAI_KEY", "AZURE_OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    client.set_llm(None)
    embeddings.set_embedder(None)  # nor the embedding API: retrieval is BM25 unless a test installs a FakeEmbedder
    monkeypatch.setattr(config, "REQUIRE_LOGIN", False)  # sign-in has its own tests (test_access.py)
    yield
    client.set_llm(None)
    embeddings.set_embedder(None)


@pytest.fixture(autouse=True)
def _chat_never_calls_azure():
    """pytest never calls the real model (AGENTS, SPEC 13). The Orchestrator chat builds its own Azure client whenever
    the key is in the environment, so every test starts with a chat model that is unavailable; a test that needs a
    model installs its own FakeChatLLM with chat_service.set_chat_llm."""
    from core import chat_service
    from llm.chat_client import ModelUnavailable

    class _Unavailable:
        def respond(self, **_):
            raise ModelUnavailable("tests never call the real model")

    chat_service.set_chat_llm(_Unavailable())
    yield
    chat_service.set_chat_llm(None)


@pytest.fixture(scope="session")
def built_db(tmp_path_factory):
    if not (config.DATASET_DIR / "data").exists():
        pytest.skip("data/raw/ not present (git-ignored); data tests need the raw dataset")
    from pipeline.build_app_db import build

    path = tmp_path_factory.mktemp("db") / "app.db"
    summary = build(path)
    return path, summary


@pytest.fixture
def app_db(built_db, tmp_path, monkeypatch):
    """A fresh copy of the built database for each test."""
    path = tmp_path / "app.db"
    shutil.copy(built_db[0], path)
    monkeypatch.setattr(config, "APP_DB", path)
    if config.AGENT_DB == config.DATA_DIR / "agent.db":  # a confirmed record rebuilds agent.db; never the real one
        monkeypatch.setattr(config, "AGENT_DB", tmp_path / "agent_built.db")
    return path


@pytest.fixture
def no_llm():
    client.set_llm(None)
    original = config.LLM_MODE
    config.LLM_MODE = "azure"
    import os
    saved = {k: os.environ.pop(k) for k in ("GW_AZURE_OPENAI_KEY", "AZURE_OPENAI_API_KEY") if k in os.environ}
    yield
    os.environ.update(saved)
    config.LLM_MODE = original
    client.set_llm(None)


@pytest.fixture
def fake_llm():
    from llm.fake_responses import demo_fake_llm

    fake = demo_fake_llm()
    client.set_llm(fake)
    yield fake
    client.set_llm(None)


@pytest.fixture
def agent_db(tmp_path, monkeypatch):
    """A tiny SPEC 3.4 agent.db from tests/fixtures/agent_db.sql, used by every chat tool."""
    import sqlite3
    from pathlib import Path

    path = tmp_path / "agent.db"
    con = sqlite3.connect(path)
    con.executescript((Path(__file__).parent / "fixtures" / "agent_db.sql").read_text())
    con.commit()
    con.close()
    monkeypatch.setattr(config, "AGENT_DB", path)
    return path
