import json
from unittest.mock import Mock

import pytest
from huggingface_hub import constants

from backend.routes import models
from backend.utils.progress import ProgressManager


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", [False, True])
async def test_migration_reports_result_to_late_subscriber(tmp_path, monkeypatch, fail):
    source = tmp_path / "cache"
    (source / "models--voice").mkdir(parents=True)
    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(source))
    manager = ProgressManager()
    monkeypatch.setattr(models, "get_progress_manager", lambda: manager)
    jobs = []
    monkeypatch.setattr(models, "create_background_task", jobs.append)
    if fail:
        monkeypatch.setattr(models.shutil, "move", Mock(side_effect=OSError("disk full")))
    await models.migrate_models(models.models.ModelMigrateRequest(destination=str(tmp_path / "new")))
    await jobs.pop()
    response = await models.get_migration_progress()
    event = json.loads((await anext(response.body_iterator)).removeprefix("data: "))
    assert event["status"] == ("error" if fail else "complete")
    if fail:
        assert "disk full" in event["error"]
    await response.body_iterator.aclose()
