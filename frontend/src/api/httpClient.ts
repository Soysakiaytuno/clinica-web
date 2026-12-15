import { useAuth0 } from "@auth0/auth0-react";
import { useCallback, useRef } from "react";
import {
  guardarEnCache,
  invalidarCachePorPrefijo,
  obtenerDeCache,
} from "./cache";
import type { ApiErrorPayload } from "../types/api";

export const DJANGO_URL = (import.meta.env.VITE_DJANGO_URL || "http://localhost:8000").replace(
  /\/$/,
  ""
);
export const FLASK_URL = (import.meta.env.VITE_FLASK_URL || "http://localhost:5000").replace(
  /\/$/,
  ""
);

export class ApiRequestError extends Error {
  status: number;
  codigo: string;
  detalle: string;

  constructor(status: number, codigo: string, detalle: string) {
    super(detalle);
    this.name = "ApiRequestError";
    this.status = status;
    this.codigo = codigo;
    this.detalle = detalle;
  }
}

export interface ApiFetchOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  /** Si se indica una clave, cancela automáticamente la petición anterior con la misma clave. */
  abortKey?: string;
  /** Activa caché en memoria para GET (desactivado por defecto en mutaciones). */
  useCache?: boolean;
  /** Prefijo de caché a invalidar tras una mutación exitosa (POST/PATCH/PUT/DELETE). */
  invalidatePrefix?: string;
}

/**
 * Hook resiliente para consumir Django (:8000) y Flask (:5000):
 * - Adjunta Authorization: Bearer <access_token> de Auth0
 * - Soporta AbortController (cancelación al filtrar rápido)
 * - Parsea errores de dominio (401, 403, 422) sin reiniciar formularios
 */
export function useApiFetch() {
  const { getAccessTokenSilently } = useAuth0();
  const controladoresRef = useRef<Map<string, AbortController>>(new Map());

  const apiFetch = useCallback(
    async <T>(url: string, options: ApiFetchOptions = {}): Promise<T> => {
      const method = options.method || "GET";

      if (method === "GET" && options.useCache) {
        const hit = obtenerDeCache<T>(url);
        if (hit !== null) return hit;
      }

      let signal = options.signal;
      if (options.abortKey) {
        controladoresRef.current.get(options.abortKey)?.abort();
        const nuevoController = new AbortController();
        controladoresRef.current.set(options.abortKey, nuevoController);
        signal = nuevoController.signal;
      }

      const token = await getAccessTokenSilently({
        authorizationParams: {
          audience: import.meta.env.VITE_AUTH0_AUDIENCE || "https://api.clinica-ordonez.local",
        },
      });

      const headers: Record<string, string> = {
        Authorization: `Bearer ${token}`,
      };
      if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
      }

      const respuesta = await fetch(url, {
        method,
        headers,
        body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
        signal,
      });

      const texto = await respuesta.text();
      let payload: unknown = null;
      if (texto) {
        try {
          payload = JSON.parse(texto);
        } catch {
          payload = { mensaje: texto };
        }
      }

      if (!respuesta.ok) {
        const err = (payload || {}) as ApiErrorPayload;
        const codigo = err.error || `HTTP_${respuesta.status}`;
        const mensaje =
          err.mensaje ||
          err.detail ||
          (respuesta.status === 401
            ? "Sesión expirada o token inválido."
            : respuesta.status === 403
              ? "No tiene permisos para realizar esta acción."
              : respuesta.status === 422
                ? "La operación incumple una regla clínica vigente."
                : "Error al comunicarse con el servidor.");
        throw new ApiRequestError(respuesta.status, codigo, mensaje);
      }

      if (method === "GET" && options.useCache) {
        guardarEnCache(url, payload);
      } else if (method !== "GET" && options.invalidatePrefix) {
        invalidarCachePorPrefijo(options.invalidatePrefix);
      }

      return payload as T;
    },
    [getAccessTokenSilently]
  );

  return { apiFetch };
}
