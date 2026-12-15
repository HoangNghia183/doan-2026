# Quick Commands Reference

## 🚀 Development Workflow

### Setup (First Time)

```powershell
# Automated setup
cd backend
.\setup.ps1

# Manual setup
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### Daily Development

```powershell
# 1. Activate environment
cd backend
.\venv\Scripts\activate

# 2. Start backend
uvicorn app.main:app --reload

# 3. Access
# API: http://localhost:8000
# Docs: http://localhost:8000/api/docs
```

---

## 📊 Database Commands

### Migrations

```powershell
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# View history
alembic history

# Reset to base
alembic downgrade base
```

### Database Management

```powershell
# Connect to DB
psql -U postgres -d chatbot_db

# Common SQL commands
\dt              # List tables
\d table_name    # Describe table
\dx              # List extensions
\q               # Quit

# Backup
pg_dump -U postgres chatbot_db > backup.sql

# Restore
psql -U postgres chatbot_db < backup.sql

# Drop & recreate
dropdb -U postgres chatbot_db
createdb -U postgres chatbot_db
alembic upgrade head
```

### Seed Data

```powershell
python seed_data.py   # Create admin user & default data
```

---

## 🧪 Testing

```powershell
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/test_auth.py

# Verbose output
pytest -v

# Stop on first failure
pytest -x
```

---

## 🐳 Docker Commands

### Development

```powershell
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build

# View running containers
docker ps
```

### Individual Services

```powershell
# Backend only
docker-compose up -d backend

# Database only
docker-compose up -d db

# Execute command in container
docker-compose exec backend bash
docker-compose exec db psql -U postgres
```

---

## 📦 Package Management

```powershell
# Install new package
pip install package-name

# Add to requirements
pip freeze > requirements.txt

# Update all packages
pip list --outdated
pip install --upgrade package-name

# Uninstall package
pip uninstall package-name
```

---

## 🔐 Security & Keys

```powershell
# Generate secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Test login
curl -X POST http://localhost:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"admin@example.com\",\"password\":\"YourPassword\"}'

# Get current user (with token)
curl http://localhost:8000/api/v1/auth/me `
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 📝 Logging & Debugging

```powershell
# View application logs
Get-Content logs\app.log -Tail 50 -Wait

# Clear logs
Remove-Item logs\*.log

# Debug mode
$env:DEBUG = "true"
uvicorn app.main:app --reload --log-level debug
```

---

## 🧹 Cleanup

```powershell
# Clear Python cache
Get-ChildItem -Recurse -Include __pycache__,*.pyc | Remove-Item -Recurse -Force

# Clear pip cache
pip cache purge

# Remove venv
Remove-Item -Recurse -Force venv

# Clear Docker volumes
docker-compose down -v
```

---

## 🔍 Useful Checks

```powershell
# Check Python version
python --version

# Check pip version
pip --version

# Check installed packages
pip list

# Check specific package
pip show package-name

# Check database connection
psql -U postgres -c "SELECT version();"

# Check Redis connection
redis-cli ping

# Check port usage
netstat -ano | findstr :8000

# Check running processes
Get-Process python
```

---

## 🌐 API Testing

```powershell
# Health check
curl http://localhost:8000/health

# Create knowledge base
curl -X POST http://localhost:8000/api/v1/knowledge-base `
  -H "Authorization: Bearer TOKEN" `
  -H "Content-Type: application/json" `
  -d '{\"name\":\"Test KB\",\"type\":\"FAQ\"}'

# List conversations
curl http://localhost:8000/api/v1/conversations `
  -H "Authorization: Bearer TOKEN"

# Send message
curl -X POST http://localhost:8000/api/v1/chat `
  -H "Authorization: Bearer TOKEN" `
  -H "Content-Type: application/json" `
  -d '{\"message\":\"Hello\"}'
```

---

## 🚦 Service Status

```powershell
# PostgreSQL
Get-Service postgresql*

# Redis (if installed as service)
Get-Service redis

# Start service
Start-Service service-name

# Stop service
Stop-Service service-name
```

---

## 📊 Performance

```powershell
# Monitor CPU/Memory
Get-Process python | Select-Object CPU,PM

# Database connections
psql -U postgres -c "SELECT count(*) FROM pg_stat_activity;"

# Redis memory
redis-cli INFO memory
```

---

**Tips**:

- Copy `.env.example` → `.env` trước khi chạy
- Activate venv trước khi chạy commands
- Dùng `--help` để xem options: `uvicorn --help`
- Check logs khi có lỗi

**Last Updated**: 22/01/2026
