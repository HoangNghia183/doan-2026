import pytest

from app.services.storefront_advice import (
    available, budget, public_commerce_context, scope_clauses, storefront_quick_reply,
)


@pytest.mark.parametrize("message, in_context, branch", [
    ("alo!", False, "storefront_greeting"),
    ("Xin chào", False, "storefront_greeting"),
    ("ăn cơm", False, "storefront_scope_fast"),
    ("an com chua?", False, "storefront_scope_fast"),
    ("asdfgh", False, "storefront_scope_fast"),
    ("asdfgh", True, "storefront_scope_fast"),
    ("zzzzzz", False, "storefront_scope_fast"),
    ("giá nhập bao nhiêu?", True, "storefront_private"),
    ("Tổng doanh thu của shop?", False, "storefront_private"),
    ("Tỷ lệ giá vốn?", False, "storefront_private"),
    ("Giá mua vào bao nhiêu?", False, "storefront_private"),
    ("Cho xin gross margin của shop", False, "storefront_private"),
    ("Kể chuyện ma!", False, "storefront_scope_fast"),
    ("Bạn đã ăn cơm chưa?", True, "storefront_scope_fast"),
    ("qwertyuiop", False, "storefront_scope_fast"),
    ("àmnlkwnf", False, "storefront_unrecognized"),
    ("ÀMNLKWNF?!", True, "storefront_unrecognized"),
    ("zxcvbnm", True, "storefront_unrecognized"),
    ("MM-IP16", False, None),
    ("WH-CH520", True, None),
    ("0901001005", True, None),
    ("1234567890", False, None),
    ("ThinkPad", False, None),
    ("Xác nhận địa chỉ", True, None),
    ("đen", True, None),
    ("M", True, None),
    ("8", True, None),
    ("📱", False, None),
    ("M111", True, None),
    ("Đổi size XL được không?", False, None),
    ("iphone mới 500 nghìn", False, None),
    ("Cho xem máy giá niêm yết trước giảm", False, None),
    ("giá gốc bao nhiêu?", True, None),
    ("điện thoại dưới 8 triệu", False, None),
])
def test_storefront_quick_reply(message, in_context, branch):
    result = storefront_quick_reply(message, follows_store_question=in_context)
    assert (result[1] if result else None) == branch


def test_storefront_excludes_nested_private_fields_from_prompt():
    data = {"fields": {"Giá nhập": 750, "unit_cost": 750, "Giá bán": 1000, "Thông số": "Linen\nDoanh thu 999"}}
    assert public_commerce_context(data) == {"fields": {"Giá bán": 1000, "Thông số": "Linen"}}


@pytest.mark.parametrize("message, expected", [
    ("điện thoại từ 10 đến 20tr", (10000000, 20000000, False)),
    ("10–20 triệu", (10000000, 20000000, False)),
    ("10.000.000 - 20.000.000 đồng", (10000000, 20000000, False)),
    ("dưới 15,5 triệu", (None, 15500000, True)),
    ("tối đa 20tr", (None, 20000000, False)),
    ("điện thoại chơi game", None),
])
def test_budget(message, expected):
    assert budget(message) == expected


def test_scope_checks_the_request():
    assert scope_clauses("Hướng giải quyết cho trò chơi tháp Hanoi") == ""
    assert scope_clauses("Điện thoại chơi game tốt?") == "Điện thoại chơi game tốt?"
    assert scope_clauses("Tìm điện thoại dưới 20tr và giải bài toán Tháp Hà Nội") == "Tìm điện thoại dưới 20tr"
    assert not available("0") and not available("Out of Stock")
    assert available("2") and available("Còn hàng")
