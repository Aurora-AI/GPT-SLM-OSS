import tempfile
import textwrap

from aurora_platform.modules.crawler.orchestration.profiles import Profiles


def test_profiles_loads_yaml(tmp_path):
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
