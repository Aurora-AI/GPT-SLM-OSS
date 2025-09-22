import importlib
import os
import sys


def pytest_sessionstart(session):
    # Prioritize the canonical source root so pytest doesn't import a shadow
    # package. Also add repo-local `src/` just after canon so optional modules
    # under repo-local code are available.
    canon = os.path.abspath("elysian/aurora-core/src")
    repo_src = os.path.abspath("src")

    # Remove empty entries and duplicates
    sys.path = [p for p in sys.path if p]

    # Ensure canonical root is first
    if canon in sys.path:
        sys.path.remove(canon)
    sys.path.insert(0, canon)

    # Insert repo src after canonical root (if present)
    if os.path.isdir(repo_src):
        if repo_src in sys.path:
            sys.path.remove(repo_src)
        sys.path.insert(1, repo_src)

    # Try to ensure the crawler package __path__ contains both repo-local and
    # canonical crawler directories, preferring repo-local so subpackages like
    # 'orchestration' (which live under src/) are discoverable.
    try:
        mc = importlib.import_module("aurora_platform.modules.crawler")
        repo_crawler = os.path.join(
            repo_src, "aurora_platform", "modules", "crawler")
        canon_crawler = os.path.join(
            canon, "aurora_platform", "modules", "crawler")

        crawler_paths = []
        if os.path.isdir(repo_crawler):
            crawler_paths.append(repo_crawler)
        if os.path.isdir(canon_crawler):
            crawler_paths.append(canon_crawler)
        if crawler_paths:
            mc.__path__[:] = crawler_paths
            # Clear any previously-imported crawler-related modules so they
            # will be re-imported from the newly-set paths.
            to_del = [k for k in list(sys.modules.keys()) if k.startswith(
                "aurora_platform.modules.crawler")]
            for k in to_del:
                try:
                    del sys.modules[k]
                except Exception:
                    pass
    except Exception:
        # best-effort; let pytest report the real import-time error later
        pass

    # As a further safety-net, register lightweight ModuleType placeholders so
    # importlib can discover subpackages without executing heavy package
    # initialization code from the canonical tree.
    try:
        from types import ModuleType

        ap_name = "aurora_platform"
        modules_name = "aurora_platform.modules"
        crawler_name = "aurora_platform.modules.crawler"

        repo_ap = os.path.join(repo_src, "aurora_platform")
        canon_ap = os.path.join(canon, "aurora_platform")
        ap_paths = []
        if os.path.isdir(repo_ap):
            ap_paths.append(repo_ap)
        if os.path.isdir(canon_ap) and canon_ap not in ap_paths:
            ap_paths.append(canon_ap)

        if ap_name not in sys.modules:
            ap_mod = ModuleType(ap_name)
            ap_mod.__path__ = ap_paths or [canon_ap]
            sys.modules[ap_name] = ap_mod
        else:
            ap_mod = sys.modules[ap_name]
            for p in ap_paths:
                if p not in getattr(ap_mod, "__path__", []):
                    ap_mod.__path__.append(p)

        if modules_name not in sys.modules:
            mod_mod = ModuleType(modules_name)
            mod_mod.__path__ = getattr(ap_mod, "__path__", ap_paths)
            sys.modules[modules_name] = mod_mod
            setattr(ap_mod, "modules", mod_mod)
        else:
            mod_mod = sys.modules[modules_name]

        repo_crawler = os.path.join(
            repo_src, "aurora_platform", "modules", "crawler")
        canon_crawler = os.path.join(
            canon, "aurora_platform", "modules", "crawler")
        crawler_paths = []
        if os.path.isdir(repo_crawler):
            crawler_paths.append(repo_crawler)
        if os.path.isdir(canon_crawler) and canon_crawler not in crawler_paths:
            crawler_paths.append(canon_crawler)

        if crawler_name not in sys.modules:
            crawler_mod = ModuleType(crawler_name)
            crawler_mod.__path__ = crawler_paths or [canon_crawler]
            sys.modules[crawler_name] = crawler_mod
            setattr(mod_mod, "crawler", crawler_mod)
        else:
            crawler_mod = sys.modules[crawler_name]
            for p in crawler_paths:
                if p not in getattr(crawler_mod, "__path__", []):
                    crawler_mod.__path__.append(p)
    except Exception:
        pass
