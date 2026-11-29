import os
import tempfile

import pytest

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SEED_DEMO"] = "true"
os.environ.pop("ANTHROPIC_API_KEY", None)

from app import db, dialogue, seed  # noqa: E402


@pytest.fixture(autouse=True)
def fresh():
    db.init_db()
    db.wipe()
    seed.seed()
    dialogue.reset_sessions()
    yield


@pytest.fixture
def say():
    def _say(text, lang="en", sid="t"):
        return dialogue.handle(sid, text, lang)
    return _say
