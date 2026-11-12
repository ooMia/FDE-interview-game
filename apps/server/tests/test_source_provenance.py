"""Verify editable imports resolve inside the active FDE checkout or Git worktree."""

from pathlib import Path
from types import ModuleType

import fde_profile
import fde_profile.models
import pytest

import server
import server.interview_loop

pytestmark = pytest.mark.integration


def test_editable_import_origins_match_active_checkout() -> None:
    server_root = Path(__file__).resolve().parents[1]
    workspace_root = server_root.parents[1]
    origins: tuple[tuple[ModuleType, Path], ...] = (
        (server, server_root / "src/server/__init__.py"),
        (server.interview_loop, server_root / "src/server/interview_loop.py"),
        (
            fde_profile,
            workspace_root / "packages/fde-profile/src/fde_profile/__init__.py",
        ),
        (
            fde_profile.models,
            workspace_root / "packages/fde-profile/src/fde_profile/models.py",
        ),
    )
    for module, expected in origins:
        assert module.__file__ is not None, f"{module.__name__} has no source file"
        actual = Path(module.__file__).resolve(strict=True)
        assert actual == expected.resolve(strict=True), (
            f"{module.__name__} imported from {actual}; "
            f"expected this checkout: {expected}"
        )
