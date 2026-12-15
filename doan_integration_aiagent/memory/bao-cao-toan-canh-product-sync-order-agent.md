# Bao cao toan canh: Product, Product Sync, Order, Event Channel, va Agent mo rong

## Muc tieu bao cao

Tai lieu nay tong hop hien trang va huong phat trien cho 6 nhom van de:

1. Thiet ke model `Product` nhu hien tai.
2. Thiet lap lap lich dong bo san pham.
3. Kenh cung cap endpoint de he thong self-host thong bao khi co san pham moi.
4. Agent ho tro don hang va cac nghiep vu lien quan.
5. Agent ho tro staff ve lich lam, hoi nhap, huong dan su dung, quy tac lam viec theo KB.
6. Agent ho tro admin ve phap ly, tinh loi nhuan, tinh luong, va bo sung du lieu tu nguon ngoai vao KB.

Tai lieu nay vua mo ta hien trang codebase, vua de xuat huong kien truc phu hop de mo rong.

---

## 1. Thiet ke model Product nhu hien tai

### 1.1. Hien trang model

Model `Product` hien tai duoc thiet ke theo huong phuc vu ca:

- Quan ly du lieu san pham noi bo.
- Luu du lieu dong bo tu he thong ngoai.
- Ho tro RAG thong qua vector embedding.
- Mo rong schema theo tung to chuc.

Thanh phan chinh:

- `id`, `organization_id`: dinh danh noi bo va phan tach theo tenant.
- `external_id`: khoa lien ket voi he thong ben ngoai.
- `name`, `description`, `images`: du lieu cot loi de hien thi va tao embedding.
- `embedding`: vector cho semantic search/RAG.
- `extra_data`: JSON de giu cac truong mo rong tu he thong ngoai.
- `is_active`, `synced_at`, `created_at`, `updated_at`: vong doi dong bo.

Quan he lien quan:

- `ProductVariant`: luu SKU, gia, ton kho, attributes.
- `ProductFieldDefinition` + `ProductFieldValue`: schema dong theo tung organization.

### 1.2. Diem manh cua thiet ke hien tai

- Phu hop mo hinh multi-tenant.
- Co `external_id` nen de dong bo voi he thong self-host.
- Co `embedding` nen san sang cho AI/RAG.
- Co `extra_data` va he field dong nen khong bi khoa chet vao 1 schema cung.

### 1.3. Van de hien tai

- Dang ton tai 2 cach luu field mo rong:
  - `extra_data` trong `Product`.
  - `ProductFieldValue` qua `ProductFieldDefinition`.
- Neu khong quy dinh ro "nguon su that", ve sau de sinh lech du lieu.
- `ProductSyncService` hien moi map du lieu mo rong vao `extra_data`, chua that su dong bo sang `ProductFieldValue`.
- Dong bo variant hien van rat co dinh: dang mac dinh doc truong `variants`, chua thanh cau hinh mapping day du.

### 1.4. De xuat toi uu model Product

Nen tach ro 3 lop du lieu:

1. `Core product fields`
- `external_id`
- `name`
- `description`
- `images`
- `is_active`
- `synced_at`

2. `AI/RAG fields`
- `embedding`
- cac field co `include_in_ai = true`

3. `Extended business fields`
- luu co cau truc qua `ProductFieldDefinition` + `ProductFieldValue`
- `extra_data` chi dung nhu "raw payload cache" hoac "bo dem mapping"

Khuyen nghi:

- `ProductFieldValue` nen la **nguon nghiep vu chinh** cho field mo rong.
- `extra_data` nen la **nguon ky thuat/raw sync**.
- Khi tao embedding, nen build tu:
  - `name`
  - `description`
  - cac field values duoc danh dau `include_in_ai = true`

### 1.5. Ket luan cho Product

Model hien tai la mot nen tang tot de mo rong. Huong dung nhat khong phai thay model, ma la:

