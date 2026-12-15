from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import traceback

from app.config import settings, APP_AUTHOR, APP_AUTHOR_SHORT
from app.api.v1 import (
    auth, chat, conversations, products, staff, prompts, models, analytics,
    documents, canned_responses, business_hours, customers, webhooks, uploads,
    org_settings, organizations, contacts, product_sync_config,
    ai_config, schedules, holidays, integrations, order_sync_config, staff_chat,
    admin_chat, channel_connections
)
from app.api.v1.tax_calendar import router as tax_calendar_router
from app.api.v1.superadmin_analytics import router as superadmin_analytics_router
from app.api.v1.faq import router as faq_router
from app.api.v1.global_config import router as global_config_router
from app.api.v1.leave_requests import router as leave_requests_router
from app.api.v1.attendance import router as attendance_router
from app.api.v1.notifications_ws import router as notifications_ws_router
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    import asyncio
    from app.services.sync_scheduler import sync_scheduler, setup_scheduled_syncs

    # Startup
    print("🚀 Starting AI Chatbot Service...")
    try:
        await init_db()
        print("✅ Database initialized")
    except Exception as e:
        print(f"⚠️ Database initialization failed: {e}")
        print("   The application will start but database operations will fail.")

    # Start product sync scheduler
    try:
        sync_scheduler.start()
        await setup_scheduled_syncs()
        print("✅ Product sync scheduler started")
    except Exception as e:
        print(f"⚠️ Product sync scheduler failed to start: {e}")

    # Start auto-assignment background worker
    auto_assign_task = asyncio.create_task(_auto_assign_worker())

    from app.services.product_sync_queue import product_sync_worker_loop

    product_sync_worker_task = asyncio.create_task(product_sync_worker_loop())

    yield

    # Shutdown
    product_sync_worker_task.cancel()
    try:
        await product_sync_worker_task
    except asyncio.CancelledError:
        pass
    auto_assign_task.cancel()
    sync_scheduler.shutdown()
    from app.core.redis import close_redis
    await close_redis()
    print("👋 Shutting down AI Chatbot Service...")


async def _auto_assign_worker():
    """Background worker: check deadline and auto-assign every 30 minutes"""
    import asyncio
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.db.database import AsyncSessionLocal
    from app.services.staff_service import (
        WorkShiftService, DeadlineService, AutoAssignService, get_next_monday
    )
    from app.models.organization import Organization
    from sqlalchemy import select
    
    while True:
        try:
            await asyncio.sleep(1800)  # Check every 30 minutes
            
            tz = ZoneInfo("Asia/Ho_Chi_Minh")
            now = datetime.now(tz)
            
            async with AsyncSessionLocal() as db:
                # Get all organizations
                result = await db.execute(select(Organization))
                orgs = list(result.scalars().all())
                
                for org in orgs:
                    try:
                        shifts = await WorkShiftService.get_shifts_by_org(db, org.id, is_active=True)
                        if not shifts:
                            continue
                        
                        status = DeadlineService.get_deadline_status(shifts)
                        
                        # If deadline has passed, run auto-assignment
                        if not status["is_open"]:
                            next_week = get_next_monday(now.date())
                            result = await AutoAssignService.auto_assign_for_week(
                                db, org.id, next_week
                            )
                            if result["assigned"] > 0:
                                print(f"🤖 Auto-assigned {result['assigned']} staff for org {org.id}")
                    except Exception as e:
                        print(f"⚠️ Auto-assign error for org {org.id}: {e}")
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"⚠️ Auto-assign worker error: {e}")
            await asyncio.sleep(60)


app = FastAPI(
    title=settings.APP_NAME,
    description="H\u1ec7 th\u1ed1ng AI Chatbot t\u00edch h\u1ee3p cho E-commerce v\u1edbi RAG",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
    contact={
        "name": APP_AUTHOR,
        "url": "https://github.com/dthoang",
    },
)

