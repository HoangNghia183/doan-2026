# Hướng Dẫn Chạy n8n Custom Nodes

Hướng dẫn chi tiết về cách cài đặt và sử dụng n8n custom nodes cho AI Chatbot.

---

## 📋 Yêu Cầu

- **Node.js**: 18.x hoặc 20.x (recommended)
- **npm**: 8.x+
- **n8n**: 1.0.0+

---

## 🚀 Cài Đặt n8n

### Option 1: Docker (Recommended)

```bash
# Chạy n8n với Docker
docker run -it --rm \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

**Access n8n**: http://localhost:5678

### Option 2: npm Global

```bash
# Cài đặt n8n globally
npm install -g n8n

# Chạy n8n
n8n start

# Hoặc với custom port
n8n start --tunnel
```

### Option 3: Docker Compose (với Backend)

Thêm vào `docker-compose.yml`:

```yaml
n8n:
  image: n8nio/n8n
  container_name: n8n
  ports:
    - "5678:5678"
  environment:
    - N8N_BASIC_AUTH_ACTIVE=true
    - N8N_BASIC_AUTH_USER=admin
    - N8N_BASIC_AUTH_PASSWORD=password
  volumes:
    - ~/.n8n:/home/node/.n8n
  networks:
    - chatbot-network
```

```bash
docker-compose up -d n8n
```

---

## 📦 Cài Đặt Custom Nodes Package

### Method 1: Development/Local Installation

```bash
# 1. Build package
cd n8n-nodes-chatbot
npm install
npm run build

# 2. Link package locally
npm link

# 3. Trong n8n directory, link package
cd ~/.n8n/custom
npm link n8n-nodes-chatbot-ecommerce

# 4. Restart n8n
# Nếu dùng Docker:
docker restart n8n
# Nếu dùng npm:
n8n restart
```

### Method 2: Install từ npm (sau khi publish)

```bash
# Trong n8n directory
cd ~/.n8n/custom
npm install n8n-nodes-chatbot-ecommerce

