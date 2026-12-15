"""
Contact Extraction Service
=============================================
Author: Agent
Create date: 31/01/2026
Description: Extract email, phone numbers, name, and address from message content
=============================================
"""
import re
import json
from typing import List, Dict, Optional, Any, Sequence
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.contact import Contact

# Recent messages included in LLM extraction prompt (disambiguation)
EXTRACTION_HISTORY_MAX_MESSAGES = 8


# Email regex pattern
EMAIL_PATTERN = re.compile(
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    re.IGNORECASE
)

# Vietnamese phone number patterns
# Supports: 0123456789, 0123 456 789, +84123456789, 84123456789
PHONE_PATTERN = re.compile(
    r'(?:\+?84|0)(?:\s*\d){9,10}',
    re.IGNORECASE
)

# System prompt for LLM extraction
CONTACT_EXTRACTION_PROMPT = """Bạn là AI chuyên trích xuất thông tin liên hệ từ tin nhắn.
Phân tích tin nhắn sau và trích xuất các thông tin (nếu có):
- name: Tên người (không phải tên sản phẩm hay công ty)
- phone: Số điện thoại
- email: Email
- address: Địa chỉ giao hàng/liên hệ

Chỉ trả về JSON, không giải thích. Nếu không tìm thấy thì để null.
Ví dụ output: {"name": "Nguyễn Văn A", "phone": "0901234567", "email": null, "address": "123 Nguyễn Huệ, Q1, HCM"}
"""


