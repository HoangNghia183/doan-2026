# Environment Setup Guide

Hướng dẫn cấu hình môi trường để chạy AI Chatbot E-commerce Service.

---

## 📋 Yêu Cầu Hệ Thống

### Backend Requirements

- **Python**: 3.11+
- **PostgreSQL**: 14+ (with pgvector extension)
- **Redis**: 7.0+
- **Node.js**: 18+ (optional, for n8n integration)

### Recommended Environment

- **OS**: Linux/macOS/Windows 10+
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 10GB+ free space

---

## 🔧 Cài Đặt Môi Trường

### 1. Clone Repository

```bash
git clone <repository-url>
cd chatbot_integrate_for_ecommerce
```

### 2. Tạo File .env

Copy file mẫu và chỉnh sửa:

```bash
cp .env.example .env
```

### 3. Cấu Hình Environment Variables

Mở file `.env` và điền các giá trị:

---

## 📝 Environment Variables Chi Tiết

### **Core Application Settings**

```bash
# Application
APP_NAME="AI Chatbot E-commerce Service"
ENVIRONMENT=development  # development, staging, production
DEBUG=true               # Set false in production
SECRET_KEY=your-super-secret-key-change-this-in-production-min-32-chars

# Server
HOST=0.0.0.0
PORT=8000
```

**Giải thích**:

- `SECRET_KEY`: Dùng để mã hóa JWT tokens và sessions. Phải >= 32 ký tự, random và bảo mật
- `DEBUG`: Bật chế độ debug (chỉ dùng trong development)

---

### **Database (PostgreSQL + pgvector)**

```bash
# PostgreSQL Connection
DATABASE_URL=postgresql+asyncpg://postgres:yourpassword@localhost:5432/chatbot_db

# Or separate components:
DB_HOST=localhost
DB_PORT=5432
DB_NAME=chatbot_db
DB_USER=postgres
DB_PASSWORD=yourpassword
```

**Giải thích**:

- `DATABASE_URL`: Connection string đầy đủ (ưu tiên dùng)
- PostgreSQL phải có extension `pgvector` để hỗ trợ vector embeddings

**Cài đặt pgvector**:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

---

### **Redis Cache**

```bash
# Redis Connection
REDIS_URL=redis://localhost:6379/0

# Or separate:
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=  # Để trống nếu không có password
```

**Giải thích**:

- Dùng cho caching, session storage, và message queue
- `REDIS_DB`: Database number (0-15)

---

### **AI Provider API Keys**

#### OpenAI (Required for embeddings)

```bash
# OpenAI
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_ORG_ID=org-xxxxxxxxxxxxx  # Optional
OPENAI_MODEL=gpt-4o              # Primary model
OPENAI_MODEL_MINI=gpt-4o-mini    # Cost-effective model
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

**Lấy API key**: https://platform.openai.com/api-keys

#### Google Gemini (Optional)

```bash
# Google Gemini
GOOGLE_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_MODEL=gemini-1.5-pro
GEMINI_MODEL_FLASH=gemini-1.5-flash
```

**Lấy API key**: https://makersuite.google.com/app/apikey

#### DeepSeek (Optional)

```bash
# DeepSeek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

**Lấy API key**: https://platform.deepseek.com/

---

### **Authentication & Security**

```bash
# JWT Settings
JWT_SECRET_KEY=your-jwt-secret-key-min-32-chars-random
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=1440  # 24 hours

# Admin Account (First-time setup)
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=ChangeThisPassword123!
ADMIN_NAME=Admin User
```

**Giải thích**:

- `JWT_SECRET_KEY`: Dùng để sign JWT tokens, phải khác `SECRET_KEY`
- Admin account được tạo tự động khi chạy `seed_data.py`

---

### **CORS Settings**

```bash
# CORS - Allowed Origins (comma-separated)
CORS_ORIGINS=http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000
```

**Giải thích**:

- Danh sách các domain được phép gọi API
- Thêm domain production khi deploy

---

### **File Upload Settings**

```bash
# File Upload
MAX_UPLOAD_SIZE=10485760  # 10MB in bytes
UPLOAD_DIR=uploads
ALLOWED_EXTENSIONS=pdf,docx,txt,md,html
```

**Giải thích**:

- `MAX_UPLOAD_SIZE`: Kích thước file tối đa (bytes)
- `UPLOAD_DIR`: Thư mục lưu file upload (relative to backend/)

---

### **Email Settings (Optional)**

```bash
# Email SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=noreply@example.com
SMTP_TLS=true
```

**Giải thích**:

