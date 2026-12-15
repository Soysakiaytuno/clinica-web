import { useEffect, useState } from "react";
import { DJANGO_URL, useApiFetch } from "./httpClient";

export interface PacienteOpcion {
  id: string;
  nombre: string;
  documento_identidad: string;
}

export interface PersonalOpcion {
  id: string;
  nombre: string;
  rol: string;
  especialidad: string;
  area: string;
}

export function usePacientesCatalogo(search = "") {
  const { apiFetch } = useApiFetch();
  const [pacientes, setPacientes] = useState<PacienteOpcion[]>([]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    const qs = params.toString();
    void apiFetch<{ items: PacienteOpcion[] }>(
      `${DJANGO_URL}/api/catalogos/pacientes${qs ? `?${qs}` : ""}`,
      { abortKey: "catalogo-pacientes", useCache: !search.trim() }
    )
      .then((res) => setPacientes(res.items))
      .catch(() => {});
  }, [apiFetch, search]);

  return pacientes;
}

export function usePersonalCatalogo(rol?: string) {
  const { apiFetch } = useApiFetch();
  const [personal, setPersonal] = useState<PersonalOpcion[]>([]);

  useEffect(() => {
    const qs = rol ? `?rol=${encodeURIComponent(rol)}` : "";
    void apiFetch<{ items: PersonalOpcion[] }>(
      `${DJANGO_URL}/api/catalogos/personal${qs}`,
      { abortKey: `catalogo-personal-${rol || "all"}`, useCache: true }
    )
      .then((res) => setPersonal(res.items))
      .catch(() => {});
  }, [apiFetch, rol]);

  return personal;
}
