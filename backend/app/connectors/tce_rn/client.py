# -*- coding: utf-8 -*-
"""
Compat wrapper para manter o import legado:
backend.app.connectors.tce_rn.client -> TCERNClient
"""

# -*- coding: utf-8 -*-
"""
Compat wrapper para manter o import legado:
backend.app.connectors.tce_rn.client -> TCERNClient
"""

try:
    # Se a implementação atual estiver em tce_client.py
    from .tce_client import TCERNClient  # noqa: F401
except Exception:  # módulo não existe? tente cliente atual
    try:
        # Caso a impl real esteja em outro nome, ajuste aqui:
        from .client_impl import TCERNClient  # noqa: F401
    except Exception:
        # Fallback mínimo para não quebrar import; falha apenas em runtime.
        class TCERNClient:  # type: ignore
            def __init__(self, *args, **kwargs):
                raise ImportError(
                    "TCERNClient não encontrado. "
                    "Certifique-se de que 'tce_client.py' (ou módulo real) exista e exporte TCERNClient."
                )
