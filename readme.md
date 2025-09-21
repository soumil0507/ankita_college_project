````markdown
# CEMS — Comprehensive Employee Management System (Flask)

Cloud-ready Flask app for employee records, attendance (multi-session punches), and performance reviews with RBAC.

---

## Quick Re-Host on a Fresh **EC2 Ubuntu 22.04** (SQLite, Gunicorn, Nginx)

> Security Group: open **22/tcp** (SSH) and **80/tcp** (HTTP).

### 0) SSH in
```bash
ssh -i "<path-to-key>/ankita_college_project.pem" ubuntu@<EC2_PUBLIC_IP>
````

### 1) OS packages & app user

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip nginx
sudo adduser --system --group --home /home/cems cems
sudo mkdir -p /home/cems/app
sudo chown -R cems:cems /home/cems
```

### 2) Pull the code

```bash
sudo -u cems -H bash -lc '
cd /home/cems/app
git clone https://github.com/soumil0507/ankita_college_project.git .
'
# If private, add a deploy key and clone via SSH instead.
```

### 3) Virtualenv & dependencies

```bash
sudo -u cems -H bash -lc '
cd /home/cems/app
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
'
```

### 4) Environment & SQLite (absolute path)

```bash
sudo -u cems -H bash -lc 'mkdir -p /home/cems/app/instance'

sudo tee /etc/cems.env >/dev/null <<'EOF'
FLASK_APP=run.py
FLASK_ENV=production
SQLALCHEMY_DATABASE_URI=sqlite:////home/cems/app/instance/cems.sqlite3
SECRET_KEY=change_me_to_a_long_random_value
WTF_CSRF_SECRET_KEY=change_me_too
# First run helpers (set to 0/remove after initial boot)
RUN_MIGRATIONS=1
RUN_SEED_RBAC=1
EOF

sudo chown cems:cems /etc/cems.env
sudo chmod 600 /etc/cems.env
```

### 5) Initialize DB (migrate & seed)

```bash
sudo -u cems -H bash -lc '
cd /home/cems/app
source venv/bin/activate
set -a; source /etc/cems.env; set +a
flask db upgrade || true
flask seed_rbac || true   # creates base roles/users if command exists
'
```

### 6) Run as a **systemd** service (Gunicorn)

```bash
sudo tee /etc/systemd/system/cems.service >/dev/null <<'EOF'
[Unit]
Description=CEMS Flask (Gunicorn)
After=network.target

[Service]
User=cems
Group=cems
WorkingDirectory=/home/cems/app
EnvironmentFile=/etc/cems.env
ExecStart=/home/cems/app/venv/bin/gunicorn -w 3 -k gthread --threads 4 \
  -b 127.0.0.1:8000 "app:create_app()"
Restart=always
RestartSec=3
TimeoutStartSec=30

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now cems
sudo systemctl status cems --no-pager
```

### 7) Nginx reverse proxy

```bash
sudo tee /etc/nginx/sites-available/cems >/dev/null <<'EOF'
server {
    listen 80;
    server_name _;
    client_max_body_size 10m;

    # Static assets (update path if your static folder differs)
    location /static/ {
        alias /home/cems/app/app/static/;
        access_log off;
        expires 30d;
    }

    location / {
        proxy_pass         http://127.0.0.1:8000;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header   X-Forwarded-Proto $scheme;
        proxy_read_timeout 120;
    }
}
EOF

sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -s /etc/nginx/sites-available/cems /etc/nginx/sites-enabled/cems
sudo nginx -t && sudo systemctl restart nginx
```

### 8) Static file permissions (so Nginx can read CSS/JS)

```bash
sudo chmod o+rx /home /home/cems /home/cems/app /home/cems/app/app /home/cems/app/app/static
sudo find /home/cems/app/app/static -type d -exec chmod 755 {} \;
sudo find /home/cems/app/app/static -type f -exec chmod 644 {} \;
```

Open: `http://<EC2_PUBLIC_IP>/`

---

## Start / Stop / Restart / Status

