import base64
import json
import urllib.request
import os

mermaid_code = """graph TD
    classDef client fill:#e1f5fe,stroke:#01579b,stroke-width:2px;
    classDef backend fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef db fill:#fff3e0,stroke:#e65100,stroke-width:2px;
    classDef ai fill:#f3e5f5,stroke:#4a148c,stroke-width:2px;

    KhachHang([Người dùng / Đa kênh]):::client
    
    subgraph HeThongMayChu [Hệ thống Máy chủ FastAPI]
        API[Lớp Định tuyến API & WebSocket]:::backend
        RAG[Động cơ Truy xuất RAG]:::backend
        QuanLyPrompt[Quản lý Ngữ cảnh & Lịch sử]:::backend
    end

    subgraph CoSoDuLieu [Hệ quản trị Cơ sở dữ liệu]
        PG[(PostgreSQL<br>Dữ liệu sản phẩm & KB)]:::db
        VectorDB[(pgvector<br>Kho Vector nhúng)]:::db
        Redis[(Redis<br>Lịch sử hội thoại)]:::db
    end

    subgraph NenTangAI [Kiến trúc Trí tuệ Nhân tạo Đa mô hình]
        Ollama[Máy chủ cục bộ Ollama<br>Mô hình Nhúng Vector]:::ai
        LLM[Nền tảng API Đám mây<br>Gemini 2.5 Flash / OpenAI]:::ai
    end

    KhachHang <-->|1. Đặt câu hỏi| API
    API -->|2. Tiền xử lý| QuanLyPrompt
    QuanLyPrompt <-->|Lưu trữ/Truy xuất| Redis
    QuanLyPrompt -->|3. Điều hướng RAG| RAG
    RAG -->|4. Mã hóa câu hỏi| Ollama
    Ollama -.->|Vector hóa| RAG
    RAG -->|5. Truy vấn độ tương đồng| VectorDB
    VectorDB -.->|Trả về Top K Sản phẩm| RAG
    RAG -->|6. Gửi Ngữ cảnh thực tế + Prompt| LLM
    LLM -.->|7. Phản hồi văn bản tự nhiên| API
    PG -.->|Cập nhật dữ liệu nền| Ollama
    Ollama -.->|Lưu trữ Vector| VectorDB
"""

# Mermaid.ink requires URL-safe base64 encoding of JSON
state = {"code": mermaid_code, "mermaid": {"theme": "default"}}
json_str = json.dumps(state)
b64_str = base64.urlsafe_b64encode(json_str.encode('utf-8')).decode('utf-8')
url = f"https://mermaid.ink/img/{b64_str}"

print(f"Downloading from: {url}")

req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    with urllib.request.urlopen(req) as response, open('ai_architecture.png', 'wb') as out_file:
        out_file.write(response.read())
    print("SUCCESS: Saved to ai_architecture.png")
except Exception as e:
    print(f"ERROR: {e}")
