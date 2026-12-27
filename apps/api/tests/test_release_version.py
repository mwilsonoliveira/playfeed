import json
from pathlib import Path

from playfeed import USER_AGENT, __version__
from playfeed.config import Settings
from playfeed.main import create_app


def test_monorepo_release_version(tmp_path):
    """REL-01/02: coordinated manifests, API metadata and release documentation."""
    repo = Path(__file__).resolve().parents[3]
    for manifest in ("package.json", "apps/web/package.json", "apps/api/package.json", "packages/contracts/package.json"):
        assert json.loads((repo / manifest).read_text(encoding="utf-8"))["version"] == __version__
    assert USER_AGENT == f"Playfeed/{__version__}"
    sources = tmp_path / "sources.json"
    sources.write_text("[]", encoding="utf-8")
    app = create_app(Settings(db_path=tmp_path / "isolated.sqlite", sources_path=sources, scheduler_enabled=False))
    assert app.openapi()["info"]["version"] == __version__
    assert f"Playfeed {__version__}" in (repo / "README.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in (repo / "CHANGELOG.md").read_text(encoding="utf-8")
