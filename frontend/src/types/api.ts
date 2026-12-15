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

export interface UsuarioAdminItem {
  id: string;
  auth0_sub: string;
  email: string;
  nombre_completo: string;
  rol: Rol;
  activo: boolean;
  creado_en: string;
}

export interface EventoAuditoriaItem {
  id: string;
  usuario_id: string | null;
  usuario_email: string | null;
  entidad: string;
  entidad_id: string | null;
  accion: string;
  motivo: string;
  detalle_json: Record<string, unknown>;
  creado_en: string;
}

export interface MetricasAdminResponse {
  totales: {
    usuarios: number;
    pacientes: number;
    personal: number;
    citas_consultas: number;
    recetas_ordenes: number;
    auditoria_eventos: number;
    ausencias_pendientes: number;
  };
  citas_por_estado: Record<string, number>;
  ordenes_por_tipo: Record<string, number>;
}

export interface CitaItem {
  id: string;
  paciente_id: string;
  paciente_nombre: string;
  medico_id: string;
  medico_nombre: string;
  consulta_origen_id: string | null;
  tipo: string;
  estado: string;
  fecha_hora_programada: string;
  fecha_hora_atencion: string | null;
  motivo_consulta: string;
  diagnostico: string;
  observaciones: string;
}

export interface OrdenItem {
  id: string;
  consulta_id: string;
  paciente_id: string;
  paciente_nombre: string;
  medico_id: string;
  medico_nombre: string;
  tipo: string;
  es_controlado: boolean;
  firmada: boolean;
  estado: string;
  descripcion: string;
  indicaciones: string;
  fecha_emision: string;
  fecha_vencimiento: string | null;
}

export interface ResumenPacienteResponse {
  paciente: {
    id: string;
    nombres: string;
    apellidos: string;
    documento_identidad: string | null;
    grupo_sanguineo: string;
    alergias: string;
  };
  citas_recientes: CitaItem[];
  total_citas: number;
  ordenes_recientes: OrdenItem[];
  total_ordenes: number;
}

export interface MuestraLabItem {
  id: string;
  orden_id: string;
  paciente_id: string | null;
  tipo_muestra: string;
  es_emergencia: boolean;
  es_prueba_sensible: boolean;
  condiciones_cumplidas: boolean;
  estado: string;
  resultado: string;
  confirmado_por_medico_id: string | null;
  recibida_en: string;
}

export interface AusenciaItem {
  id: string;
  personal_id: string;
  personal_nombre: string;
  suplente_id: string | null;
  suplente_nombre: string | null;
  fecha_inicio: string;
  fecha_fin: string;
  motivo: string;
  estado: string;
  solicitado_en: string;
}

export interface LoteFarmaciaItem {
  id: string;
  codigo_lote: string;
  medicamento_nombre: string;
  es_controlado: boolean;
  es_venta_libre: boolean;
  stock_actual: number;
  precio_unitario: string;
  fecha_vencimiento: string;
  estado: string;
}

export interface DispensacionItem {
  id: string;
  orden_id: string | null;
  paciente_id: string | null;
  lote_id: string;
  cantidad: number;
  precio_base: string;
  porcentaje_ajuste: string;
  precio_final: string;
  estado: string;
  observaciones: string;
  dispensado_en: string;
}

export interface ProcedimientoEnfermeriaItem {
  id: string;
  orden_id: string | null;
  paciente_id: string;
  enfermero_id: string | null;
  tipo_procedimiento: string;
  prioridad_triaje: string | null;
  signos_vitales_json: Record<string, unknown> | null;
  observaciones: string;
  estado: string;
  realizado_en: string;
}
