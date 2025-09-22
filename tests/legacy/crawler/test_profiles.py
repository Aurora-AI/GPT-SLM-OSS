import textwrap

import pytest

try:
    from aurora_platform.modules.crawler.orchestration.profiles import (  # noqa: F401
        Profiles,
    )
except ImportError:
    Profiles = None


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.orchestration")
def test_profiles_loads_yaml(tmp_path):
    if Profiles is None:
        pytest.skip("Module not available")

    data = textwrap.dedent(
        """
        domains:
          example.com:
            rate: 2
            delay: 0.25
            headers:
              X-Test: ok
        """
    )
    path = tmp_path / "profiles.yaml"
    path.write_text(data, encoding="utf-8")

    profiles = Profiles(str(path))
    profile = profiles.get("example.com")
    assert profile is not None
    assert profile.rate_per_second == 2.0
    assert profile.crawl_delay == 0.25
    assert profile.headers == {"X-Test": "ok"}

    assert profiles.get("missing.com") is None
