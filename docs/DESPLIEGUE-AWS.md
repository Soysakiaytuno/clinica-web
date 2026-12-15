# Guía de Despliegue en Producción (AWS EC2 / AWS Academy) — Clínica Ordoñez

Esta guía reúne el **orden exacto de pasos y comandos** validados en AWS EC2 (Ubuntu 24.04 LTS) para levantar el stack completo (`PostgreSQL` + `Django/Gunicorn` + `Flask/Gunicorn` + `React/Vite` + `NGINX HTTPS`) sin repetir errores de memoria, DNS ni certificados.

---

## 0. Pre-requisitos antes de entrar por SSH

1. **Security Group de la instancia EC2 (Inbound Rules):**
   - `22` (SSH)
   - `80` (HTTP — obligatorio para validación ACME de Certbot y redirección a HTTPS)
   - `443` (HTTPS)
   - **No abrir** `5432`, `8000`, `5000` ni `5173`.
2. **Registros DNS tipo `A` apuntando a la IP pública de la EC2:**
   - `${BASE_DOMAIN}` (ej. `clinica-web.mooo.com` o `clinica-mijael.duckdns.org`)
   - `admin.${BASE_DOMAIN}`
   - `backend.${BASE_DOMAIN}`
   - `${SERVICES_DOMAIN}` (por defecto `servicios.${BASE_DOMAIN}`, o un dominio independiente en DuckDNS como `servicios-clinica-web.duckdns.org`)
   - *(Tip: `duckdns.org` está en la Public Suffix List y resuelve todos los subdominios automáticamente sin compartir límite de Let's Encrypt.)*
3. **Auth0 Dashboard → Applications → [tu SPA] → Settings → Application URIs:**
   - Agregar **con `https://` explícito** en *Allowed Callback URLs*, *Allowed Logout URLs* y *Allowed Web Origins*:
     - `https://${BASE_DOMAIN}`
     - `https://admin.${BASE_DOMAIN}`

---

## 1. Primera instalación en una EC2 recién creada (~5 min)

### Paso 1 · Conectarse por SSH y crear 2 GB de Swap *(¡HACERLO PRIMERO!)*
En instancias `t2.micro`/`t3.micro` (1 GB RAM), crear Swap **antes** de compilar React evita que `tsc -b && vite build` congele la máquina por falta de memoria:

```bash
ssh -i labsuser.pem ubuntu@<IP_EC2>

sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h
```

### Paso 2 · Instalar Docker, Docker Compose, Certbot y Git
```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 certbot git
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
newgrp docker
```

### Paso 3 · Clonar el repositorio y configurar `.env`
```bash
git clone https://github.com/Soysakiaytuno/clinica-web.git
cd clinica-web
cp .env.prod.example .env
```

Genera 4 claves aleatorias seguras (una para `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY`, `FLASK_SECRET_KEY` e `INTERNAL_SERVICE_KEY`):
```bash
for i in 1 2 3 4; do openssl rand -hex 32; done
```

Edita `.env`:
```bash
nano .env
```
Verifica que queden definidos:
```env
BASE_DOMAIN=clinica-web.mooo.com
# Opcional: solo si el subdominio de Flask usa otro dominio (ej. DuckDNS)
SERVICES_DOMAIN=servicios-clinica-web.duckdns.org

POSTGRES_USER=clinica_admin
POSTGRES_PASSWORD=<clave_1>
POSTGRES_DB=clinica_web

DJANGO_SECRET_KEY=<clave_2>
DJANGO_DEBUG=false

FLASK_SECRET_KEY=<clave_3>
FLASK_DEBUG=0

INTERNAL_SERVICE_KEY=<clave_4>

AUTH0_DOMAIN=<tu-tenant>.us.auth0.com
AUTH0_AUDIENCE=https://clinica-web-mijael-api
AUTH0_CLIENT_ID=<tu-client-id-spa>
```

### Paso 4 · Verificar DNS y emitir certificado HTTPS (puerto 80 libre)
Confirma que los **4 dominios** devuelvan tu IP pública de EC2 **antes** de ejecutar Certbot:
```bash
source .env
SERVICES_HOST="${SERVICES_DOMAIN:-servicios.${BASE_DOMAIN}}"

for d in "$BASE_DOMAIN" "admin.$BASE_DOMAIN" "backend.$BASE_DOMAIN" "$SERVICES_HOST"; do
  echo "$d -> $(dig +short $d @8.8.8.8)"
done
```

Confirma que nada ocupe el puerto 80 y emite un solo certificado multi-dominio (poniendo `-d "$BASE_DOMAIN"` primero para que quede en `/etc/letsencrypt/live/${BASE_DOMAIN}/`):
```bash
sudo pkill -f certbot || true
sudo ss -tlnp | grep :80 || echo "Puerto 80 libre"

sudo certbot certonly --standalone \
  -d "$BASE_DOMAIN" \
  -d "admin.$BASE_DOMAIN" \
  -d "backend.$BASE_DOMAIN" \
  -d "$SERVICES_HOST"
```

### Paso 5 · Compilar, levantar contenedores, migrar y poblar los 600,000 registros
Compila primero `frontend` con toda la RAM libre y luego levanta el stack completo:
```bash
docker compose -f docker-compose.prod.yml build frontend
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

Aplica migraciones, siembra los 6 roles base y carga los 600,000 registros realistas:
```bash
docker exec clinica_django python manage.py migrate
docker exec clinica_django python manage.py seed_roles
docker exec clinica_flask alembic upgrade head
docker exec -i clinica_django python - --reset < db/seed_100k.py
```

### Paso 6 · Verificar en vivo y probar respaldo
```bash
curl -i "https://backend.${BASE_DOMAIN}/api/health"
curl -i "https://${SERVICES_HOST}/api/health"

# Probar script de respaldo de PostgreSQL
bash infra/scripts/backup-db.sh
```
Abre en tu navegador `https://${BASE_DOMAIN}` y `https://admin.${BASE_DOMAIN}` y verifica el login con Auth0 y las vistas por rol.

---

## 2. Reactivar tras expirar las 3 horas de AWS Academy (~1 min)

Cuando AWS Academy detiene la instancia (`Stop`), el disco conserva Docker, los 600,000 registros de PostgreSQL, el `/swapfile` y los certificados en `/etc/letsencrypt`.

1. En AWS Academy: **Start Lab** → en EC2 haz clic en **Start Instance**.
2. Copia la nueva **Public IPv4** y actualiza tus registros DNS tipo `A` *(si asociaste una Elastic IP, omite este paso)*.
3. Los contenedores tienen `restart: unless-stopped`, así que arrancan solos. Opcionalmente entra por SSH para confirmar:
   ```bash
   ssh -i labsuser.pem ubuntu@<NUEVA_IP_EC2>
   cd ~/clinica-web
   docker compose -f docker-compose.prod.yml ps
   ```
   **No vuelvas a ejecutar Certbot, migraciones ni el seed** al reiniciar una instancia existente.