- Dùng cho email notifications (staff assignment, escalation alerts)
- Gmail: Phải tạo App Password (không dùng password thường)

---

### **WebSocket Settings**

```bash
# WebSocket
WS_HEARTBEAT_INTERVAL=30  # seconds
WS_MAX_CONNECTIONS=1000
```

---

### **Product Sync Settings**

```bash
# External Product API
PRODUCT_API_URL=https://your-ecommerce-api.com/api
PRODUCT_API_KEY=your-api-key
PRODUCT_SYNC_INTERVAL=3600  # seconds (1 hour)
```

**Giải thích**:

- URL API của hệ thống e-commerce bên ngoài
- Sync interval: Tần suất đồng bộ tự động (giây)

---

### **Timezone Settings**

```bash
# Timezone
TIMEZONE=Asia/Ho_Chi_Minh
DATE_FORMAT=%Y-%m-%d
TIME_FORMAT=%H:%M:%S
```

**Giải thích**:

- Dùng cho Business Hours và Auto-Reply
- Danh sách timezone: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones

---

## 🚀 Chạy Ứng Dụng

### Development Mode

#### 1. Cài Đặt Dependencies

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
```

#### 2. Setup Database

```bash
# Chạy migrations
alembic upgrade head

# Seed initial data (admin user, prompt templates)
python seed_data.py
```

#### 3. Khởi Động Server

```bash
# Development với auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or
python -m app.main
```

**Access**:

- API: http://localhost:8000
- Docs: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

---

### Production Mode

#### 1. Setup với Docker Compose

```bash
docker-compose up -d
```

#### 2. Manual Setup

```bash
# Cài dependencies
pip install -r requirements.txt

# Set environment
export ENVIRONMENT=production
export DEBUG=false

# Run migrations
alembic upgrade head

# Start with Gunicorn (recommended)
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log
```

---

## 🐳 Docker Setup

### docker-compose.yml đã có sẵn

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

**Services bao gồm**:

- PostgreSQL (with pgvector)
- Redis
- Backend API
- (Optional) Frontend

---

## 🧪 Testing

### Environment Variables cho Testing

Tạo file `.env.test`:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:test@localhost:5432/chatbot_test
REDIS_URL=redis://localhost:6379/1
ENVIRONMENT=test
DEBUG=true
```

### Chạy Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

---

## 📦 Frontend Setup (Optional)

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local
cp .env.example .env.local

# Development
npm run dev

# Production build
npm run build
```

**Frontend Environment Variables**:

```bash
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
```

---

## 🔐 Security Checklist

### Production Deployment

- [ ] Đổi tất cả secret keys và passwords
- [ ] Set `DEBUG=false`
- [ ] Set `ENVIRONMENT=production`
- [ ] Sử dụng HTTPS
- [ ] Configure firewall (chỉ mở port cần thiết)
- [ ] Enable database backups
- [ ] Setup monitoring (Sentry, DataDog, etc.)
- [ ] Configure rate limiting
- [ ] Review CORS settings
- [ ] Use environment-specific API keys

---

## 🐛 Troubleshooting

### Database Connection Error

```
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) could not connect to server
```

**Giải pháp**:

1. Kiểm tra PostgreSQL đang chạy: `systemctl status postgresql`
2. Kiểm tra connection string trong `.env`
3. Kiểm tra firewall: `sudo ufw allow 5432`

### Redis Connection Error

```
redis.exceptions.ConnectionError: Error connecting to Redis
```

**Giải pháp**:

1. Kiểm tra Redis đang chạy: `redis-cli ping`
2. Kiểm tra REDIS_URL trong `.env`

### OpenAI API Error

```
openai.error.AuthenticationError: Incorrect API key provided
```

**Giải pháp**:

1. Kiểm tra OPENAI_API_KEY
2. Verify key tại: https://platform.openai.com/api-keys
3. Đảm bảo có credits trong account

### pgvector Extension Missing

```
sqlalchemy.exc.ProgrammingError: (psycopg2.errors.UndefinedObject) type "vector" does not exist
```

**Giải pháp**:

```sql
-- Connect to database
psql -U postgres -d chatbot_db

-- Create extension
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## 📞 Support

Nếu gặp vấn đề, tham khảo:

- Documentation: `/docs` folder
- API Docs: http://localhost:8000/api/docs
- GitHub Issues: (your-repo-url)/issues

---

## 📝 Notes

- Tất cả secret keys phải >= 32 ký tự
- Không commit file `.env` vào git
- Sử dụng `.env.example` làm template
- Backup database thường xuyên trong production
- Monitor API usage để tránh vượt quota

---

**Last Updated**: 22/01/2026
