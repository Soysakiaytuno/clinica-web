"""Excepciones de dominio compartidas por la capa servicio/ de Flask."""


class ReglaNegocioError(Exception):
    """Violación de una regla de negocio (traducida a HTTP 422)."""


class PermisoDenegadoError(Exception):
    """Violación de autorización o visibilidad de recurso (traducida a HTTP 403)."""


class RecursoNoEncontradoError(Exception):
    """Entidad inexistente en el repositorio (traducida a HTTP 404)."""
