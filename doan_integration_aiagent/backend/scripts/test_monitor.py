import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.intent_service import IntentDetectionService

TEST_CASES = [
    # Nhóm 1: Greeting
    {"input": "Xin chào bot", "expected": "greeting"},
    {"input": "Chào bạn", "expected": "greeting"},
    
    # Nhóm 2: Escalate (Cần ưu tiên cao nhất)
    {"input": "Tôi muốn gặp nhân viên trực tiếp", "expected": "escalate"},
    {"input": "Cho tôi gặp admin", "expected": "escalate"},
    
    # Nhóm 3: Product Query
    {"input": "Sản phẩm này giá bao nhiêu?", "expected": "product_query"},
    {"input": "Tìm cho tôi áo khoác nam", "expected": "product_query"},
    
    # Nhóm 4: Order & Complaint
    {"input": "Kiểm tra đơn hàng của tôi", "expected": "order_query"},
    {"input": "Tôi rất bực mình vì dịch vụ", "expected": "complaint"},
    {"input": "Tôi muốn trả hàng", "expected": "complaint"},
    
    # Nhóm 5: Khuyến mãi & Số lượng
    {"input": "Hôm nay có voucher nào không?", "expected": "promotion_query"},
    {"input": "Cửa hàng có bao nhiêu sản phẩm?", "expected": "product_count"},
    
    # Nhóm 6: Cần LLM xử lý (Ambiguous - None intent)
    {"input": "Mình thanh toán bằng thẻ tín dụng được không?", "expected": "None"},
    {"input": "Chính sách bảo hành như thế nào?", "expected": "None"},
    {"input": "Cửa hàng bạn ở đâu?", "expected": "None"},
]

def run_monitor():
    print("=" * 95)
    print(f"{'INPUT MESSAGE (Tin nhắn khách hàng)':<45} | {'EXPECTED (Kỳ vọng)':<18} | {'REAL (Thực tế)':<15} | {'STATUS'}")
    print("=" * 95)
    
    for tc in TEST_CASES:
        result = IntentDetectionService.quick_intent_check(tc["input"])
        real_intent = result.intent if result else "None"
        status = "✅ PASS" if real_intent == tc["expected"] else "❌ FAIL"
        
        # Colorize status basic for terminal
        if "PASS" in status:
            status = f"\033[92m{status}\033[0m"
        else:
            status = f"\033[91m{status}\033[0m"
            
        print(f"{tc['input']:<45} | {tc['expected']:<18} | {real_intent:<15} | {status}")
    
    print("=" * 95)
    print("\n💡 HƯỚNG DẪN ĐỌC REPORT:")
    print("1. Nếu REAL INTENT != EXPECTED, có nghĩa Regex priority đang sai hoặc bị miss keyword.")
    print("2. Các trường hợp kỳ vọng 'None' là ĐÚNG, vì những câu hỏi phức tạp (chính sách, địa chỉ) bot sẽ bỏ qua Regex và để LLM tự suy luận ngữ cảnh thay vì bắt cứng.\n")
    print("🔍 MỞ RỘNG: Bạn có thể thêm các câu hỏi khác vào TEST_CASES trong file này để xem bot nhận diện ra sao.")

if __name__ == "__main__":
    run_monitor()
