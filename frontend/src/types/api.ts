export type Rol =
  | "ADMIN"
  | "MEDICO"
  | "ENFERMERIA"
  | "LABORATORIO"
  | "FARMACIA"
  | "PACIENTE";

export const ROLES_SISTEMA: Rol[] = [
  "ADMIN",
  "MEDICO",
  "ENFERMERIA",
  "LABORATORIO",
  "FARMACIA",
  "PACIENTE",
];

export interface PerfilUsuario {
  id: string;
  email: string;
  nombre_completo: string;
  rol: Rol;
  activo: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface ApiErrorPayload {
  error?: string;
  mensaje?: string;
  detail?: string;
}