def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text"""
    return list(set(EMAIL_PATTERN.findall(text)))


def extract_phones(text: str) -> List[str]:
    """Extract phone numbers from text and normalize them"""
    matches = PHONE_PATTERN.findall(text)
    # Normalize: remove spaces
    normalized = []
    for phone in matches:
        clean = re.sub(r'\s+', '', phone)
        normalized.append(clean)
    return list(set(normalized))


def build_conversation_context_for_extraction(
    messages: Sequence[Any],
    max_messages: int = EXTRACTION_HISTORY_MAX_MESSAGES,
) -> Optional[str]:
    """
    Format recent conversation messages for LLM contact extraction.
    Helps resolve third-party names vs. the customer speaking.
    """
    from app.models.message import MessageSender

    if not messages:
        return None
    slice_msgs = messages[-max_messages:]
    parts: List[str] = []
    for msg in slice_msgs:
        if msg.sender == MessageSender.CUSTOMER:
            parts.append(f"Khách: {msg.content}")
        elif msg.sender == MessageSender.AI:
            parts.append(f"Trợ lý: {msg.content}")
        else:
            parts.append(f"Khác: {msg.content}")
    return "\n".join(parts) if parts else None


def _build_llm_extraction_user_content(
    message: str,
    conversation_context: Optional[str],
) -> str:
    if not conversation_context or not conversation_context.strip():
        return message
    return (
        "Ngữ cảnh hội thoại gần đây (để tránh nhầm tên người thứ ba với khách):\n\n"
        f"{conversation_context.strip()}\n\n"
        "---\n"
        "Tin nhắn cần trích xuất thông tin liên hệ (ưu tiên nội dung tin này):\n"
        f"{message}"
    )


def extract_contacts_from_message(message: str) -> dict:
    """
    Extract all contact info from a message using regex
    
    Returns:
        {"emails": [...], "phones": [...]}
    """
    return {
        "emails": extract_emails(message),
        "phones": extract_phones(message),
    }


async def extract_contacts_with_llm(
    message: str,
    llm_router,
    api_key: str,
    model: str = "gpt-4o-mini",
    provider = None,
    base_url: str = None,
    conversation_context: Optional[str] = None,
) -> Dict[str, Optional[str]]:
    """
    Extract name and address from message using LLM

    conversation_context: optional recent dialogue (same session) for NER disambiguation.

    Returns:
        {"name": str|None, "phone": str|None, "email": str|None, "address": str|None}
    """
    try:
        user_block = _build_llm_extraction_user_content(message, conversation_context)
        messages = [
            {"role": "system", "content": CONTACT_EXTRACTION_PROMPT},
            {"role": "user", "content": user_block},
        ]
        
        response = await llm_router.generate(
            model=model,
            messages=messages,
            api_key=api_key,
            temperature=0,  # Deterministic for extraction
            provider=provider,
            base_url=base_url,
        )
        
        # Parse JSON response
        content = response.content.strip()
        # Handle markdown code blocks
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        
        result = json.loads(content)
        return {
            "name": result.get("name"),
            "phone": result.get("phone"),
            "email": result.get("email"),
            "address": result.get("address"),
        }
    except Exception as e:
        print(f"LLM contact extraction error: {e}")
        return {"name": None, "phone": None, "email": None, "address": None}


async def save_extracted_contacts(
    db: AsyncSession,
    organization_id: UUID,
    conversation_id: UUID,
    emails: List[str] = None,
    phones: List[str] = None,
    name: str = None,
    address: str = None,
) -> List[Contact]:
    """
    Save extracted contacts to database (with is_verified=False)
    
    Avoids duplicates by checking existing contacts for same conversation
    """
    saved = []
    emails = emails or []
    phones = phones or []
    
    # Get existing contacts for this conversation
    existing = await db.execute(
        select(Contact).where(Contact.conversation_id == conversation_id)
    )
    existing_contacts = existing.scalars().all()
    existing_emails = {c.email for c in existing_contacts if c.email}
    existing_phones = {c.phone for c in existing_contacts if c.phone}
    
    # Check if we should create a combined contact (has name or address)
    if name or address:
        # Find if there's an existing contact we can update
        contact_to_update = None
        for c in existing_contacts:
            if (not c.name and name) or (not c.address and address):
                contact_to_update = c
                break
        
        if contact_to_update:
            if name and not contact_to_update.name:
                contact_to_update.name = name
            if address and not contact_to_update.address:
                contact_to_update.address = address
            # Add first phone/email if available
            if phones and not contact_to_update.phone:
                contact_to_update.phone = phones[0]
                existing_phones.add(phones[0])
            if emails and not contact_to_update.email:
                contact_to_update.email = emails[0]
                existing_emails.add(emails[0])
            saved.append(contact_to_update)
        else:
            # Create new combined contact
            contact = Contact(
                organization_id=organization_id,
                conversation_id=conversation_id,
                name=name,
                address=address,
                phone=phones[0] if phones else None,
                email=emails[0] if emails else None,
                source="extracted",
                is_verified=False,
            )
            db.add(contact)
            saved.append(contact)
            if phones:
                existing_phones.add(phones[0])
            if emails:
                existing_emails.add(emails[0])
    
    # Save remaining emails
    for email in emails:
        if email not in existing_emails:
            contact = Contact(
                organization_id=organization_id,
                conversation_id=conversation_id,
                email=email,
                source="extracted",
                is_verified=False,
            )
            db.add(contact)
            saved.append(contact)
            existing_emails.add(email)
    
    # Save remaining phones
    for phone in phones:
        if phone not in existing_phones:
            contact = Contact(
                organization_id=organization_id,
                conversation_id=conversation_id,
                phone=phone,
                source="extracted",
                is_verified=False,
            )
            db.add(contact)
            saved.append(contact)
            existing_phones.add(phone)
    
    return saved


async def run_contact_extraction_after_customer_message(
    db: AsyncSession,
    organization_id: UUID,
    conversation_id: UUID,
    message_content: str,
    *,
    conversation_context_for_llm: Optional[str] = None,
) -> None:
    """
    Legacy hook after each customer message. Auto-save to contacts was disabled:
    contact rows are created only via user-confirmed flow (place_order / phone_support).
    """
    return


async def try_fill_customer_phone_from_message(
    db: AsyncSession,
    customer_id: "UUID",
    message_text: str,
) -> bool:
    """Regex-extract a Vietnamese phone number from *message_text* and write it
    to the Customer row if the phone field is currently empty.

    Returns True if a phone was saved.
    """
    if not message_text:
        return False
    phones = extract_phones(message_text)
    if not phones:
        return False

    from app.models.customer import Customer as CustomerModel

    cust = await db.get(CustomerModel, customer_id)
    if cust is None or cust.phone:
        return False

    cust.phone = phones[0]
    db.add(cust)
    # Caller is responsible for commit
    return True