# CORS — merge defaults + tunnel; dedupe. In development still list explicit origins so
# browser + credentials + Cloudflare hostnames work (wildcard * conflicts with credentials).
cors_origins = list(
    dict.fromkeys(
        settings.CORS_ORIGINS
        + [
            "http://localhost:8080",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8080",
            "null",  # file:// (widget.html local)
        ]
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# Global exception handler to ensure CORS headers are sent even on errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions and return proper CORS response"""
    print(f"❌ Unhandled exception: {exc}")
    traceback.print_exc()
    
    # Get origin for CORS
    origin = request.headers.get("origin", "*")
    
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) if settings.DEBUG else "Internal server error"},
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
        },
    )


# HTTPException handler with CORS headers
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions with CORS headers"""
    origin = request.headers.get("origin", "*")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
        },
    )

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(conversations.router, prefix="/api/v1/conversations", tags=["Conversations"])
app.include_router(products.router, prefix="/api/v1/products", tags=["Products"])
app.include_router(staff.router, prefix="/api/v1/staff", tags=["Staff"])
app.include_router(prompts.router, prefix="/api/v1/prompts", tags=["Prompts"])
app.include_router(models.router, prefix="/api/v1/models", tags=["AI Models"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(documents.router, prefix="/api/v1")
app.include_router(canned_responses.router, prefix="/api/v1")
app.include_router(business_hours.router, prefix="/api/v1")
app.include_router(customers.router, prefix="/api/v1")
app.include_router(webhooks.router, prefix="/api/v1")
app.include_router(channel_connections.router, prefix="/api/v1")
app.include_router(uploads.router, prefix="/api/v1/uploads", tags=["Uploads"])
app.include_router(org_settings.router, prefix="/api/v1/settings", tags=["Settings"])
app.include_router(organizations.router, prefix="/api/v1/organizations", tags=["Organizations"])
app.include_router(contacts.router, prefix="/api/v1/contacts", tags=["Contacts"])

app.include_router(product_sync_config.router, prefix="/api/v1/product-sync", tags=["Product Sync"])
app.include_router(ai_config.router, prefix="/api/v1/ai-config", tags=["AI Configuration"])
app.include_router(schedules.router, prefix="/api/v1/schedules", tags=["Staff Schedules"])
app.include_router(holidays.router, prefix="/api/v1/holidays", tags=["Holidays"])
app.include_router(integrations.router, prefix="/api/v1", tags=["Integrations"])
app.include_router(order_sync_config.router, prefix="/api/v1/order-sync", tags=["Order Sync"])
app.include_router(staff_chat.router, prefix="/api/v1/staff-chat", tags=["Staff Chat"])
app.include_router(admin_chat.router, prefix="/api/v1/admin-chat", tags=["Admin Chat"])
app.include_router(tax_calendar_router, prefix="/api/v1", tags=["Tax Calendar"])
app.include_router(superadmin_analytics_router, prefix="/api/v1", tags=["Super Admin Analytics"])
app.include_router(faq_router, prefix="/api/v1", tags=["FAQ Suggestions"])
app.include_router(global_config_router, prefix="/api/v1/admin/global-config", tags=["Global Config"])
app.include_router(leave_requests_router, prefix="/api/v1", tags=["Leave Requests"])
app.include_router(attendance_router, prefix="/api/v1", tags=["Attendance"])
app.include_router(notifications_ws_router, prefix="/api/v1", tags=["Notifications WS"])

_static_dir = Path(__file__).resolve().parent / "static"
if _static_dir.is_dir():
    app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")

if settings.ENABLE_TEST_RUNNER_UI:
    from app.api.v1 import dev_pytest

    app.include_router(
        dev_pytest.router,
        prefix="/api/v1/dev/pytest",
        tags=["Dev pytest"],
    )


@app.middleware("http")
async def add_author_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Powered-By"] = f"{APP_AUTHOR_SHORT} AI Chatbot"
    return response


@app.get("/")
async def root():
    return {
        "message": "AI Chatbot Service API",
        "version": "1.0.0",
        "author": APP_AUTHOR,
        "docs": "/api/docs",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
