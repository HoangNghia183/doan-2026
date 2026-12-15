# Project Context

## Project la gi

`d:\chatbot_integrate_for_ecommerce` la mot monorepo chatbot cho e-commerce, ket hop:

- chat support cho customer
- dashboard cho admin/staff
- RAG tren san pham va knowledge base
- dong bo du lieu tu he thong self-host ben ngoai
- mo rong theo huong multi-agent cho customer, staff, admin

## Domain chinh

- Product va product sync
- Customer va conversation
- Order context
- Knowledge base va prompt templates
- Staff scheduling, shift swap, auto assign
- AI providers, embeddings, semantic search

## Ngon ngu va tech stack

### Backend

- Python
- FastAPI
- SQLAlchemy async
- Alembic
- PostgreSQL
- pgvector
- Redis
- APScheduler

### Frontend

- Vue 3
- TypeScript
- Vite
- Vue Router
- Pinia
- Tailwind CSS
- shadcn-vue

## Kien truc tong quan

- `backend/app/api/v1`: REST API
- `backend/app/services`: business logic
- `backend/app/models`: ORM models
- `backend/app/db/migrations`: Alembic migrations
- `client/src/views`: frontend views
- `docs/`: tai lieu thiet ke, plan, summary
- `memory/`: bo nho van hanh va state cua cac epic/TODO

## Hien trang lien quan den roadmap moi

- Product model da co `embedding`, `extra_data`, `variants`, dynamic field schema
- Product sync da co config API, test connection, manual sync, scheduler service
- Webhook hien tai chu yeu la outbound sang n8n, chua co inbound product event channel
- Order model da co co so, nhung chua co order sync subsystem day du
- Chatbot hien tai van nghieng ve customer support, chua tach thanh nhieu agent ro rang
- Staff scheduling subsystem da co nen du lieu va service kha day du
- KB document co `tags`, phu hop cho chia KB theo agent

## Tai lieu nguon lien quan

- `docs/bao-cao-toan-canh-product-sync-order-agent.md`
- `docs/order-sync-and-product-optimization.md`
- `docs/plan-multi-agent-chatbot.md`

## Dinh huong roadmap

1. Cung co product data model va sync lifecycle
2. Them kenh inbound event cho product
3. Xay order sync va order tools
4. Tach multi-agent theo role
5. Noi KB, prompt, tools theo agent
6. RAG Enhancements: Query Rewriting + Sources Transparency (Epic 12)
