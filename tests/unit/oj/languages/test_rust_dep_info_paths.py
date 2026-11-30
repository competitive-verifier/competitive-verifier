"""Tests for dep-info (.d) file discovery across Cargo directory layouts.

Cargo 1.100.0 moved dep-info files for ordinary targets from
``target/debug/deps`` to ``target/debug/build/<pkg>/<hash>/out`` (#261).
``_dep_info_paths`` must yield candidates from BOTH layouts so ``oj-resolve``
keeps working regardless of the Cargo version used to build the project.
"""

import os
import pathlib

from competitive_verifier.oj.languages import rust


class _FakeTarget(dict):
    """A target dict shaped like the ones produced by ``cargo metadata``."""


def _target(name: str = "foo", kind: str = "lib", src_path: str = "src/lib.rs"):
    return {
        "name": name,
        "kind": [kind],
        "src_path": src_path,
        "crate_types": [kind],
    }


def test_dep_info_paths_finds_legacy_deps_layout(tmp_path: pathlib.Path):
    # Cargo <= 1.99: dep-info lives in target/debug/deps/<crate>-*.d
    deps_dir = tmp_path / "debug" / "deps"
    os.makedirs(deps_dir, exist_ok=True)
    dep_info = deps_dir / "foo-abc123.d"
    dep_info.write_text("")

    metadata = {"target_directory": str(tmp_path)}
    found = list(rust._dep_info_paths(metadata, _target()))

    assert dep_info in found


def test_dep_info_paths_finds_cargo_1100_build_out_layout(tmp_path: pathlib.Path):
    # Cargo >= 1.100.0: dep-info lives in target/debug/build/<pkg>/<hash>/out/<crate>-*.d
    out_dir = tmp_path / "debug" / "build" / "foo-9f8e7d" / "out"
    os.makedirs(out_dir, exist_ok=True)
    dep_info = out_dir / "foo-abc123.d"
    dep_info.write_text("")

    metadata = {"target_directory": str(tmp_path)}
    found = list(rust._dep_info_paths(metadata, _target()))

    assert dep_info in found


def test_dep_info_paths_finds_both_layouts_simultaneously(tmp_path: pathlib.Path):
    # During a transition both layouts may be present; both must be discovered.
    deps_dir = tmp_path / "debug" / "deps"
    os.makedirs(deps_dir, exist_ok=True)
    legacy = deps_dir / "foo-legacy.d"
    legacy.write_text("")

    out_dir = tmp_path / "debug" / "build" / "foo-9f8e7d" / "out"
    os.makedirs(out_dir, exist_ok=True)
    modern = out_dir / "foo-modern.d"
    modern.write_text("")

    metadata = {"target_directory": str(tmp_path)}
    found = list(rust._dep_info_paths(metadata, _target()))

    assert legacy in found
    assert modern in found


def test_dep_info_paths_empty_when_no_files(tmp_path: pathlib.Path):
    metadata = {"target_directory": str(tmp_path)}
    assert list(rust._dep_info_paths(metadata, _target())) == []