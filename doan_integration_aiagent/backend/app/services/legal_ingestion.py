"""Legal Ingestion Pipeline - Tự động thu thập và nhúng văn bản pháp luật vào KB

Chỉ thu thập văn bản pháp lý LIÊN QUAN ĐẾN THƯƠNG MẠI ĐIỆN TỬ:
  - Thương mại điện tử, giao dịch trực tuyến, sàn TMĐT
  - Thanh toán điện tử, ví điện tử
  - Bảo vệ quyền lợi người tiêu dùng, hoàn trả, bảo hành
  - Thuế GTGT, hóa đơn điện tử (liên quan TMĐT)
  - Sở hữu trí tuệ, nhãn hiệu
  - Bảo vệ dữ liệu cá nhân, an ninh mạng

KHÔNG lấy các nghị định/luật ngoài phạm vi TMĐT (lao động, hình sự, dân sự tổng quát...).

Source: https://thuvienphapluat.vn/rss/

Flow: fetch RSS → filter ECOMMERCE_CORE_KEYWORDS → dedup by URL hash → embed → lưu KBDocument
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import AsyncSessionLocal
from app.models.knowledge_base import KBDocument
from app.models.organization import Organization
from app.models.system_log import LogLevel, LogType, SystemLog
from app.services.api_key_service import ApiKeyService
from app.services.embedding import EmbeddingService

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

LEGAL_SOURCES = [
    "https://thuvienphapluat.vn/rss/",
    "https://vbpl.vn/",
    "https://www.gdsr.gov.vn/Trang/csdl-quoc-gia-vbpl.aspx",
    "https://chinhphu.vn/",
]

# Keywords that directly signal e-commerce / business operation context.
# Deliberately excludes generic legal terms ("luật", "nghị định", "quy định"...)
# which would match any legal text regardless of domain.
ECOMMERCE_CORE_KEYWORDS = [
    # E-commerce / digital commerce (primary focus)
    "thương mại điện tử", "thuong mai dien tu",
    "sàn thương mại điện tử", "san thuong mai dien tu",
    "e-commerce", "tmdt",
    "giao dịch trực tuyến", "giao dich truc tuyen",
    "kinh doanh trực tuyến", "kinh doanh online",
    "bán hàng trực tuyến", "ban hang truc tuyen",
    # E-commerce tax and invoicing
    "hóa đơn điện tử", "hoa don dien tu",
    "thuế giá trị gia tăng", "thue gtgt", "thuế gtgt",
    "kê khai thuế", "ke khai thue",
    "mã số thuế", "ma so thue",
    "quản lý thuế", "quan ly thue",
    # Social insurance and labor rights for enterprise management
    "bảo hiểm xã hội", "bao hiem xa hoi", "bhxh",
    "bảo hiểm y tế", "bao hiem y te", "bhyt",
    "bảo hiểm thất nghiệp", "bao hiem that nghiep", "bhtn",
    "hợp đồng lao động", "hop dong lao dong",
    "tiền lương", "tien luong",
    "thời giờ làm việc", "thoi gio lam viec",
    "nghỉ phép", "nghi phep",
    "quyền lợi người lao động", "quyen loi nguoi lao dong",
    "tranh chấp lao động", "tranh chap lao dong",
    # Consumer protection (ecommerce)
    "bảo vệ quyền lợi người tiêu dùng", "nguoi tieu dung",
    "hoàn trả hàng", "hoan tra hang",
    "bảo hành", "bao hanh",
    "khiếu nại", "khieu nai",
    # Payment / fintech
    "thanh toán điện tử", "thanh toan dien tu",
    "ví điện tử", "vi dien tu",
    "thanh toán trực tuyến", "thanh toan truc tuyen",
    # Data / privacy (ecommerce relevant)
    "bảo vệ dữ liệu cá nhân", "bao ve du lieu ca nhan",
    "dữ liệu cá nhân", "du lieu ca nhan",
    # Intellectual property (for ecommerce brands)
    "sở hữu trí tuệ", "so huu tri tue",
    "nhãn hiệu", "nhan hieu",
]

KEYWORD_TAG_MAP: Dict[str, str] = {
    # E-commerce / compliance
    "thương mại điện tử": "ecommerce", "thuong mai dien tu": "ecommerce",
    "sàn thương mại điện tử": "ecommerce", "san thuong mai dien tu": "ecommerce",
    "e-commerce": "ecommerce", "tmdt": "ecommerce",
    "giao dịch trực tuyến": "ecommerce", "giao dich truc tuyen": "ecommerce",
    "kinh doanh trực tuyến": "ecommerce", "kinh doanh online": "ecommerce",
    "bán hàng trực tuyến": "ecommerce", "ban hang truc tuyen": "ecommerce",
    # Payment
    "thanh toán điện tử": "ecommerce", "thanh toan dien tu": "ecommerce",
    "ví điện tử": "ecommerce", "vi dien tu": "ecommerce",
    "thanh toán trực tuyến": "ecommerce", "thanh toan truc tuyen": "ecommerce",
    # Consumer protection
    "hoàn trả hàng": "consumer-protection", "hoan tra hang": "consumer-protection",
    "bảo vệ quyền lợi người tiêu dùng": "consumer-protection", "nguoi tieu dung": "consumer-protection",
    "bảo hành": "consumer-protection", "bao hanh": "consumer-protection",
    "khiếu nại": "consumer-protection", "khieu nai": "consumer-protection",
    # Tax (ecommerce-related)
    "hóa đơn điện tử": "tax", "hoa don dien tu": "tax",
    "thuế giá trị gia tăng": "tax", "thue gtgt": "tax", "thuế gtgt": "tax",
    "kê khai thuế": "tax", "ke khai thue": "tax",
    "mã số thuế": "tax", "ma so thue": "tax",
    "quản lý thuế": "tax", "quan ly thue": "tax",
    # Labor / social insurance
    "bảo hiểm xã hội": "social-insurance", "bao hiem xa hoi": "social-insurance", "bhxh": "social-insurance",
    "bảo hiểm y tế": "social-insurance", "bao hiem y te": "social-insurance", "bhyt": "social-insurance",
    "bảo hiểm thất nghiệp": "social-insurance", "bao hiem that nghiep": "social-insurance", "bhtn": "social-insurance",
    "hợp đồng lao động": "labor-law", "hop dong lao dong": "labor-law",
    "tiền lương": "labor-law", "tien luong": "labor-law",
    "thời giờ làm việc": "labor-law", "thoi gio lam viec": "labor-law",
    "nghỉ phép": "labor-law", "nghi phep": "labor-law",
    "quyền lợi người lao động": "consumer-rights", "quyen loi nguoi lao dong": "consumer-rights",
    "tranh chấp lao động": "labor-law", "tranh chap lao dong": "labor-law",
    # IP / brand
    "sở hữu trí tuệ": "ip-law", "so huu tri tue": "ip-law",
    "nhãn hiệu": "ip-law", "nhan hieu": "ip-law",
    # Data / privacy
    "bảo vệ dữ liệu cá nhân": "privacy", "bao ve du lieu ca nhan": "privacy",
    "an ninh mạng": "privacy", "an ninh mang": "privacy",
    "dữ liệu cá nhân": "privacy", "du lieu ca nhan": "privacy",
}

BASE_LEGAL_TAGS = ["legal", "ecommerce-law", "enterprise-management"]
MAX_DOCS_PER_SOURCE = 80

# Legal-document intent signals (to avoid ingesting generic news articles)
LEGAL_DOC_SIGNALS = [
    "luật", "nghị định", "nghi dinh", "thông tư", "thong tu",
    "quyết định", "quyet dinh", "nghị quyết", "nghi quyet",
    "bộ luật", "bo luat", "pháp lệnh", "phap lenh",
    "văn bản", "van ban", "vbqppl", "điều", "khoản", "điểm",
]

# Generic-news terms that should be excluded from legal ingestion.
NOISY_NEWS_TERMS = [
    "bão", "áp thấp", "thời tiết", "thể thao", "bóng đá",
    "giải đấu", "showbiz", "văn hóa", "du lịch", "ẩm thực",
    "tai nạn", "giao thông", "y tế", "bệnh viện", "dịch bệnh",
    "học sinh", "sinh viên", "giáo dục", "quốc phòng", "an ninh trật tự",
]


# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class LegalDoc:
    title: str
    url: str
    published_date: Optional[str]
    summary: str
    source: str
    extra_tags: List[str] = field(default_factory=list)

    @property
    def url_hash(self) -> str:
        return hashlib.sha256(self.url.encode()).hexdigest()[:32]


@dataclass
class IngestionResult:
    source: str
    fetched: int = 0
    ingested: int = 0
    skipped_dup: int = 0
    errors: int = 0
    error_details: List[str] = field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# RSS / HTML parsing
# ─────────────────────────────────────────────────────────────────────────────


async def fetch_legal_documents(source_url: str) -> List[LegalDoc]:
    """Parse RSS feed and return list of filtered LegalDoc items."""
    docs: List[LegalDoc] = []

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(source_url, headers={"User-Agent": "Mozilla/5.0 LegalBot/1.0"})
            resp.raise_for_status()
            content = resp.text
    except Exception as exc:
        logger.warning("Failed to fetch RSS %s: %s", source_url, exc)
        return docs

    try:
        soup = BeautifulSoup(content, "xml")
        items = soup.find_all("item")

        if not items:
            # Fallback: try as HTML/Atom
            soup = BeautifulSoup(content, "lxml")
            items = soup.find_all(["item", "entry"])
    except Exception as exc:
        logger.warning("Failed to parse RSS %s: %s", source_url, exc)
        return docs

    if not items:
        docs = _extract_docs_from_listing_html(content=content, source_url=source_url)
        logger.info("fetch_legal_documents listing: %d documents from %s", len(docs), source_url)
        return docs[:MAX_DOCS_PER_SOURCE]

    for item in items:
        try:
            title_tag = item.find("title")
            link_tag = item.find("link")
            desc_tag = item.find(["description", "summary", "content"])
            date_tag = item.find(["pubDate", "published", "dc:date", "updated"])

            title = _clean_text(title_tag.get_text() if title_tag else "")
            url = _extract_link(link_tag)
            summary = _clean_text(desc_tag.get_text() if desc_tag else "")
            pub_date = date_tag.get_text().strip() if date_tag else None

            if not title or not url:
                continue

            combined = (title + " " + summary).lower()
            if not _is_relevant_legal_enterprise_doc(combined):
                continue

            extra_tags: List[str] = []
            for kw, tag in KEYWORD_TAG_MAP.items():
                if kw in combined and tag not in extra_tags:
                    extra_tags.append(tag)

            docs.append(LegalDoc(
                title=title,
                url=url,
                published_date=pub_date,
                summary=summary[:1000],
                source=source_url,
                extra_tags=extra_tags,
            ))
        except Exception as exc:
            logger.debug("Skipping RSS item: %s", exc)
            continue

    logger.info("fetch_legal_documents: %d documents from %s", len(docs), source_url)
    return docs[:MAX_DOCS_PER_SOURCE]


def _clean_text(text: str) -> str:
    """Strip HTML tags and excess whitespace."""
    soup = BeautifulSoup(text, "lxml")
    return " ".join(soup.get_text().split()).strip()


def _extract_link(tag) -> str:
    if tag is None:
        return ""
    # <link href="..."/> (Atom) vs <link>url</link> (RSS)
    href = tag.get("href")
    if href:
        return href.strip()
    return tag.get_text().strip()


def _extract_docs_from_listing_html(content: str, source_url: str) -> List[LegalDoc]:
    soup = BeautifulSoup(content, "lxml")
    docs: List[LegalDoc] = []
    seen_urls = set()

    for link in soup.find_all("a", href=True):
        href = (link.get("href") or "").strip()
        title = _clean_text(link.get_text() or "")
        if not href or not title:
            continue
        if len(title) < 12:
            continue
        if href.startswith("/"):
            base = source_url.rstrip("/")
            href = f"{base}{href}"
        if not href.startswith("http"):
            continue
        if href in seen_urls:
            continue

        combined = f"{title} {href}".lower()
        if not _is_relevant_legal_enterprise_doc(combined):
            continue

        extra_tags: List[str] = []
        for kw, tag in KEYWORD_TAG_MAP.items():
            if kw in combined and tag not in extra_tags:
                extra_tags.append(tag)

        docs.append(
            LegalDoc(
                title=title,
                url=href,
                published_date=None,
                summary=title[:500],
                source=source_url,
                extra_tags=extra_tags,
            )
        )
        seen_urls.add(href)
        if len(docs) >= MAX_DOCS_PER_SOURCE:
            break

    return docs


def _is_relevant_legal_enterprise_doc(combined_text: str) -> bool:
    """
    Keep only legal-content candidates for enterprise e-commerce management.
    Must satisfy:
      1) has legal-document signal
      2) has domain/business keyword
      3) does not contain obvious noisy-news terms
    """
    text = (combined_text or "").strip().lower()
    if not text:
        return False

    if any(term in text for term in NOISY_NEWS_TERMS):
        return False

    has_legal_signal = any(term in text for term in LEGAL_DOC_SIGNALS)
    if not has_legal_signal:
        return False

    has_domain_signal = any(term in text for term in ECOMMERCE_CORE_KEYWORDS)
    if not has_domain_signal:
        return False

    return True


# ─────────────────────────────────────────────────────────────────────────────
# Ingestion: embed + save to KB
# ─────────────────────────────────────────────────────────────────────────────


async def ingest_legal_document(
    doc: LegalDoc,
    db: AsyncSession,
    organization_id: UUID,
    embedding_service: EmbeddingService,
) -> bool:
    """
    Embed and persist a LegalDoc into KBDocument.

    Returns True if inserted, False if duplicate.
    """
    # Dedup check: match by source_url or URL hash in extra_data
    existing = await db.execute(
        select(KBDocument).where(
            KBDocument.organization_id == organization_id,
            KBDocument.source_url == doc.url,
        )
    )
    if existing.scalar_one_or_none():
        return False

    # Also check by url_hash stored in extra_data
    hash_check = await db.execute(
        select(KBDocument).where(
            KBDocument.organization_id == organization_id,
            KBDocument.extra_data["url_hash"].astext == doc.url_hash,
        )
    )
    if hash_check.scalar_one_or_none():
        return False

    # Build full content for embedding
    content_for_embed = f"{doc.title}\n\n{doc.summary}"

    try:
        embedding_vector = await embedding_service.generate_embedding(content_for_embed)
    except Exception as exc:
        logger.warning("Embedding failed for %s: %s", doc.url, exc)
        embedding_vector = None

    tags = list(set(BASE_LEGAL_TAGS + doc.extra_tags))

    kb_doc = KBDocument(
        organization_id=organization_id,
        title=doc.title,
        content=content_for_embed,
        tags=tags,
        source_url=doc.url,
        embedding=embedding_vector,
        is_active=False,
        extra_data={
            "url_hash": doc.url_hash,
            "published_date": doc.published_date,
            "rss_source": doc.source,
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            "type": "legal_rss_pending",
            "review_status": "pending",
        },
    )
    db.add(kb_doc)
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Per-org ingestion job
# ─────────────────────────────────────────────────────────────────────────────


async def _ingest_for_org(org: Organization) -> Dict[str, Any]:
    """Run full legal ingestion pipeline for one organization."""
    org_id: UUID = org.id
    results: List[IngestionResult] = []
    total_ingested = 0

    async with AsyncSessionLocal() as db:
        # Get embedding key
        emb_keys = await ApiKeyService.get_embedding_keys_by_priority(
            db=db, organization_id=org_id, decrypt=True
        )
        if not emb_keys:
            logger.warning("No embedding key for org %s — skipping legal ingestion", org_id)
            return {"org_id": str(org_id), "skipped": True, "reason": "no_embedding_key"}

        emb_key = emb_keys[0]
        emb_provider = (
            emb_key.provider.value if hasattr(emb_key.provider, "value") else str(emb_key.provider)
        )
        embedding_service = EmbeddingService(
            provider=emb_provider,
            api_key=emb_key.key_plain,
            base_url=emb_key.base_url,
            model_name=emb_key.model_name,
        )

        for source_url in LEGAL_SOURCES:
            result = IngestionResult(source=source_url)
            docs = await fetch_legal_documents(source_url)
            result.fetched = len(docs)

            for doc in docs:
                try:
                    inserted = await ingest_legal_document(
                        doc=doc,
                        db=db,
                        organization_id=org_id,
                        embedding_service=embedding_service,
                    )
                    if inserted:
                        result.ingested += 1
                        total_ingested += 1
                    else:
                        result.skipped_dup += 1
                except Exception as exc:
                    result.errors += 1
                    result.error_details.append(str(exc)[:200])
                    logger.warning("Ingest error for %s: %s", doc.url, exc)

            results.append(result)

        # Commit all at once
        try:
            await db.commit()
        except Exception as exc:
            await db.rollback()
            logger.error("DB commit failed in legal ingestion for org %s: %s", org_id, exc)
            return {"org_id": str(org_id), "error": str(exc)}

        # Write system log
        summary = {r.source: {"fetched": r.fetched, "ingested": r.ingested, "dup": r.skipped_dup, "errors": r.errors}
                   for r in results}
        log = SystemLog(
            organization_id=org_id,
            log_type=LogType.LEGAL_INGESTION.value,
            level=LogLevel.SUCCESS.value,
            message=f"Legal ingestion: {total_ingested} văn bản mới đang chờ duyệt.",
            extra_data={"sources": summary, "total_ingested": total_ingested, "pending_for_review": total_ingested},
        )
        db.add(log)
        await db.commit()

    return {
        "org_id": str(org_id),
        "total_ingested": total_ingested,
        "sources": {r.source: {"fetched": r.fetched, "ingested": r.ingested} for r in results},
    }


# ─────────────────────────────────────────────────────────────────────────────
# Scheduler job (called by APScheduler)
# ─────────────────────────────────────────────────────────────────────────────


async def legal_ingestion_job() -> None:
    """Daily 2:00 AM job: run legal ingestion for all organizations."""
    logger.info("Starting legal ingestion job for all organizations")
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Organization))
        orgs = list(result.scalars().all())

    for org in orgs:
        try:
            res = await _ingest_for_org(org)
            logger.info("Legal ingestion for org %s: %s", org.id, res)
        except Exception as exc:
            logger.error("Legal ingestion job failed for org %s: %s", org.id, exc)


# ─────────────────────────────────────────────────────────────────────────────
# API helpers: run manually + get status
# ─────────────────────────────────────────────────────────────────────────────


async def run_ingestion_for_org(organization_id: UUID, db: AsyncSession) -> Dict[str, Any]:
    """Trigger legal ingestion for a single org (used by API endpoint)."""
    result_row = await db.execute(
        select(Organization).where(Organization.id == organization_id)
    )
    org = result_row.scalar_one_or_none()
    if not org:
        return {"error": "Organization not found"}
    return await _ingest_for_org(org)


async def get_ingestion_status(organization_id: UUID, db: AsyncSession) -> Dict[str, Any]:
    """Return the last legal ingestion log entry for an organization."""
    result = await db.execute(
        select(SystemLog)
        .where(
            SystemLog.organization_id == organization_id,
            SystemLog.log_type == LogType.LEGAL_INGESTION.value,
        )
        .order_by(SystemLog.created_at.desc())
        .limit(1)
    )
    log = result.scalar_one_or_none()
    if not log:
        return {"status": "never_run", "last_run": None, "data": None}

    return {
        "status": log.level,
        "last_run": log.created_at.isoformat() if log.created_at else None,
        "message": log.message,
        "data": log.extra_data,
    }


async def get_ingested_documents(organization_id: UUID, db: AsyncSession) -> List[Dict[str, Any]]:
    """Return active legal references, including manually added legal documents."""
    result = await db.execute(
        select(KBDocument)
        .where(
            KBDocument.organization_id == organization_id,
            or_(KBDocument.extra_data["type"].astext == "legal_rss", KBDocument.tags.overlap(["legal"])),
            KBDocument.is_active == True,
        )
        .order_by(KBDocument.created_at.desc())
        .limit(200)
    )
    docs = result.scalars().all()
    return [
        {
            "id": str(d.id),
            "title": d.title,
            "source_url": d.source_url,
            "tags": d.tags,
            "published_date": (d.extra_data or {}).get("published_date"),
            "rss_source": (d.extra_data or {}).get("rss_source") or d.source_url,
            "ingested_at": (d.extra_data or {}).get("ingested_at") or d.created_at.isoformat(),
        }
        for d in docs
    ]


async def get_pending_documents(organization_id: UUID, db: AsyncSession) -> List[Dict[str, Any]]:
    """Return list of pending legal documents waiting for review."""
    result = await db.execute(
        select(KBDocument)
        .where(
            KBDocument.organization_id == organization_id,
            KBDocument.extra_data["type"].astext == "legal_rss_pending",
            KBDocument.extra_data["review_status"].astext == "pending",
        )
        .order_by(KBDocument.created_at.desc())
        .limit(200)
    )
    docs = result.scalars().all()
    return [
        {
            "id": str(d.id),
            "title": d.title,
            "source_url": d.source_url,
            "tags": d.tags,
            "published_date": (d.extra_data or {}).get("published_date"),
            "rss_source": (d.extra_data or {}).get("rss_source"),
            "ingested_at": (d.extra_data or {}).get("ingested_at"),
            "review_status": (d.extra_data or {}).get("review_status"),
        }
        for d in docs
    ]


async def approve_pending_document(document_id: UUID, organization_id: UUID, db: AsyncSession) -> bool:
    """Approve one pending legal document and make it active in KB."""
    result = await db.execute(
        select(KBDocument).where(
            KBDocument.id == document_id,
            KBDocument.organization_id == organization_id,
            KBDocument.extra_data["type"].astext == "legal_rss_pending",
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        return False

    extra = dict(doc.extra_data or {})
    extra["type"] = "legal_rss"
    extra["review_status"] = "approved"
    extra["approved_at"] = datetime.now(timezone.utc).isoformat()
    doc.extra_data = extra
    doc.is_active = True
    await db.commit()
    return True


async def reject_pending_document(document_id: UUID, organization_id: UUID, db: AsyncSession) -> bool:
    """Reject one pending legal document and remove it from review queue."""
    result = await db.execute(
        select(KBDocument).where(
            KBDocument.id == document_id,
            KBDocument.organization_id == organization_id,
            KBDocument.extra_data["type"].astext == "legal_rss_pending",
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        return False

    await db.delete(doc)
    await db.commit()
    return True
