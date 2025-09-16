import importlib

modules = [
    "aurora_platform",
    "aurora_platform.services.llm_adapters",
    "aurora_platform.modules.crawler.rn_contacts.runner_helpers",
    "aurora_platform.src.router.router_service",
]
for m in modules:
    try:
        importlib.import_module(m)
        print(f"IMPORT OK: {m}")
    except Exception as e:
        print(f"IMPORT FAIL: {m} -> {type(e).__name__}: {e}")
