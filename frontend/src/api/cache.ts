/** Caché simple en memoria para respuestas GET, limpiada totalmente al cerrar sesión. */

interface EntradaCache {
  valor: unknown;
  expiraEn: number;
}

const cache = new Map<string, EntradaCache>();
const TTL_MS_DEFAULT = 30_000;

export function obtenerDeCache<T>(clave: string): T | null {
  const entrada = cache.get(clave);
  if (!entrada) return null;
  if (Date.now() > entrada.expiraEn) {
    cache.delete(clave);
    return null;
  }
  return entrada.valor as T;
}

export function guardarEnCache(clave: string, valor: unknown, ttlMs = TTL_MS_DEFAULT): void {
  cache.set(clave, { valor, expiraEn: Date.now() + ttlMs });
}

export function invalidarCachePorPrefijo(prefijo: string): void {
  for (const clave of cache.keys()) {
    if (clave.startsWith(prefijo)) {
      cache.delete(clave);
    }
  }
}

export function limpiarTodaLaCache(): void {
  cache.clear();
}
