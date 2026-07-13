#!/bin/bash

# 確保腳本若遇到錯誤立即停止執行
set -e

echo "=========================================="
# 1. 檢查並載入環境變數
if [ ! -f .env ]; then
    echo "⚠️ 找不到 .env 檔案，正在從 .env.example 複製..."
    cp .env.example .env
    echo "✅ 已複製 .env，請記得修改裡面的敏感設定。"
else
    echo "✅ 找到 .env 檔案。"
fi

echo "=========================================="
# 2. 建置並啟動 Docker 容器
echo "🚀 正在啟動 Docker 容器..."
docker compose up -d --build

echo "=========================================="
# 3. 等待 PostgreSQL 資料庫啟動就緒 (以避免連線失敗)
echo "⏳ 等待資料庫啟動就緒..."
until docker compose exec -T db pg_isready -U admin -d Repairs > /dev/null 2>&1; do
  echo -n "."
  sleep 1
done
echo -e "\n✅ PostgreSQL 已就緒！"

echo "=========================================="
# 4. 執行 Django 相關初始指令
echo "📦 正在執行資料庫遷移 (Migrate)..."
docker compose exec -T web python manage.py migrate

echo "📦 正在編譯 Sass 樣式 (Compilescss)..."
docker compose exec -T web python manage.py compilescss

echo "📦 正在收集靜態檔案 (Collectstatic)..."
docker compose exec -T web python manage.py collectstatic --noinput

echo "📦 正在調整靜態檔案權限以利 Nginx 讀取..."
docker compose exec -T web chmod -R 755 /app/backend/staticfiles || true

echo "📦 正在建立測試用種子資料 (Seed Database)..."
docker compose exec -T web python populate_dummy.py || echo "⚠️ 建立測試資料執行失敗，跳過此步。"

echo "=========================================="
echo "🎉 部署完成！"
echo "👉 您現在可以透過瀏覽器訪問：https://repair.yctpro.com.tw"
echo "=========================================="
