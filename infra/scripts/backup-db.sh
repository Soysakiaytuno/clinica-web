#!/usr/bin/env bash
set -euo pipefail

# Respaldo comprimido de PostgreSQL (esquemas clinica y operaciones)
BACKUP_DIR="${1:-./backups}"
mkdir -p "$BACKUP_DIR"

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
ARCHIVO="${BACKUP_DIR}/clinica_web_${TIMESTAMP}.sql.gz"

docker exec clinica_postgres pg_dump \
  -U "${POSTGRES_USER:-clinica_admin}" \
  -d "${POSTGRES_DB:-clinica_web}" \
  --clean --if-exists | gzip > "$ARCHIVO"

echo "Respaldo generado: $ARCHIVO"
echo "Para verificar restauración en una BD de prueba:"
echo "  gunzip -c $ARCHIVO | docker exec -i clinica_postgres psql -U ${POSTGRES_USER:-clinica_admin} -d clinica_web_test"
