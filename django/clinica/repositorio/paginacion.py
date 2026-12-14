"""Paginación y ordenamiento en servidor con lista blanca de campos permitidos."""

MAX_PAGE_SIZE = 100


def leer_parametros_paginacion(query_params) -> tuple[int, int, str]:
    try:
        page = max(1, int(query_params.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(query_params.get("page_size", 20))
    except (TypeError, ValueError):
        page_size = 20
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    ordering = (query_params.get("ordering") or "").strip()
    return page, page_size, ordering


def paginar_queryset(
    queryset,
    page: int = 1,
    page_size: int = 20,
    ordering: str = "",
    campos_orden_permitidos: tuple[str, ...] = (),
    orden_default: str = "-creado_en",
) -> dict:
    """Aplica ordenamiento seguro (whitelist) y slice eficiente sobre un QuerySet."""
    campo_orden = orden_default
    if ordering:
        campo_limpio = ordering.lstrip("-")
        if campo_limpio in campos_orden_permitidos:
            campo_orden = ordering

    if campo_orden:
        queryset = queryset.order_by(campo_orden)

    total = queryset.count()
    inicio = (page - 1) * page_size
    fin = inicio + page_size
    return {
        "items": list(queryset[inicio:fin]),
        "page": page,
        "page_size": page_size,
        "total": total,
    }
