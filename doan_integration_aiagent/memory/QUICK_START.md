# Quick Start Guide

Hướng dẫn nhanh để chạy AI Chatbot E-commerce Service.

---

## ⚡ Quick Setup (5 phút)

### 1. Prerequisites

Đảm bảo đã cài đặt:

- Python 3.11+
- PostgreSQL 14+ with pgvector
- Redis 7.0+

### 2. Clone & Setup

```bash
# Clone project
git clone <repo-url>
cd chatbot_integrate_for_ecommerce

# Create .env file
cp .env.example .env
```

### 3. Configure Environment

Mở `.env` và **BẮT BUỘC** phải đổi:

```bash
# Bắt buộc
OPENAI_API_KEY=sk-your-actual-key-here
SECRET_KEY=generate-a-random-32-char-string
JWT_SECRET_KEY=another-random-32-char-string
ENCRYPTION_KEY=yet-another-random-32-chars

# Tùy chỉnh nếu cần
DATABASE_URL=postgresql+asyncpg://your-db-config
ADMIN_EMAIL=your-admin@email.com
ADMIN_PASSWORD=YourSecurePassword123!
```

💡 **Tạo random key**:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 4. Start với Docker (Recommended)

```bash
docker-compose up -d
```

✅ Done! API sẽ chạy tại http://localhost:8000

### 5. Manual Setup

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Database
alembic upgrade head
python seed_data.py

# Run server
uvicorn app.main:app --reload
```

---

## 🧪 Kiểm Tra

```bash
# Health check
curl http://localhost:8000/health

# API docs
open http://localhost:8000/api/docs

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "YourPassword"
  }'
```

---

## 📚 Tài Liệu Chi Tiết

- **[views/README.md](./views/README.md)** - Hướng dẫn từng trang (mục đích và chức năng từng màn hình)
- **[ENVIRONMENT_SETUP.md](./ENVIRONMENT_SETUP.md)** - Hướng dẫn đầy đủ về environment variables
- **[phase10-13-advanced-features.md](./phase10-13-advanced-features.md)** - Tài liệu các tính năng nâng cao
- **[phase14-n8n-nodes.md](./phase14-n8n-nodes.md)** - Tích hợp n8n workflow

---

## 🐛 Troubleshooting Nhanh

**Database connection error?**

```bash
# Kiểm tra PostgreSQL đang chạy
systemctl status postgresql
# hoặc
pg_isready
```

**Redis error?**

```bash
# Kiểm tra Redis
redis-cli ping
# Response: PONG
```

**OpenAI API error?**

- Kiểm tra API key tại: https://platform.openai.com/api-keys
- Đảm bảo có credits trong account

**pgvector missing?**

```sql
-- Connect to database
psql -U postgres -d chatbot_db
-- Create extension
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## 📞 Need Help?

Xem chi tiết tại [ENVIRONMENT_SETUP.md](./ENVIRONMENT_SETUP.md) hoặc mở issue.
