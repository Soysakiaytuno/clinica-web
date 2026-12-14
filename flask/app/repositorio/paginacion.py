"""Paginación y ordenamiento en servidor con lista blanca para SQLAlchemy 2."""

from sqlalchemy import desc, func, select
from app.modelos import db

MAX_PAGE_SIZE = 100


def leer_parametros_paginacion(args) -> tuple[int, int, str]:
    try:
        page = max(1, int(args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(args.get("page_size", 20))
    except (TypeError, ValueError):
        page_size = 20
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    ordering = (args.get("ordering") or "").strip()
    return page, page_size, ordering


def paginar_select(
    stmt,
    page: int = 1,
    page_size: int = 20,
    ordering: str = "",
    mapa_orden: dict | None = None,
    orden_default=None,
) -> dict:
    """Ejecuta COUNT + LIMIT/OFFSET seguro con lista blanca de columnas ordenables."""
    total = db.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    criterio_orden = orden_default
    if ordering and mapa_orden:
        es_desc = ordering.startswith("-")
        clave = ordering.lstrip("-")
        columna = mapa_orden.get(clave)
        if columna is not None:
            criterio_orden = desc(columna) if es_desc else columna

    if criterio_orden is not None:
        stmt = stmt.order_by(criterio_orden)

    offset = (page - 1) * page_size
    items = list(db.session.scalars(stmt.offset(offset).limit(page_size)).all())
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
    }
