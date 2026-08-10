import copy
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("platform_policy", ROOT / "scripts/platform_policy.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


@pytest.mark.parametrize("release", ["24.04", "26.04"])
def test_supported_releases(release):
    assert policy.classify("Ubuntu", release, "x86_64") == "supported"


@pytest.mark.parametrize("release", ["22.04", "28.04"])
def test_unknown_releases_fail_closed(release):
    assert policy.classify("Ubuntu", release, "x86_64") == "unsupported_release"
    assert policy.classify("Ubuntu", release, "x86_64", allow_release=True) == "best_effort_override"


def test_architecture_and_distribution_policy():
    assert policy.classify("Ubuntu", "26.04", "aarch64") == "unsupported_architecture"
    assert policy.classify("Ubuntu", "26.04", "aarch64", allow_arch=True) == "best_effort_override"
    assert policy.classify("Debian", "26.04", "x86_64") == "unsupported_release"


def test_platform_metadata_and_package_fixtures_validate():
    result = policy.validate()
    assert result["supported_releases"] == ["24.04", "26.04"]
    assert result["managed_packages"] == 159
    assert result["components"] == ["main", "universe", "multiverse"]


def test_invalid_override_reference_is_rejected(monkeypatch):
    gv, platform = policy.load()
    bad = copy.deepcopy(gv)
    bad["apt_package_overrides"]["26.04"]["remove"] = ["invented-package"]
    monkeypatch.setattr(policy, "load", lambda: (bad, platform))
    with pytest.raises(ValueError, match="unknown packages"):
        policy.validate()


def test_doctor_platform_schema_and_classification():
    result = subprocess.run(["bash", str(ROOT / "scripts/doctor.sh"), "--json", "--profile", "base"],
                            text=True, capture_output=True)
    payload = json.loads(result.stdout)
    assert payload["platform"]["distribution"] == "Ubuntu"
    assert payload["platform"]["release"] in {"24.04", "26.04"}
    assert payload["platform"]["architecture"] == "x86_64"
    assert payload["platform"]["status"] == "supported"


def test_verify_uses_same_platform_classifications():
    text = (ROOT / "roles/verify/tasks/main.yml").read_text()
    for status in ("supported", "supported_with_package_override", "unsupported_release",
                   "unsupported_architecture", "best_effort_override"):
        assert status in text


def test_integration_and_ci_cover_both_releases():
    makefile = (ROOT / "Makefile").read_text()
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    for release in ("24.04", "26.04"):
        assert release in makefile
        assert release in workflow
