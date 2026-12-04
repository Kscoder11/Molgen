"""Initialize the disposable test database before scientific or API imports."""

import os
import sys
import tempfile
from pathlib import Path

root = tempfile.TemporaryDirectory()


def activate():
    url = "sqlite:///" + (Path(root.name) / "test.sqlite").as_posix()
    if "app.models" in sys.modules and str(sys.modules["app.models"].engine.url) != url:
        raise RuntimeError(
            "Refusing to run tests against an existing application database"
        )
    os.environ.update(MOLGEN_DATA=root.name, DATABASE_URL=url, MOLGEN_WORKER="0")
