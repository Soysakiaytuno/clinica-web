interface ModulePlaceholderPageProps {
  titulo: string;
  descripcion: string;
  endpointBase: string;
}

/** Vista base segura (solo texto plano en JSX, cero dangerouslySetInnerHTML) lista para Fase B. */
export function ModulePlaceholderPage({
  titulo,
  descripcion,
  endpointBase,
}: ModulePlaceholderPageProps) {
  return (
    <section className="card">
      <h1>{titulo}</h1>
      <p className="muted">{descripcion}</p>
      <p className="endpoint-tag">Endpoint backend: {endpointBase}</p>
    </section>
  );
}
