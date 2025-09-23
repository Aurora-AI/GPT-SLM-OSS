from typing import List

from fastapi import HTTPException, status

from ..schemas.cliente_schema import Cliente, ClienteCreate


def create_cliente(cliente_data: ClienteCreate) -> Cliente:
    # TODO: Implementar persistência sem Firebase
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidade removida - Firebase não está mais em uso",
    )


def get_all_clientes() -> List[Cliente]:
    # TODO: Implementar persistência sem Firebase
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidade removida - Firebase não está mais em uso",
    )
