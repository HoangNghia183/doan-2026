import pytest
import sys
import os

class TableReporter:
    def __init__(self):
        self.results = []
        self.item_docs = {}

    def pytest_collection_modifyitems(self, config, items):
        # Lưu lại docstring của từng test case
        for item in items:
            doc = item.obj.__doc__ or item.name
            doc = doc.strip().split("\n")[0] # Lấy dòng đầu tiên của docstring
            self.item_docs[item.nodeid] = doc

    def pytest_runtest_logreport(self, report):
        if report.when == 'call':
            self.results.append({
                "nodeid": report.nodeid,
                "outcome": report.outcome,
                "duration": report.duration,
            })

def generate_report():
    print("Đang chạy toàn bộ 73 Test Cases và thu thập dữ liệu... Vui lòng đợi trong giây lát.\n")
    reporter = TableReporter()
    
    # Chạy pytest ẩn log, sử dụng custom plugin reporter
    pytest.main([
        "tests/test_intent_service.py", 
        "tests/test_chatbot_api.py", 
        "-q", "--tb=no", "--disable-warnings"
    ], plugins=[reporter])
    
    # Format and print the table
    print("=" * 120)
    print(f"{'TEST CASE / ĐẦU VÀO':<50} | {'MÔ TẢ / KỲ VỌNG (EXPECTED)':<55} | {'STATUS'}")
    print("=" * 120)
    
    passed = 0
    failed = 0
    
    for res in reporter.results:
        nodeid = res["nodeid"]
        outcome = res["outcome"]
        doc = reporter.item_docs.get(nodeid, "")
        
        # Xử lý text cho dễ nhìn
        name = nodeid.split("::")[-1]
        
        # Nếu là test từ file intent_service (có tham số input)
        if "[" in name and "]" in name:
            input_text = name.split("[")[-1].replace("]", "")
            test_name = f"Nhập: '{input_text}'"
        else:
            test_name = name
            
        # Rút gọn doc hoặc test_name nếu quá dài
        if len(test_name) > 48:
            test_name = test_name[:45] + "..."
        if len(doc) > 53:
            doc = doc[:50] + "..."
            
        if outcome == "passed":
            status_str = "✅ PASS"
            passed += 1
        else:
            status_str = "❌ FAIL"
            failed += 1
            
        print(f"{test_name:<50} | {doc:<55} | {status_str}")
        
    print("=" * 120)
    print(f"Tổng cộng: {passed + failed} Tests | ✅ PASS: {passed} | ❌ FAIL: {failed}")
    print("=" * 120)

    # ---------------------------------------------------------
    # TẠO FILE HTML REPORT
    # ---------------------------------------------------------
    import webbrowser
    html_content = f"""
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Chatbot API Test Report</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 20px; background: #f9f9f9; }}
            h1 {{ color: #333; }}
            .summary {{ background: #e0f7fa; padding: 15px; border-radius: 8px; margin-bottom: 20px; font-size: 16px; border-left: 5px solid #00acc1; }}
            table {{ border-collapse: collapse; width: 100%; box-shadow: 0 2px 15px rgba(0,0,0,0.1); background: white; border-radius: 8px; overflow: hidden; }}
            th, td {{ padding: 12px 15px; text-align: left; border-bottom: 1px solid #ddd; }}
            th {{ background-color: #009879; color: #ffffff; text-transform: uppercase; font-size: 14px; }}
            tr:nth-child(even) {{ background-color: #f8f8f8; }}
            tr:hover {{ background-color: #f1f1f1; }}
            .pass {{ color: #2e7d32; font-weight: bold; padding: 4px 8px; background: #e8f5e9; border-radius: 4px; }}
            .fail {{ color: #c62828; font-weight: bold; padding: 4px 8px; background: #ffebee; border-radius: 4px; }}
            .test-name {{ font-family: monospace; font-size: 13px; color: #1565c0; }}
        </style>
    </head>
    <body>
        <h1>📊 Báo Cáo Kết Quả Kiểm Thử (Chatbot API & Intent Logic)</h1>
        
        <div class="summary">
            <strong>Tổng số Test Cases:</strong> {passed + failed} &nbsp;&nbsp;|&nbsp;&nbsp; 
            <strong>✅ PASS:</strong> <span style="color: #2e7d32">{passed}</span> &nbsp;&nbsp;|&nbsp;&nbsp; 
            <strong>❌ FAIL:</strong> <span style="color: #c62828">{failed}</span>
            <br><br>
            💡 <em>Cột MÔ TẢ & KỲ VỌNG trích xuất trực tiếp tình huống từ Test Code để kiểm tra xem chúng ta đã bắt những trường hợp nào.</em>
        </div>

        <table>
            <thead>
                <tr>
                    <th width="5%">STT</th>
                    <th width="35%">TEST CASE / ĐẦU VÀO CỦA KHÁCH HÀNG</th>
                    <th width="50%">MÔ TẢ & KỲ VỌNG (EXPECTED)</th>
                    <th width="10%">TRẠNG THÁI</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for idx, res in enumerate(reporter.results, 1):
        nodeid = res["nodeid"]
        outcome = res["outcome"]
        doc = reporter.item_docs.get(nodeid, "")
        name = nodeid.split("::")[-1]
        
        if "[" in name and "]" in name:
            input_text = name.split("[")[-1].replace("]", "")
            test_name = f"Nhập: <b>\"{input_text}\"</b>"
        else:
            test_name = f"{name}"
            
        status_html = "<span class='pass'>✅ PASS</span>" if outcome == "passed" else "<span class='fail'>❌ FAIL</span>"
        
        html_content += f"""
                <tr>
                    <td>{idx}</td>
                    <td class="test-name">{test_name}</td>
                    <td>{doc}</td>
                    <td>{status_html}</td>
                </tr>
        """
        
    html_content += """
            </tbody>
        </table>
    </body>
    </html>
    """
    
    html_path = os.path.abspath("test_report.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    print(f"\n✅ Đã tạo file HTML thành công tại: {html_path}")
    print("Mở kết quả trên trình duyệt web...")
    webbrowser.open(f"file://{html_path}")

if __name__ == "__main__":
    generate_report()