```bash
# App service (Gunicorn)
sudo systemctl start cems
sudo systemctl stop cems
sudo systemctl restart cems
sudo systemctl status cems --no-pager

# Nginx
sudo systemctl start nginx
sudo systemctl stop nginx
sudo systemctl restart nginx
sudo systemctl status nginx --no-pager
```

---

## Logs

```bash
# Application logs
journalctl -u cems -f

# Nginx logs
sudo tail -f /var/log/nginx/access.log /var/log/nginx/error.log
```

---

## Update / Redeploy (pull latest code)

```bash
sudo -u cems -H bash -lc '
cd /home/cems/app
git pull
source venv/bin/activate
pip install -r requirements.txt
set -a; source /etc/cems.env; set +a
flask db upgrade
'
sudo systemctl restart cems
sudo systemctl reload nginx
```

---

## Local Development (optional)

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

export FLASK_APP=run.py
export FLASK_ENV=development
export SQLALCHEMY_DATABASE_URI=sqlite:///cems.sqlite3
export SECRET_KEY=dev_secret
export WTF_CSRF_SECRET_KEY=dev_csrf

flask db upgrade
flask seed_rbac || true
flask run
```

---

## Quick Health & Static Checks

```bash
# If you added a /health route
curl -i http://127.0.0.1/health

# Verify CSS is served by Nginx
curl -I http://127.0.0.1/static/css/<yourfile>.css
```

---

## Environment Variables

| Variable                  | Purpose                                                                                   |
| ------------------------- | ----------------------------------------------------------------------------------------- |
| `FLASK_APP`               | Entry module (e.g., `run.py`)                                                             |
| `FLASK_ENV`               | `production` or `development`                                                             |
| `SQLALCHEMY_DATABASE_URI` | **Absolute** SQLite path in prod (e.g., `sqlite:////home/cems/app/instance/cems.sqlite3`) |
| `SECRET_KEY`              | Flask session/CSRF secret                                                                 |
| `WTF_CSRF_SECRET_KEY`     | CSRF secret (can reuse `SECRET_KEY`)                                                      |
| `RUN_MIGRATIONS`          | If `1`, run `flask db upgrade` on first boot (optional)                                   |
| `RUN_SEED_RBAC`           | If `1`, seed roles/users on first boot (optional)                                         |

> After the first successful run, set `RUN_SEED_RBAC=0` (or remove it) in `/etc/cems.env`.

---

## Backup / Restore (SQLite)

```bash
# backup
sudo -u cems cp /home/cems/app/instance/cems.sqlite3 /home/cems/app/instance/cems.$(date +%F-%H%M).sqlite3

# restore (example)
sudo -u cems cp /home/cems/app/instance/cems.2025-09-21-1200.sqlite3 /home/cems/app/instance/cems.sqlite3
sudo systemctl restart cems
```

---

## Troubleshooting

* **Blank styling / no CSS**
  Ensure Nginx `alias` points to the real static dir and permissions allow read:
  `/home/cems/app/app/static/` → `curl -I http://127.0.0.1/static/css/<file>.css` should return `200`.

* **DB errors**
  Re-run migrations with the same env used by the service:

  ```bash
  sudo -u cems -H bash -lc 'cd /home/cems/app; source venv/bin/activate; set -a; source /etc/cems.env; set +a; flask db upgrade'
  ```

* **403 on forms**
  Make sure `SECRET_KEY`/`WTF_CSRF_SECRET_KEY` are set and your templates include `{{ csrf_token() }}`.

* **Service won’t start**
  Check logs: `journalctl -u cems -f` and verify `ExecStart` path and Python venv exist.

---

## Optional: HTTPS (custom domain)

```bash
sudo snap install core; sudo snap refresh core
sudo snap install --classic certbot
sudo ln -s /snap/bin/certbot /usr/bin/certbot
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

**Repo:** [https://github.com/soumil0507/ankita\_college\_project](https://github.com/soumil0507/ankita_college_project)
**Default URL (EC2):** `http://<EC2_PUBLIC_IP>/`

```
```
