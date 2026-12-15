"""Customer Service - Manage customer data and order history"""
from typing import List, Optional, Dict
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, or_
from app.services.customer_sync import STATE_KEY, lock_customer_identity
from sqlalchemy.orm import selectinload

from app.models import Customer, Order
from app.models.organization import Organization


class CustomerService:
    """Service for managing customers and orders"""
    
    async def create_customer(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        name: Optional[str] = None,
        external_id: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> Customer:
        """Create a new customer"""
        if not email and not phone:
            raise ValueError("Either email or phone must be provided")
        
        if external_id:
            await lock_customer_identity(db, organization_id)
        # Check for existing customer
        existing = await self.find_customer(
            db, organization_id, email=email, phone=phone, external_id=external_id
        )
        if existing:
            return existing
        
        customer = Customer(
            organization_id=organization_id,
            email=email,
            phone=phone,
            name=name,
            external_id=external_id,
            extra_data=metadata or {},
        )
        
        db.add(customer)
        await db.commit()
        await db.refresh(customer)
        
        return customer
    
    async def find_customer(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        external_id: Optional[str] = None,
    ) -> Optional[Customer]:
        """Find customer by email, phone, or external_id"""
        filters = [Customer.organization_id == organization_id]
        
        if email:
            filters.append(Customer.email == email)
        if phone:
            filters.append(Customer.phone == phone)
        if external_id:
            filters.append(Customer.external_id == external_id)
        
        if len(filters) == 1:  # Only organization_id
            return None
        
        query = select(Customer).where(or_(*filters[1:]), filters[0])
        if external_id:
            query = query.order_by((Customer.external_id == external_id).desc().nulls_last())
        query = query.order_by(Customer.created_at, Customer.id).limit(1)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_customer(
        self,
        db: AsyncSession,
        customer_id: uuid.UUID,
        organization_id: uuid.UUID,
        include_orders: bool = False,
    ) -> Optional[Customer]:
        """Get customer by ID"""
        query = select(Customer).where(
            Customer.id == customer_id,
            Customer.organization_id == organization_id,
        )
        
        if include_orders:
            query = query.options(selectinload(Customer.orders))
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_customers(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[tuple[Customer, int]]:
        """List customers with optional search"""
        order_count = (
            select(func.count(Order.id))
            .where(Order.customer_id == Customer.id, Order.organization_id == organization_id)
            .scalar_subquery()
        )
        query = select(Customer, order_count).where(
            Customer.organization_id == organization_id
        )
        org = await db.get(Organization, organization_id)
        if org and org.slug == "mach-mobile-demo":
            query = query.where(
                Customer.external_id.startswith("mach-customer-", autoescape=True),
                Customer.extra_data[STATE_KEY].as_string().is_not(None),
            )
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    Customer.email.ilike(search_pattern),
                    Customer.phone.ilike(search_pattern),
                    Customer.name.ilike(search_pattern),
                )
            )
        
        query = query.order_by(Customer.created_at.desc()).limit(limit).offset(offset)
        
        result = await db.execute(query)
        return [(customer, count) for customer, count in result.all()]
    
    async def update_customer(
        self,
        db: AsyncSession,
        customer_id: uuid.UUID,
        organization_id: uuid.UUID,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        name: Optional[str] = None,
        metadata: Optional[Dict] = None,
        external_id: Optional[str] = None,
    ) -> Optional[Customer]:
        """Update customer information"""
        if external_id is not None:
            await lock_customer_identity(db, organization_id)
        customer = await self.get_customer(db, customer_id, organization_id)
        
        if not customer:
            return None
        
        if email is not None:
            customer.email = email
        if phone is not None:
            customer.phone = phone
        if name is not None:
            customer.name = name
        protected = {key: value for key, value in (customer.extra_data or {}).items()
                     if key in (STATE_KEY, "storefront_account")}
        if external_id is not None and external_id != customer.external_id:
            if protected:
                raise ValueError("Mã nguồn của khách đã liên kết được quản lý tại cửa hàng.")
            conflict = await db.scalar(select(Customer.id).where(
                Customer.organization_id == organization_id, Customer.external_id == external_id,
                Customer.id != customer.id,
            ).limit(1))
            if conflict:
                raise ValueError("Mã khách hàng ngoài đã tồn tại.")
            customer.external_id = external_id
        if metadata is not None:
            customer.extra_data = {**metadata, **protected}
        
        await db.commit()
        await db.refresh(customer)
        
        return customer
    
    async def get_customer_context(
        self,
        db: AsyncSession,
        customer_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Dict:
        """
        Build customer context for chatbot
        
        Returns:
            Dictionary with customer info and order history
        """
        customer = await self.get_customer(
            db, customer_id, organization_id, include_orders=True
        )
        
        if not customer:
            return {}
        
        # Build context
        context = {
            "customer_name": customer.name or "Customer",
            "customer_email": customer.email,
            "customer_phone": customer.phone,
            "total_orders": len(customer.orders),
            "recent_orders": [],
        }
        
        # Add recent orders (last 5)
        recent_orders = sorted(customer.orders, key=lambda x: x.created_at, reverse=True)[:5]
        for order in recent_orders:
            context["recent_orders"].append({
                "order_id": str(order.id),
                "external_order_id": order.external_order_id,
                "status": order.status,
                "total_amount": order.total_amount,
                "created_at": order.created_at.isoformat() if order.created_at else None,
            })
        
        return context
    
    def format_customer_context_for_prompt(self, context: Dict) -> str:
        """Format customer context for LLM prompt injection"""
        if not context:
            return ""
        
        parts = [f"Customer: {context.get('customer_name', 'Unknown')}"]
        
        if context.get('customer_email'):
            parts.append(f"Email: {context['customer_email']}")
        if context.get('customer_phone'):
            parts.append(f"Phone: {context['customer_phone']}")
        
        total_orders = context.get('total_orders', 0)
        parts.append(f"Total Orders: {total_orders}")
        
        recent_orders = context.get('recent_orders', [])
        if recent_orders:
            parts.append("\nRecent Orders:")
            for order in recent_orders:
                parts.append(
                    f"  - Order #{order['external_order_id']}: "
                    f"{order['status']} - ${order['total_amount']}"
                )
        
        return "\n".join(parts)


# Create singleton instance
customer_service = CustomerService()
