#!/bin/sh
set -e

: "${AWS_BUCKET:?AWS_BUCKET is required}"

mkdir -p /opt/legal/media

rclone mount "s3:${AWS_BUCKET}" /opt/legal/media \
  --allow-non-empty \
  --vfs-cache-mode full \
  --dir-cache-time 10s \
  --poll-interval 1m \
  --allow-other \
  --umask 000 \
  --daemon

# Wait until mount responds
for i in 1 2 3 4 5; do
  ls /opt/legal/media >/dev/null 2>&1 && break
  sleep 1
done

# 🔥 THIS IS THE IMPORTANT PART
exec "$@"
