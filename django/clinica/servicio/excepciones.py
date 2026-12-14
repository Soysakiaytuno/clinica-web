"""Excepciones de dominio compartidas por la capa servicio/ de Django."""


class ReglaNegocioError(Exception):
    """Violación de una regla de negocio (traducida a HTTP 422)."""


class PermisoDenegadoError(Exception):
    """Violación de autorización o propiedad de recurso (traducida a HTTP 403)."""


class RecursoNoEncontradoError(Exception):
    """Entidad inexistente en el repositorio (traducida a HTTP 404)."""