- Chuan hoa vai tro giua `extra_data` va `field_values`.
- Nang cap sync de ghi dung vao he field dong.
- Nhom truong core phai on dinh, con truong nghiep vu de field definition xu ly.

---

## 2. Setting lap lich dong bo san pham

### 2.1. Hien trang

Codebase da co:

- `Organization.product_sync_config`
- API cau hinh:
  - `GET /api/v1/product-sync/config`
  - `PUT /api/v1/product-sync/config`
  - `POST /api/v1/product-sync/test`
  - `POST /api/v1/product-sync/sync`
- `SyncScheduler` trong `backend/app/services/sync_scheduler.py`
  - ho tro `interval` va `cron`
  - doc `product_sync_config["schedule"]`

### 2.2. Van de hien tai

- Co scheduler service, nhung hien tai chua thay duoc wire vao startup app.
- Nghia la setting lap lich da co y tuong, nhung chua thanh "chuc nang van hanh day du".
- API config hien tai moi luu:
  - `api_url`
  - `auth`
  - `products_path`
  - `product_id_path`
  - `product_name_path`
  - `product_description_path`
  - `field_mappings`
- Chua co giao dien/contract ro rang cho:
  - `schedule.type`
  - `schedule.params`
  - lan chay cuoi
  - trang thai dong bo gan nhat

### 2.3. De xuat setting lich dong bo

Can bo sung vao `product_sync_config`:

```json
{
  "api_url": "https://self-host/api/products",
  "auth": {
    "type": "bearer",
    "header": "Authorization",
    "value": "..."
  },
  "products_path": "data.products",
  "product_id_path": "id",
  "product_name_path": "name",
  "product_description_path": "description",
  "field_mappings": [],
  "schedule": {
    "enabled": true,
    "type": "interval",
    "params": {
      "hours": 1
    }
  },
  "sync_mode": "pull"
}
```

### 2.4. Huong trien khai tot nhat

Pha 1:

- Hoan thien config `schedule`.
- Goi `sync_scheduler.start()` va `setup_scheduled_syncs()` khi app startup.
- Luu them lich su dong bo:
  - `last_sync_at`
  - `last_sync_status`
  - `last_sync_result`

Pha 2:

- Them dashboard hien thi:
  - lan dong bo gan nhat
  - tong so tao moi/cap nhat/loi
  - nut "dong bo ngay"

### 2.5. Ket luan cho lap lich dong bo

Nen tiep tuc giu co che **pull-based scheduled sync**, vi:

- De van hanh.
- Chu dong retry.
- Don gian cho self-host service.

Nhung can bo sung startup wiring va logging/monitoring de thanh giai phap hoan chinh.

---

## 3. Can 1 kenh endpoint de khi user tao san pham moi o he thong cua ho, service chatbot nhan duoc ngay

### 3.1. Hien trang

Codebase da co `webhooks.py`, nhung do la:

- Co che **dang ky webhook outbound** tu chatbot sang n8n.
- Chatbot la ben **gui su kien ra ngoai**, khong phai ben **nhan su kien inbound** tu he thong self-host.

No chua phu hop cho bai toan:

- "Moi khi nguoi dung tao san pham moi ben he thong cua ho, day qua chatbot service de dong bo."

### 3.2. Bai toan dung can co

Can mot kenh **inbound event channel** cho chatbot service, theo huong:

- Self-host product service goi endpoint cua chatbot service.
- Gui payload san pham moi hoac su kien `product.created`, `product.updated`, `product.deleted`.
- Chatbot service xac thuc request va upsert vao DB noi bo.

### 3.3. Huong kien truc de xuat

Nen ho tro song song 2 co che:

#### Co che A: Pull sync
- Dinh ky goi API danh sach san pham.
- Dung cho dong bo nen.

#### Co che B: Push event sync
- He thong self-host goi webhook inbound.
- Dung cho dong bo gan realtime.

