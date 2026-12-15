# Common Setup Issues and Solutions

## 🐛 Lỗi Thường Gặp

### 1. Lỗi: "pip is not recognized"

**Nguyên nhân**: Virtual environment chưa được activate

**Giải pháp**:

```powershell
# Activate venv
.\venv\Scripts\activate

# Kiểm tra
where python
# Should show: ...\venv\Scripts\python.exe
```

**Alternative**: Dùng script setup:

```powershell
.\setup.ps1
```

---

### 2. Lỗi: Dependency Conflict (pytest/pytest-asyncio)

**Lỗi hiển thị**:

```
ERROR: Cannot install pytest==8.0.0 and pytest-asyncio==0.23.4
because these package versions have conflicting dependencies
```

**Giải pháp**: ✅ **ĐÃ FIX** - requirements.txt đã được cập nhật

Nếu vẫn gặp lỗi:

```powershell
pip install pytest==7.4.4 pytest-asyncio==0.21.1
```

---

### 3. Lỗi: ModuleNotFoundError

**Nguyên nhân**: Dependencies chưa được cài đặt

**Giải pháp**:

```powershell
# Activate venv
.\venv\Scripts\activate

# Cài dependencies
pip install -r requirements.txt
```

---

### 4. Lỗi: Database Connection

**Lỗi**:

```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Giải pháp**:

1. Kiểm tra PostgreSQL đang chạy:

```powershell
# Windows
Get-Service postgresql*

# Nếu không chạy, start service
Start-Service postgresql-x64-14  # Adjust version
```

2. Kiểm tra connection string trong `.env`:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/chatbot_db
```

3. Test kết nối:

```powershell
psql -U postgres -d chatbot_db
```

---

### 5. Lỗi: pgvector Extension Missing

**Lỗi**:

```
type "vector" does not exist
```

**Giải pháp**:

```sql
-- Connect to database
psql -U postgres -d chatbot_db

-- Create extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify
\dx
```

**Install pgvector** (nếu chưa có):

- Windows: https://github.com/pgvector/pgvector#windows
- Linux: `apt-get install postgresql-14-pgvector`
- macOS: `brew install pgvector`

---

### 6. Lỗi: Redis Connection

**Lỗi**:

```
redis.exceptions.ConnectionError
```

**Giải pháp**:

```powershell
# Install Redis (Windows)
# Download from: https://github.com/tporadowski/redis/releases

# Or use Docker
docker run -d -p 6379:6379 redis:7-alpine

# Test connection
redis-cli ping
# Should return: PONG
```

---

### 7. Lỗi: OpenAI API Authentication

**Lỗi**:

```
openai.error.AuthenticationError: Incorrect API key
```

**Giải pháp**:

1. Lấy API key mới: https://platform.openai.com/api-keys
2. Cập nhật `.env`:

```bash
OPENAI_API_KEY=sk-proj-your-actual-key-here
```

3. Kiểm tra có credits trong account

---

### 8. Lỗi: Alembic Migration Failed

**Lỗi**:

```
alembic.util.exc.CommandError: Can't locate revision identified by 'xxx'
```

**Giải pháp**:

```powershell
# Reset migrations
alembic downgrade base

# Run migrations again
alembic upgrade head

# Nếu vẫn lỗi, drop database và tạo lại
dropdb -U postgres chatbot_db
createdb -U postgres chatbot_db
alembic upgrade head
```

---

### 9. Lỗi: Port Already in Use

**Lỗi**:

```
Error: [Errno 10048] Only one usage of each socket address is normally permitted
```

**Giải pháp**:

```powershell
# Tìm process đang dùng port 8000
netstat -ano | findstr :8000

# Kill process (replace PID)
taskkill /PID 12345 /F

# Hoặc dùng port khác
uvicorn app.main:app --port 8001
```

---

### 10. Lỗi: Import Error (app.main not found)

**Nguyên nhân**: Chạy từ wrong directory

**Giải pháp**:

```powershell
# Phải chạy từ backend directory
cd d:\chatbot_integrate_for_ecommerce\backend

# Then run
uvicorn app.main:app --reload
```

---

## 🔧 Quick Fixes

### Reinstall Everything

```powershell
# Remove venv
Remove-Item -Recurse -Force venv

# Recreate
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Clear Cache

```powershell
# Clear pip cache
pip cache purge

# Clear Python cache
Get-ChildItem -Path . -Include __pycache__ -Recurse -Force | Remove-Item -Recurse -Force
```

### Generate Secret Keys

```powershell
# Use Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Or PowerShell
$bytes = New-Object byte[] 32
(New-Object Random).NextBytes($bytes)
[Convert]::ToBase64String($bytes)
```

---

## 📞 Need More Help?

1. Check logs:

```powershell
# Application logs
Get-Content logs\app.log -Tail 50

# PostgreSQL logs
# Usually in: C:\Program Files\PostgreSQL\14\data\log\
```

2. Enable debug mode in `.env`:

```bash
DEBUG=true
ENVIRONMENT=development
```

3. Check documentation:

- [ENVIRONMENT_SETUP.md](./ENVIRONMENT_SETUP.md)
- [QUICK_START.md](./QUICK_START.md)
- API Docs: http://localhost:8000/api/docs

---

**Last Updated**: 22/01/2026
