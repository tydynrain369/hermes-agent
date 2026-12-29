"""Regression: a concurrent config/env write to an unrelated profile must not fail an admitted turn.

#178522: ``prepared_profile_runtime_scope`` did not catch _ScopeInvalidatedError, so two writes
anywhere during off-loop preparation aborted the turn. The fix binds an uncached off-loop
preparation instead of raising.
"""

import pytest

import gateway.run_profile_scope as rps
from gateway import profile_scope_prefetch as prefetch
from hermes_cli.config_backend import write_config_key


@pytest.mark.asyncio
async def test_prepared_scope_survives_concurrent_unrelated_profile_write(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "hermes"))
    (tmp_path / "hermes").mkdir()
    profile_a = root / "profile_a"
    profile_b = root / "profiles" / "profile_b"
    profile_a.mkdir(parents=True)
    profile_b.mkdir(parents=True)
    (profile_a / ".env").write_text("FOO=bar\n")
    (profile_a / "config.yaml").write_text("terminal:\n  backend: local\n")
    (profile_b / "config.yaml").write_text("terminal:\n  backend: local\n")

    original = rps.prepare_profile_runtime_scope
    writes = []

    def concurrent_other_profile_write(*args, **kwargs):
        writes.append(1)
        # Simulate another thread writing an unrelated profile's config.yaml while the
        # inbound turn prepares profile_a off-loop.
        write_config_key(profile_b / "config.yaml", "display.skin", "skin-1")
        return original(*args, **kwargs)

    monkeypatch.setattr(rps, "prepare_profile_runtime_scope", concurrent_other_profile_write)

    async with prefetch.prepared_profile_runtime_scope(profile_a):
        pass

    assert writes, "expected the unrelated-profile write to fire during preparation"
    # The fallback must not cache a possibly stale scope.
    assert prefetch._last_prepared(profile_a) is None