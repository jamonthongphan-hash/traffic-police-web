#!/usr/bin/env bash
# Deploy library.tfpd.go.th → Production server (debian@103.154.95.51)
# ใช้: bash deploy/deploy.sh
# rollback: ไม่มีเวอร์ชัน tag (static site ไม่มี build) — ส่งซ้ำเพื่อ deploy เวอร์ชันปัจจุบัน
set -euo pipefail
cd "$(dirname "$0")/.."

DEPLOY_HOST=${DEPLOY_HOST:-debian@103.154.95.51}
DEPLOY_PORT=${DEPLOY_PORT:-14321}
SSH_KEY="$HOME/.ssh/cctv_relay_ed25519"
REMOTE_DIR="/home/debian/Projects/library"
IMAGE="library-app"
URL="https://library.tfpd.go.th"

CP="$HOME/.ssh/cm-library-%r@%h-%p"
SSH="ssh -i $SSH_KEY -o BatchMode=yes -o ControlMaster=auto -o ControlPath=$CP -o ControlPersist=10m -p $DEPLOY_PORT $DEPLOY_HOST"

echo "🚀 Deploy library.tfpd.go.th → $DEPLOY_HOST"

# 1. Pack + ส่งไฟล์
echo "📦 แพ็กและส่งไฟล์..."
export COPYFILE_DISABLE=1
tar --no-xattrs \
  --exclude='.git' \
  --exclude='node_modules' \
  --exclude='.wrangler' \
  --exclude='.firebase' \
  --exclude='.DS_Store' \
  --exclude='*.backup' \
  --exclude='scratch' \
  --exclude='.env' \
  --exclude='scripts/.env' \
  --exclude='scripts/node_modules' \
  --exclude='appscript-project' \
  -czf - . | $SSH "mkdir -p $REMOTE_DIR && tar -xzf - -C $REMOTE_DIR && find $REMOTE_DIR -name '._*' -delete"

# 2. Build + Start containers
echo "🔨 Build Docker images..."
$SSH "cd $REMOTE_DIR && sudo -n docker build -f deploy/Dockerfile -t $IMAGE:latest . 2>&1 | tail -4"
$SSH "cd $REMOTE_DIR && sudo -n docker build -f deploy/ai-proxy/Dockerfile -t library-ai:latest . 2>&1 | tail -4"

echo "🐳 Start containers..."
$SSH "cd $REMOTE_DIR && sudo -n docker compose -f deploy/docker-compose.yml --env-file .env up -d --remove-orphans 2>&1 | tail -6"

# 3. อัปเดต vhost ของ reverse proxy (สำรองก่อน · nginx -t ไม่ผ่าน = คืนค่าเดิม)
$SSH "V=/opt/reverse-proxy/nginx/vhosts.d/library.tfpd.go.th.conf
N=$REMOTE_DIR/deploy/library.tfpd.go.th.conf
if ! sudo -n cmp -s \"\$N\" \"\$V\" 2>/dev/null; then
  B=/opt/reverse-proxy/backup/library.tfpd.go.th.conf.\$(date +%Y%m%d-%H%M%S)
  sudo -n mkdir -p /opt/reverse-proxy/backup
  sudo -n cp -p \"\$V\" \"\$B\" 2>/dev/null || true
  sudo -n install -m 644 -o root -g root \"\$N\" \"\$V\"
  if sudo -n docker exec reverse-proxy nginx -t 2>/dev/null; then
    sudo -n docker exec reverse-proxy nginx -s reload
    echo 'vhost updated → HTTPS active'
  else
    sudo -n cp -p \"\$B\" \"\$V\" 2>/dev/null; echo 'nginx -t FAILED — วhost ไม่เปลี่ยน (cert ยังไม่มี? รัน setup-https.sh หลัง DNS ชี้มาแล้ว)'
    sudo -n docker exec reverse-proxy nginx -s reload 2>/dev/null || true
  fi
fi"

# 4. ตรวจสถานะ
echo ""
$SSH "sudo -n docker ps --filter name=library-app --format '{{.Names}}\t{{.Status}}'"
echo "✅ Deploy สำเร็จ"
echo "   HTTP:  http://library.tfpd.go.th/ (ถ้า DNS ยังชี้ Cloudflare — เปิดไม่ได้)"
echo "   HTTPS: $URL (หลัง DNS + cert พร้อม)"
echo ""
echo "   ⚠️ ถ้า DNS ยังไม่ชี้มาเครื่องนี้ → ประสาน Infra ให้เปลี่ยน:"
echo "      library.tfpd.go.th  A  103.154.95.51"
echo "   จากนั้นรัน: bash deploy/setup-https.sh"
