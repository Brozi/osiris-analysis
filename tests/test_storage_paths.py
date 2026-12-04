import os
from pathlib import Path

from osiris_analysis.storage import (
    all_data_paths,
    cyfronet_project_root,
    data_subdir,
    load_storage_config,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "storage.yaml"


def test_default_cyfronet_root():
    cfg = load_storage_config(CONFIG)
    assert cyfronet_project_root(cfg) == Path(
        "/net/pr2/projects/plgrid/plggziolko/osiris-analysis"
    )


def test_env_override(monkeypatch):
    monkeypatch.setenv("OSIRIS_CYFRONET_DATA_ROOT", "/tmp/osiris-test-root")
    cfg = load_storage_config(CONFIG)
    assert cyfronet_project_root(cfg) == Path("/tmp/osiris-test-root")
    monkeypatch.delenv("OSIRIS_CYFRONET_DATA_ROOT", raising=False)


def test_subdirs_under_root():
    cfg = load_storage_config(CONFIG)
    paths = all_data_paths(cfg)
    root = cyfronet_project_root(cfg)
    assert paths["raw"] == root / "raw"
    assert paths["figures"] == root / "reports" / "figures"
    assert data_subdir("manifests", cfg).name == "manifests"