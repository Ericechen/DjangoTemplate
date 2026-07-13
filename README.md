# Django Modern Development Template

這是一個專門為了快速、穩健開發新 Web 專案而設計的 Django 生產級 Template。

## 系統架構與整合模組

- **後端核心**：Django 5.2 (搭配 Django REST Framework)
- **資料庫**：PostgreSQL (配置為 Django 關係型資料庫 ORM 儲存)
- **認證與授權**：
  - **Session 認證**：採用 `django-allauth` 支援本地註冊與 GitHub / Google 第三方 OAuth 登入。
  - **Token 認證**：採用 `djangorestframework-simplejwt` 提供無狀態 JWT（JSON Web Token）API 認證。
- **開發與部署工具**：
  - **Docker 容器化**：配置 `Dockerfile` 與 `docker-compose.yml`，一鍵啟動 PostgreSQL 與 Django 開發環境。
  - **API 文件**：整合 `drf-spectacular` 自動生成符合 OpenAPI 3.0 的互動式 Swagger API 文件。
  - **CORS 跨來源共用**：已內建並設定 `django-cors-headers`，完美支援前後端分離開發。
  - **健康檢查與監控**：提供 `/health/` 端點以即時監控資料庫與儲存體狀態。
  - **環境變數安全**：使用 `python-decouple` 嚴格隔離敏感密鑰於 `.env` 中。

---

## 🚀 快速啟動指南 (Docker 一鍵啟動)

本地開發最簡單的啟動方式是使用 Docker：

```bash
# 1. 將環境變數範本複製成 .env 檔案
copy .env.example .env

# 2. 透過 Docker Compose 一鍵建置並啟動所有服務 (包含資料庫遷移)
docker compose up --build
```

啟動後，您可直接訪問：
- **前台首頁**：[http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Swagger API 文件**：[http://127.0.0.1:8000/api/schema/swagger-ui/](http://127.0.0.1:8000/api/schema/swagger-ui/)
- **系統健康檢查**：[http://127.0.0.1:8000/health/](http://127.0.0.1:8000/health/)
- **後台管理系統**：[http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 📦 快速啟動指南 (本機傳統啟動)

如果您偏好在本地實體機運行，推薦使用 Python `uv` 或是傳統的 `pip` 建立虛擬環境：

### 1. 安裝套件
**使用 `uv`：**
```bash
uv venv
.venv\Scripts\activate  # Windows
uv pip install -r requirements.txt
```

**使用傳統 `pip`：**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. 設定本地資料庫與環境變數
確保您本地已開啟 PostgreSQL 服務並手動建立了資料庫，接著將 `.env.example` 複製為 `.env` 並填入對應的資料庫密碼。

### 3. 資料庫遷移與啟動
```bash
cd backend
python manage.py migrate
# 建立測試用種子帳號 (admin/user)
python manage.py seed_db
python manage.py runserver
```

---

## 🔑 核心模組使用範本說明

### 1. 預置測試帳密 (Seed Data)
專案已預置了以下測試帳密（Docker 啟動時會自動建立，本地啟動只需執行 `python manage.py seed_db`）：
- **超級管理員 (Superuser)**：`admin` / `adminpassword123`
- **一般使用者 (User)**：`user` / `userpassword123`

### 2. API 互動文件 (Swagger)
- **UI 端點**：造訪 `/api/v1/schema/swagger-ui/` 即可開啟互動式 API 測試頁面。
- **Redoc 端點**：造訪 `/api/v1/schema/redoc/` 查看三欄式靜態文檔。

### 3. API 註冊端點 (Sign Up)
1. 傳送 **POST** 請求至 `/api/v1/register/`，並在 Body 帶入 JSON 資料：
   ```json
   {
     "username": "new_user",
     "email": "new_user@example.com",
     "password": "password123",
     "bio": "測試用戶簡介"
   }
   ```
2. 系統會自動進行資料校驗與密碼加密，並回傳建立成功的用戶基本資料（密碼不會被回傳）。

### 4. JWT API 驗證測試步驟
1. 傳送 **POST** 請求至 `/api/v1/token/`，並在 Body 帶入 JSON 帳密：
   ```json
   {
     "username": "user",
     "password": "userpassword123"
   }
   ```
2. 回傳將包含 `access` 與 `refresh` token。
3. 傳送 GET 請求至受保護的範例 API `/api/v1/profile/`，並在 **Header** 帶入：
   `Authorization: Bearer <your_access_token>`
4. 即可順利取得使用者的 JSON 設定檔資料。

### 5. 本地開發郵件測試 (Console Email)
- 當在本地開發環境中執行重設密碼信件發送時，郵件內容將會**直接以文字形式輸出至您的終端機控制台 (Console)**。您只需從中複製重設密碼連結並於瀏覽器貼上，即可完整測試密碼重設流程。

### 6. 生產級 Logging (日誌機制)
- 本專案已配置當 `DEBUG=False` 時，系統的 `ERROR` 等級錯誤日誌會自動輸出並滾動記錄在專案根目錄的 `backend/logs/django_error.log` 下，上限 5MB 並保留最近 5 份。

### 7. 本地媒體檔案上傳 (Media Files)
- 專案已配置 `MEDIA_URL = 'media/'` 與 `MEDIA_ROOT = BASE_DIR / 'media'`。
- 當 `DEBUG=True` 時，[urls.py](file:///d:/Dev/Template/backend/mysite/urls.py) 會自動處理媒體檔案的靜態路由，確保本地上傳的用戶頭像等資源能被瀏覽器順利讀取。

### 8. 自動化 GitHub Actions CI
- 本專案在 `.github/workflows/django-ci.yml` 中預置了自動化測試工作流。
- 當程式碼推送 (push) 或合併 (pull request) 至 `master`/`main` 分支時，CI 會自動在 Ubuntu 容器中啟動 PostgreSQL 服務、安裝依賴，並執行 `python backend/manage.py test` 以進行專案測試。

### 9. WebSocket 支援 (Django Channels)
- 本專案已整合 `channels` 與 `daphne` 以支援異步 ASGI。
- 本地啟動開發伺服器（`runserver`）時，Daphne 會自動接管並支援 ASGI 協定。
- 專案在 [asgi.py](file:///d:/Dev/Template/backend/mysite/asgi.py) 中為開發者預置了 `ProtocolTypeRouter` 與 `URLRouter` 路由骨架，日後您只需在 `URLRouter` 內註冊 WebSockets 路由即可啟用即時通訊功能。
- WebSocket 跨連線廣播依賴 Redis 作為 Channel Layer，預設會讀取環境變數 `REDIS_URL`（本機預設值為 `redis://localhost:6379/3`）。

### 10. API 全域分頁 (Global Pagination)
- 本專案已配置全域 `PageNumberPagination`，預設單頁限制 `10` 筆。
- 前端可透過傳送 `?page=2` 換頁，或傳送 `?page_size=20` 來自訂單頁回傳筆數。
