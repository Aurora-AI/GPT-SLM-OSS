# -*- coding: utf-8 -*-
try:
    from .client import TCERNClient  # noqa: F401
except Exception:
    # fallback — se necessário, alinhe ao nome real do arquivo
    from .tce_client import TCERNClient  # type: ignore  # noqa: F401
