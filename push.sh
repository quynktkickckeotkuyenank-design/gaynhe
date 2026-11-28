#!/bin/sh
# Chạy: sh push.sh   — đổi repo ở dòng dưới nếu muốn đẩy sang repo khác
REPO=https://github.com/quynktkickckeotkuyenank-design/gaynhe.git
git init
git add .
git commit -m "NOOPISHOP Flask update" || true
git branch -M main
git remote remove origin 2>/dev/null
git remote add origin "$REPO"
git pull origin main --allow-unrelated-histories --no-rebase --no-edit || true
git push -u origin main
