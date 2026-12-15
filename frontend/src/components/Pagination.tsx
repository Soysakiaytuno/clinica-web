interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (nuevaPagina: number) => void;
}

export function Pagination({ page, pageSize, total, onPageChange }: PaginationProps) {
  const totalPaginas = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="pagination" aria-label="Paginación de resultados">
      <button
        type="button"
        className="btn-secondary"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        Anterior
      </button>
      <span className="pagination__info">
        Página {page} de {totalPaginas} ({total.toLocaleString("es-BO")} registros)
      </span>
      <button
        type="button"
        className="btn-secondary"
        disabled={page >= totalPaginas}
        onClick={() => onPageChange(page + 1)}
      >
        Siguiente
      </button>
    </div>
  );
}
