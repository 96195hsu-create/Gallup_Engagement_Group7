import shutil

import pytest

import config
from llm import client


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
