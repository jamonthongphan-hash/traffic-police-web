#!/usr/bin/env bash
# setup-https.sh — รันครั้งเดียวหลัง DNS library.tfpd.go.th ชี้มา 103.154.95.51 แล้ว
# ขั้นตอน:
#   1. ตรวจว่า DNS ชี้ถูกต้อง
#   2. ออกใบรับรอง Let's Encrypt (HTTP-01 challenge)
#   3. รัน deploy.sh เพื่ออัปเกรด vhost จาก HTTP-only → full HTTPS
set -euo pipefail
cd "$(dirname "$0")/.."

SSH_KEY="$HOME/.ssh/cctv_relay_ed25519"
DEPLOY_PORT=14321
DEPLOY_HOST="debian@103.154.95.51"
SSH="ssh -i $SSH_KEY -o BatchMode=yes -p $DEPLOY_PORT $DEPLOY_HOST"
DOMAIN="library.tfpd.go.th"
SERVER_IP="103.154.95.51"

echo "🔍 ตรวจ DNS..."
RESOLVED=$(dig +short $DOMAIN A 2>/dev/null | head -1 || host -t A $DOMAIN 2>/dev/null | awk '/has address/{print $NF}' | head -1 || true)
if [ "$RESOLVED" = "$SERVER_IP" ]; then
  echo "   ✅ $DOMAIN → $SERVER_IP (ถูกต้อง)"
elif [ -z "$RESOLVED" ]; then
  echo "   ⚠️ DNS ยังไม่ชี้มาเครื่องนี้ (resolve ไม่ได้)"
  echo "   ให้ Infra เพิ่ม: $DOMAIN  A  $SERVER_IP  แล้วรันสคริปต์นี้ใหม่"
  exit 1
else
  echo "   ⚠️ $DOMAIN → $RESOLVED (ไม่ใช่ $SERVER_IP)"
  echo "   ให้ Infra เปลี่ยน DNS มาชี้ $SERVER_IP แล้วรันสคริปต์นี้ใหม่"
  exit 1
fi

echo ""
echo "🔐 ออกใบรับรอง Let's Encrypt..."
$SSH "sudo /opt/reverse-proxy/scripts/issue-certs.sh $DOMAIN"

echo ""
echo "🚀 Deploy + อัปเกรด vhost → HTTPS..."
bash "$(dirname "$0")/deploy.sh"

echo ""
echo "✅ HTTPS พร้อมแล้ว — ตรวจสอบ: https://$DOMAIN/"