### 3.4. Endpoint de xuat

#### Cach 1: Generic event endpoint

`POST /api/v1/integrations/product-events`

Payload:

```json
{
  "event": "product.created",
  "organization_id": "org-id-or-slug",
  "timestamp": "2026-03-06T10:00:00Z",
  "data": {
    "id": "external-product-id",
    "name": "Ao so mi",
    "description": "Chat lieu cotton",
    "images": ["..."],
    "variants": [],
    "price": 199000
  }
}
```

#### Cach 2: REST upsert endpoint

`POST /api/v1/integrations/products/upsert`

Payload la mot san pham da normalize.

### 3.5. Cach toi uu nhat

Khuyen nghi:

- Dung **ca hai**:
  - `pull sync` cho dong bo nen, xu ly sai lech du lieu.
  - `push event` cho near-real-time.

Neu chi duoc chon 1, thi uu tien:

- Pull sync cho MVP on dinh.
- Sau do them push event de giam do tre.

### 3.6. Bao mat va contract

Endpoint inbound phai co:

- `X-Webhook-Secret` hoac HMAC signature.
- Idempotency key / event id.
- Retry-safe behavior.
- Upsert theo `organization_id + external_id`.

### 3.7. Ket luan cho kenh endpoint

Can bo sung mot module moi cho **inbound integration endpoints**. Day la mat xich quan trong de bien chatbot service thanh "integration hub", khong chi la ben di lay du lieu.

---

## 4. Agent co the support don hang va cac nghiep vu lien quan

### 4.1. Hien trang

Codebase da co:

- `Customer`
- `Order`
- `CustomerService.get_customer_context()`

Nhung chua co:

- `OrderSyncService`
- order API contract cho self-host
- tool/action de agent:
  - tra trang thai don
  - chot don
  - huy don
  - xem lich su don

### 4.2. Huong kien truc agent cho Order

Khong nen gan order vao prompt text thuan. Nen dung mo hinh:

- **Agent + Tools**

Trong do:

- Agent customer support co the goi tool `get_order_status`
- Agent sales co the goi tool `confirm_order`
- Agent internal co the goi tool `lookup_customer_orders`

### 4.3. To chuc agent de xuat

#### Agent 1: `customer_support`
- Muc tieu: tra loi khach, tu van san pham, tra cuu don, chuyen staff khi can.
- KB: FAQ, policy, huong dan mua hang, giao nhan.
- Tools:
  - `get_order_status`
  - `lookup_recent_orders`
  - `handoff_to_staff`

#### Agent 2: `sales_assistant`
- Muc tieu: chot don, goi y san pham, upsell.
- KB: san pham, chinh sach gia, combo, khuyen mai.
- Tools:
  - `create_quote`
  - `confirm_order`
  - `collect_customer_info`

#### Agent 3: `after_sales`
- Muc tieu: doi tra, bao hanh, theo doi giao hang.
- KB: doi tra, bao hanh, SLA.
- Tools:
  - `get_order_status`
  - `create_return_request`

### 4.4. Can them gi de support Order that su

- `order_sync_config` trong `Organization`.
- `OrderSyncService`.
- Inbound event `order.created`, `order.updated`.
- Tool layer:
  - `get_order_status(order_identifier)`
  - `confirm_order(order_identifier)`
  - `list_customer_orders(customer_identifier)`

### 4.5. Ket luan cho Order agent

Agent support don hang la huong rat dung, nhung chi nen mo rong sau khi:

- co dong bo order on dinh
- co contract API ro rang
- co tool layer thay vi prompt tu do

Neu khong, agent se chi "noi ve don" thay vi "thao tac duoc voi don".

---

## 5. Agent ho tro staff: lich lam, hoi nhap, huong dan, quy tac

### 5.1. Hien trang

Codebase da co san nen du lieu rat tot:

