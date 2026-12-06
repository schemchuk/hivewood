"""A private temp folder for one child process, gone when it ends (T38, hivewood #59).

Remotion leaves a ~45 MB webpack bundle in the temp folder on every render and does not
always remove it; /tmp here is a 7.5 GB tmpfs, and 159 such leftovers filled it and stopped
the daily cycle on 2026-12-06. Every render child (ours and assembly's) gets its own
`TMPDIR`, removed afterwards, whatever the child's end.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager

PREFIX = "hivewood-"


@contextmanager
def private_tmp() -> Iterator[dict[str, str]]:
    """The environment for a child with its own TMPDIR; the folder is removed on exit."""
    folder = tempfile.mkdtemp(prefix=PREFIX)
    env = dict(os.environ, TMPDIR=folder, TMP=folder, TEMP=folder)
    try:
        yield env
    finally:
        shutil.rmtree(folder, ignore_errors=True)
