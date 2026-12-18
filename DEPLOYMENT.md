# IndicSetu Production Deployment

This guide describes the intended deployment topology. It is not an acceptance
record. Use the single-host root Compose stack for an initial staging setup;
the split-host topology requires additional private networking configuration below.

## Required production settings

After copying `.env.example`, set a unique random `JWT_SECRET` of at least 32
characters, a unique `POSTGRES_PASSWORD` of at least 20 characters, verified `PRIVACY_OPERATOR_NAME`, a
monitored `PRIVACY_CONTACT_EMAIL`, explicit HTTPS `ALLOWED_ORIGINS`, and the
public HTTPS `VITE_API_BASE`. Configure model access through runtime `HF_TOKEN`.
The production Compose files enforce `APP_ENV=production`; local development uses
`docker-compose.local.yml`. Never use the example database credentials publicly.

For single-host staging, set `API_HOST=api`, customize the domain in `Caddyfile`,
and run `docker compose up -d --build`. PostgreSQL remains internal to the stack.
A successful build does not establish live inference/payment or release acceptance.

## 1. VPS Preparation

Provision an Ubuntu 24.04 VPS with at least 16GB RAM and 4 vCPU. This will be your **Application VPS**.

Update the system and install prerequisites:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git ufw
```

Configure firewall:
```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 22/tcp
sudo ufw enable
```

## 2. Docker Installation

Install Docker and Docker Compose on both the **Application VPS** and **GPU Host**:
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker
```

## 3. NVIDIA/GPU Preparation

On your **GPU Host**, install the NVIDIA drivers and Container Toolkit:
```bash
# Install NVIDIA Container Toolkit
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
    sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
    sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

## 4. Cloudflare DNS

1. Add a domain you control (for example, `example.com`) to Cloudflare.
2. Create an `A` record for your chosen hostname (for example, `translate.example.com`) pointing to the public IP of your **Application VPS**.
3. Enable the Cloudflare proxy (orange cloud).

*Note: Caddy will handle HTTPs termination. Make sure your SSL/TLS encryption mode in Cloudflare is set to "Full (strict)".*

## 5. Environment Configuration

Clone the repository on **both** machines:
```bash
git clone https://github.com/krishnavmk/indicsetu-translator.git
cd indicsetu-translator
cp .env.example .env
```

Edit `.env` on **both** machines with a secure `JWT_SECRET`.

On the **Application VPS**, set:
- `API_HOST=<Private-IP-of-GPU-Host>`

On the **GPU Host**, set:
- Set `DATABASE_URL` using the configured database user, unique password, and private database host. URL-encode credentials as needed.
- Ensure a private network (VPC/Tailscale) is established between the VPS and GPU Host.

## 6. Docker Deployment

We provide three Docker Compose files for different environments:

1. `docker-compose.local.yml` — Local development (CPU only, no TLS)
2. `docker-compose.yml` — Production Application VPS (Web, Postgres, Caddy)
3. `docker-compose.gpu.yml` — Production GPU Host (API, GPU inference)

### Local Testing (Mac/PC)
```bash
docker compose -f docker-compose.local.yml up -d --build
```

### On Application VPS (split topology)

```bash
docker compose up -d --build caddy web postgres
```

The base stack intentionally does not publish PostgreSQL. Before starting the GPU
host, supply a separate operator-reviewed override that binds port 5432 only to the
application host's private interface, and firewall it to the GPU host. The provided Caddy service forwards `API_HOST` from the Compose environment into
the container; set it to the private GPU host address for this topology.
Do not publish the database on `0.0.0.0`. This split-host override is not supplied
or verified by this repository; validate connectivity and access restrictions in staging.

### On GPU Host
```bash
docker compose -f docker-compose.gpu.yml up -d --build
```
Models download at API startup into the persistent `hf-cache` volume. Set `HF_TOKEN` in the runtime `.env`; builds do not require or embed it. The first startup needs network access, model access approval, and sufficient disk/RAM. Wait for health to report loaded models. Never publish older images built with the previous token-bearing Dockerfile.

## 7. Database Migration

The API relies on PostgreSQL. When the API container spins up on the GPU host, it will automatically connect to the PostgreSQL instance running on the Application VPS. Schema initialization is handled inside `backend_server.py`.

## 8. Health Verification

Wait for the models to finish loading (check logs with `docker compose logs -f api` on a single host or `docker compose -f docker-compose.gpu.yml logs -f api` on the GPU host).

Verify API health:
```bash
curl -i https://translate.example.com/health
```

You should see `"status": "ok"` and `"models_loaded": true`.

## 9. Logs

View application logs:
```bash
# Web/Proxy logs on Application VPS
docker compose logs -f caddy web postgres

# API logs on GPU Host
docker compose -f docker-compose.gpu.yml logs -f api
```
Treat logs as private operational data. Review error paths and retention before sharing logs; no complete log-redaction audit is claimed.

## 10. Backup

### Database Backup
Run the following on your Application VPS:
```bash
docker exec -t indicsetu-postgres-1 pg_dump -U indicsetu indicsetu > backup_$(date +%F).sql
```
Schedule this daily using `cron` and push the backup file to S3 or secure cold storage.

### Docker Volume Backup
Use `rsync` or `tar` to backup the named volumes (in `/var/lib/docker/volumes`).

### Environment Backup
Store your `.env` variables securely in a secret manager (AWS Secrets Manager, Doppler, 1Password). Do not commit `.env` to Git.

## 11. Updating/Redeploying

When a new version is pushed:
```bash
git pull
docker compose build
docker compose up -d
```

## 12. Rollback

To rollback to a previous version, checkout the previous Git commit and redeploy:
```bash
git checkout <commit-hash>
docker compose build
docker compose up -d
```

## Image build modes and license notices

API images default to CPU PyTorch. `docker-compose.gpu.yml` explicitly selects the
CUDA build with `TORCH_BACKEND=cuda`; the supported values are `cpu` and `cuda`.
Only CPU compatibility/inference is verified by the current receipts. Validate GPU
hardware, drivers and model behavior separately before deployment.

Local Compose forces development mode and binds API/web ports to `127.0.0.1`.
Use production Compose with configured credentials for a deployment.

The frontend build generates `THIRD_PARTY_LICENSES.txt` from installed dependency
license files and serves it alongside the project `LICENSE.txt`. Keep both files
with distributed bundles. The API image also includes the Apache-2.0 license.