- Lich lam, ca lam, swap, auto assign:
  - `WorkShift`
  - `StaffSchedule`
  - `ShiftSwapRequest`
  - `Holiday`
- Service:
  - `WorkShiftService`
  - `StaffScheduleService`
  - `DeadlineService`
  - `AutoAssignService`
  - `ShiftSwapService`
- KB:
  - `KBDocument` co `tags`
- Prompt:
  - `PromptTemplate` co `type`, `category`, embedding.

### 5.2. Co the lam agent staff nhu the nao

#### Agent: `staff_assistant`

Muc tieu:

- Giai dap lich lam.
- Giai thich quy trinh dang ky ca.
- Huong dan hoi nhap.
- Huong dan su dung he thong.
- Tra cuu quy tac van hanh, noi quy, SOP.

KB rieng:

- Tag `staff`
- Tag `onboarding`
- Tag `policy`
- Tag `scheduling`
- Tag `operations`

Prompt rieng:

- Tone noi bo
- uu tien tra loi ngan gon, ro buoc
- neu cau hoi lien quan du lieu thuc thi thi goi tool

Tools nen co:

- `get_my_schedule(user_id)`
- `get_deadline_status(org_id)`
- `suggest_shift_registration(user_id)`
- `explain_shift_rules()`

### 5.3. Ung dung thuc te

Staff co the hoi:

- "Tuan sau toi dang ky ca nao duoc?"
- "Han dang ky ca la khi nao?"
- "Neu qua han ma chua dang ky thi sao?"
- "Quy trinh doi ca nhu the nao?"
- "Noi quy nghi phep nam nay la gi?"
- "Huong dan tiep nhan hoi thoai khach hang?"

### 5.4. Ket luan cho staff agent

Day la nhom agent de xay som nhat sau customer support, vi:

- Du lieu san co trong he thong.
- Gia tri van hanh ro rang.
- Khong phu thuoc qua nhieu vao API ben ngoai.

---

## 6. Agent cho Admin: phap luat, loi nhuan, luong, nghi dinh moi

### 6.1. Kha nang

Admin co nhu cau khac hoan toan customer va staff:

- Hoi ve quy dinh, nghi dinh moi.
- Tong hop anh huong van hanh.
- Tinh loi nhuan.
- Tinh luong nhan vien.
- Nhin nhanh KPI va tinh huong doanh nghiep.

Vi vay nen can mot agent rieng:

#### Agent: `admin_copilot`

Muc tieu:

- tra cuu thong tin quan tri
- tong hop van ban/chinh sach
- tinh toan theo du lieu noi bo
- dua ra goi y ra quyet dinh

### 6.2. Nguon du lieu phap ly

Can mot nguon API hoac pipeline ingestion de lam giau KB:

- Van ban phap luat cong khai
- Nghi dinh / thong tu moi
- Cong bao / cong thong tin chinh phu
- Cac API du lieu phap ly neu co
- Neu khong co API on dinh:
  - xay crawler/rss ingester
  - convert thanh tai lieu KB
  - danh tag: `legal`, `tax`, `labor-law`, `decree`, `compliance`

### 6.3. Can luu y

Agent phap ly khong nen:

- tu "tu van phap ly chinh thuc"

No nen:

- tom tat noi dung
- chi ro nguon
- noi muc do tu tin
- goi y can kiem tra voi chuyen gia hoac van ban goc

### 6.4. Agent tinh loi nhuan, luong

Can them tool layer thay vi chi dung KB:

#### Tool cho loi nhuan
- `calculate_profit(period, filters)`
- Input:
  - doanh thu
  - gia von
  - chi phi van hanh
  - chi phi nhan su

#### Tool cho luong
- `calculate_staff_payroll(period, ruleset)`
- Input:
  - ca duyet
  - so gio
  - phu cap
  - thuong / phat

De tool nay chay tot, can them:

