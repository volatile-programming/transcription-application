# Deployment guide: Google Cloud VM

How to run the app on a Google Compute Engine VM with Docker. Machine size guidance is in [REQUIREMENTS.md](../REQUIREMENTS.md). Settings are described in [installation-guide.md](installation-guide.md#settings).

## 1. Create the VM

In the Google Cloud console, open **Compute Engine > VM instances > Create instance**:

- Machine type: per [REQUIREMENTS.md](../REQUIREMENTS.md).
- Boot disk: Ubuntu LTS or Debian, sized per [REQUIREMENTS.md](../REQUIREMENTS.md).
- Firewall: allow HTTP and HTTPS traffic.

Connect with the **SSH** button.

## 2. Install Docker

Follow Docker's official instructions for your distribution: https://docs.docker.com/engine/install/

## 3. Get the code and configure

```bash
git clone <repository-url> transcription-app
cd transcription-app
cp .env.example .env
nano .env        # set APP_USERNAME and APP_PASSWORD, plus any API keys
```

## 4. Build and run

```bash
docker build -t transcriber .
# for local Argos translation instead:
# docker build -t transcriber --build-arg WITH_ARGOS=true .

docker run -d --name transcriber --restart unless-stopped \
  -p 127.0.0.1:8000:8000 --env-file .env \
  -v "$PWD/data:/app/data" transcriber
```

The container listens only on the VM itself (`127.0.0.1`). The reverse proxy in step 5 makes it public over HTTPS.

Inside the container, `DATA_DIR`, the Whisper model cache (`HF_HOME`) and the Argos packages (`ARGOS_PACKAGES_DIR`) all point into `/app/data`, so everything is kept in `./data` on the VM.

## 5. HTTPS with Caddy

Point your domain's DNS A record to the VM's external IP. Install Caddy (https://caddyserver.com/docs/install) and set `/etc/caddy/Caddyfile` to:

```
your-domain.example {
    reverse_proxy 127.0.0.1:8000
}
```

Then run `sudo systemctl reload caddy`. Caddy obtains and renews the certificate automatically.

## 6. Check

- `curl http://127.0.0.1:8000/health` on the VM returns `{"ok":true,...}`.
- `https://your-domain.example` asks for the login.

## Update

```bash
cd transcription-app
git pull
docker build -t transcriber .
docker rm -f transcriber
# run the same "docker run" command as in step 4
```

## Backup and restore

Everything to keep is in `./data` (database, models, uploads in progress). Stop the container for a consistent copy:

```bash
docker stop transcriber
tar czf ~/transcriber-backup-$(date +%F).tar.gz data
docker start transcriber
```

To restore, stop the container, replace `data/` with the backup contents, and start it again. Copy backups off the VM, for example to a Cloud Storage bucket.

## Logs

```bash
docker logs -f transcriber
```