# Restart n8n
n8n restart
```

### Method 3: Manual Copy (Quick Test)

```bash
# Copy compiled files vào n8n custom directory
cp -r n8n-nodes-chatbot/dist/* ~/.n8n/custom/

# Restart n8n
n8n restart
```

---

## 🔐 Cấu Hình Credentials

### 1. Mở n8n Interface

Truy cập: http://localhost:5678

### 2. Tạo Chatbot API Credentials

1. Click **Credentials** → **New**
2. Tìm và chọn **Chatbot API**
3. Điền thông tin:
   - **API URL**: `http://localhost:8000` (hoặc URL backend của bạn)
   - **API Token**: Token từ login API

### 3. Lấy API Token

```bash
# Login để lấy token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "YourPassword"
  }'

# Response:
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

Copy `access_token` và paste vào **API Token** field.

### 4. Test Credentials

Click **Test** → Credentials sẽ gọi `/health` endpoint để verify.

✅ Nếu thành công, credentials sẽ được lưu.

---

## 📚 Sử Dụng Các Nodes

### 1. Chatbot Trigger (Webhook)

**Mục đích**: Lắng nghe events từ chatbot (message received, conversation escalated, etc.)

#### Setup:

1. **Kéo node "Chatbot Trigger"** vào workflow
2. **Chọn Credentials** đã tạo
3. **Chọn Events** muốn lắng nghe:
   - Message Received
   - Conversation Created
   - Conversation Escalated
   - Conversation Resolved

4. **Activate workflow** → n8n sẽ tự động đăng ký webhook với backend

5. **Copy Webhook URL** (hiện trong node)

#### Test Trigger:

```bash
# Backend sẽ tự động call webhook khi có event
# Hoặc test thủ công:
curl -X POST "https://your-n8n-url/webhook/xxxxx" \
  -H "Content-Type: application/json" \
  -d '{
    "event": "message.received",
    "conversation_id": "uuid",
    "message": "Hello!"
  }'
```

#### Output Data:

```json
{
  "event": "message.received",
  "conversation_id": "abc-123",
  "customer_id": "customer-456",
  "message_id": "msg-789",
  "data": {
    "content": "Customer message here",
    "timestamp": "2026-01-22T10:00:00Z"
  }
}
```

---

### 2. Send Message Node

**Mục đích**: Gửi message trong conversation

#### Setup:

1. Kéo node "Send Message"
2. Chọn Credentials
3. Cấu hình:
   - **Conversation ID**: `{{$node["Trigger"].json["conversation_id"]}}`
   - **Message**: Nội dung tin nhắn
   - **Sender**: AI hoặc Staff

#### Ví dụ Expression:

```javascript
// Dynamic message
"Xin chào {{$node["Get Customer"].json["name"]}}!"

// Conditional message
{{$node["Check Stock"].json["in_stock"] ? "Sản phẩm còn hàng" : "Hết hàng"}}
```

---

### 3. Get Conversation Node

**Mục đích**: Lấy thông tin conversation và message history

#### Setup:

1. Kéo node "Get Conversation"
2. Chọn Credentials
3. Cấu hình:
   - **Conversation ID**: ID conversation
   - **Include Messages**: true/false
   - **Message Limit**: 50 (mặc định)

#### Output:

```json
{
  "id": "conversation-id",
  "customer_id": "customer-id",
  "status": "ai_handling",
  "messages": [
    {
      "id": "msg-1",
      "content": "Hello",
      "sender": "customer",
      "timestamp": "..."
    }
  ]
}
```

---

### 4. Update Status Node

**Mục đích**: Thay đổi trạng thái conversation

#### Setup:

1. Kéo node "Update Status"
2. Chọn Credentials
3. Cấu hình:
   - **Conversation ID**: ID conversation
   - **Status**: Chọn status mới
     - AI Handling
     - Needs Staff
     - Staff Handling
     - Resolved
   - **Assign to Staff ID** (nếu chọn Staff Handling)

#### Use Case:

```
Trigger (Escalated)
  → Get Available Staff
  → Update Status (Staff Handling + Assign)
  → Send Notification
```

---

### 5. Get Products Node

**Mục đích**: Tìm kiếm và lấy thông tin sản phẩm

#### Setup:

1. Kéo node "Get Products"
2. Chọn Credentials
3. Chọn **Operation**:
   - **Get All**: Lấy tất cả products
   - **Search**: Tìm kiếm theo query
   - **Get by ID**: Lấy 1 product specific

4. Cấu hình thêm:
   - **Search Query** (nếu Search)
   - **Product ID** (nếu Get by ID)
   - **Limit**: Giới hạn kết quả
   - **Include Variants**: true/false

#### Ví dụ Search:

```javascript
// Search based on customer message
{
  {
    $node["Trigger"].json["data"]["content"];
  }
}

// Example: Customer says "Tôi muốn mua áo"
// → Search query: "áo"
```

#### Output:

```json
[
  {
    "id": "product-1",
    "name": "Áo thun nam",
    "price": 199000,
    "stock": 50,
    "variants": [...]
  },
  {
    "id": "product-2",
    "name": "Áo sơ mi",
    "price": 299000,
    "stock": 30
  }
]
```

---

### 6. Sync Products Node

**Mục đích**: Trigger đồng bộ products từ external API

#### Setup:

1. Kéo node "Sync Products"
2. Chọn Credentials
3. Cấu hình:
   - **Sync Type**: Full hoặc Incremental
   - **Generate Embeddings**: true (recommended)
   - **Wait for Completion**: true/false

#### Use Cases:

**Scheduled Sync (Nightly)**:

```
Schedule Trigger (Daily 2AM)
  → Sync Products (Incremental)
  → IF success → Log
  → IF fail → Send Alert Email
```

**Manual Sync**:

```
Webhook Trigger
  → Sync Products (Full)
  → Wait for Completion
  → Send Notification
```

---

## 🎯 Example Workflows

### Workflow 1: Auto-Escalation to Staff

```
Chatbot Trigger (Event: Conversation Escalated)
  ↓
Get Conversation (Include Messages: true)
  ↓
IF (No available staff)
  → Send Email Alert
ELSE
  → Get Available Staff
  → Update Status (Staff Handling + Assign)
  → Send Slack Notification
```

**Setup**:

1. Tạo workflow mới
2. Add Chatbot Trigger, chọn event "Conversation Escalated"
3. Add Get Conversation node
4. Add IF node để check staff availability
5. Add Update Status node
6. Add Email/Slack node cho notifications

---

### Workflow 2: Product Recommendation

```
Chatbot Trigger (Event: Message Received)
  ↓
IF (Message contains product keywords)
  ↓
  Get Products (Search: message content)
  ↓
  IF (Products found)
    → Format Product List
    → Send Message (AI response with products)
  ELSE
    → Update Status (Needs Staff)
```

**Code Node để format products**:

```javascript
const products = $input.all();
const formatted = products
  .map((p) => `- ${p.json.name}: ${p.json.price}đ`)
  .join("\n");

return [
  {
    json: {
      formatted_list: formatted,
    },
  },
];
```

---

### Workflow 3: Customer Satisfaction Survey

```
Chatbot Trigger (Event: Conversation Resolved)
  ↓
Wait (5 minutes)
  ↓
Send Message (AI: "Bạn có hài lòng với dịch vụ không?")
  ↓
Wait for Response (Webhook)
  ↓
Store Response in Database/Sheet
  ↓
IF (Rating < 3)
  → Send Alert to Manager
```

---

### Workflow 4: Nightly Product Sync

```
Schedule Trigger (Cron: 0 2 * * *)
  ↓
Sync Products (Type: Incremental, Wait: true)
  ↓
IF (Sync successful)
  → Log to File
  → Send Success Email
ELSE
  → Send Failure Alert (Email + Slack)
  → Create Ticket
```

**Cron Schedule Examples**:

- `0 2 * * *` - Daily at 2 AM
- `0 */6 * * *` - Every 6 hours
- `0 0 * * 0` - Weekly on Sunday

---

## 🔧 Troubleshooting

### Node không hiển thị trong n8n

```bash
# 1. Kiểm tra package đã install
cd ~/.n8n/custom
npm list