- du lieu cham cong/so gio/ca hoac quy tac quy doi
- bang luong/ruleset hoac settings payroll

### 6.5. Phan tach agent admin

Nen tach thanh 2 agent con:

#### `admin_ops_agent`
- KPI, loi nhuan, luong, van hanh, nhan su.

#### `admin_legal_agent`
- phap ly, nghi dinh moi, lao dong, thue, compliance.

Moi agent:

- prompt rieng
- KB rieng
- tools rieng

### 6.6. Ket luan cho admin agent

Admin agent co gia tri rat lon, nhung can theo thu tu:

1. ingestion du lieu phap ly vao KB
2. tool tinh toan noi bo
3. governance va disclaimer

Neu lam dung, day se la copilot quan tri thuc su.

---

## 7. Kien truc tong the de xuat

### 7.1. 4 tang nen co

#### Tang 1: Data sync / event intake
- Product pull sync
- Product push event
- Order pull sync
- Order push event
- Legal document ingestion

#### Tang 2: Domain storage
- Product / Variant / FieldValue
- Customer / Order
- KB documents theo tags
- Schedule / Shift / Swap / Holiday

#### Tang 3: Agent runtime
- `customer_support_agent`
- `sales_assistant_agent`
- `staff_assistant_agent`
- `admin_ops_agent`
- `admin_legal_agent`

#### Tang 4: Tool layer
- `get_order_status`
- `confirm_order`
- `get_my_schedule`
- `get_deadline_status`
- `calculate_profit`
- `calculate_payroll`
- `search_legal_updates`

### 7.2. Nguyen tac

- Prompt chi dung de huong dan.
- KB chi dung de bo sung tri thuc.
- Tool moi la cach agent thao tac voi nghiep vu that.
- Pull sync giup on dinh.
- Push event giup gan realtime.

---

## 8. Thu tu trien khai khuyen nghi

### Pha 1: Cung co san pham

1. Chuan hoa `Product`:
   - core fields
   - field values
   - embedding text
2. Hoan thien `product_sync_config`
3. Wire `SyncScheduler` vao startup
4. Them logging va lich su sync

### Pha 2: Kenh push event

1. Tao inbound integration endpoints cho `product.created`, `product.updated`, `product.deleted`
2. Them xac thuc webhook / signature
3. Ho tro idempotency

### Pha 3: Order foundation

1. Tao `order_sync_config`
2. Implement `OrderSyncService`
3. Tao inbound event cho order
4. Bo sung order tools cho agent

### Pha 4: Staff agent

1. Tao KB tags cho noi bo
2. Tao prompt rieng cho staff
3. Tao `staff_assistant_agent`
4. Noi tool lich lam / deadline / quy trinh

### Pha 5: Admin agents

1. Tao ingestion pipeline cho du lieu phap ly
2. Tao `admin_legal_agent`
3. Tao `admin_ops_agent`
4. Noi tool tinh loi nhuan / luong

---

## 9. Ket luan cuoi cung

Huong di tot nhat cho he thong nay la:

- Giữ **Product** la trung tam du lieu RAG cho customer-facing AI.
- Nang cap product sync thanh mot subsystem day du:
  - co config
  - co scheduler
  - co outbound test
  - co inbound event endpoint
- Xay **Order sync** theo cung pattern nhu product, de agent thuc su thao tac duoc tren don hang.
- Tach **Agent theo vai tro va nghiep vu**, khong de 1 chatbot giai quyet tat ca:
  - customer support
  - sales
  - staff assistant
  - admin ops
  - admin legal
- Dung **KB + Prompt + Tools** theo tung agent.

Neu phai uu tien, thu tu toi uu la:

1. Product sync hoan chinh
2. Product event inbound
3. Order sync
4. Order tools cho agent
5. Staff assistant
6. Admin ops/legal agents

Day la huong it rui ro nhat, de scale nhat, va phu hop nhat voi codebase hien tai.