# 2. Check n8n logs
docker logs n8n
# hoặc
n8n start --debug

# 3. Rebuild package
cd n8n-nodes-chatbot
npm run build
npm link

# 4. Clear n8n cache
rm -rf ~/.n8n/cache
n8n restart
```

### Credentials test failed

```bash
# 1. Kiểm tra backend đang chạy
curl http://localhost:8000/health

# 2. Kiểm tra token còn valid
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3. Generate token mới
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d '{"email":"admin@example.com","password":"pass"}'
```

### Webhook không trigger

```bash
# 1. Kiểm tra webhook đã registered
curl http://localhost:8000/api/v1/webhooks/n8n \
  -H "Authorization: Bearer YOUR_TOKEN"

# 2. Test webhook manually
curl -X POST "YOUR_WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d '{"event":"test","data":{}}'

# 3. Check n8n workflow status
# Đảm bảo workflow đã được Activate
```

### TypeScript compilation errors

```bash
cd n8n-nodes-chatbot

# Install dependencies
npm install

# Clean build
rm -rf dist
npm run build

# Check for errors
npm run lint
```

---

## 🔄 Updating Nodes

Khi cập nhật code của nodes:

```bash
# 1. Rebuild
cd n8n-nodes-chatbot
npm run build

# 2. Nếu dùng npm link
npm link

# 3. Restart n8n
docker restart n8n
# hoặc
n8n restart

# 4. Clear browser cache
Ctrl + Shift + R (hard reload)
```

---

## 📊 Monitoring Workflows

### n8n Built-in Features

1. **Executions Tab**: Xem lịch sử chạy workflows
2. **Error Workflow**: Setup workflow xử lý errors
3. **Logging**: Enable logging trong nodes

### Custom Monitoring

```
Any Node
  ↓
Function Node (Log execution)
  ↓
HTTP Request (Send to monitoring service)
```

**Function Node Example**:

```javascript
const executionData = {
  workflow: $execution.workflow.name,
  status: $execution.finished ? "success" : "failed",
  duration: $execution.duration,
  timestamp: new Date(),
};

console.log("Execution:", executionData);
return [{ json: executionData }];
```

---

## 🎓 Best Practices

1. **Error Handling**: Thêm error workflows
2. **Testing**: Test từng node riêng trước khi ghép workflow
3. **Credentials**: Dùng n8n credential system, không hard-code tokens
4. **Logging**: Add logging nodes để debug
5. **Documentation**: Comment workflows để team hiểu
6. **Version Control**: Export workflows thành JSON và commit vào git

---

## 📚 Resources

- **n8n Documentation**: https://docs.n8n.io
- **Community Nodes**: https://www.npmjs.com/search?q=n8n-nodes
- **n8n Forum**: https://community.n8n.io
- **API Documentation**: http://localhost:8000/api/docs

---

**Last Updated**: 22/01/2026
