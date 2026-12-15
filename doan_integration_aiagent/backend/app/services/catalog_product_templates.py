"""Validate catalog templates and store per-source product metadata."""

from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models.product_template import CatalogProductAttributes, CatalogProductTemplate

SOURCE_FIELDS = {
    "mach-mobile-demo": (
        "Chip", "Màn hình", "Tần số quét", "Camera", "Pin", "Sạc",
        "Hệ điều hành", "RAM", "Dung lượng", "Màu", "Bảo hành",
    ),
    "nep-studio-demo": (
        "Chất liệu", "Phom dáng", "Độ co giãn", "Số đo áo/quần", "Hướng dẫn giặt", "Size", "Màu",
    ),
}
MOBILE_CATEGORIES = {
    "Điện thoại": [
        "Chip",
        "Màn hình",
        "Tần số quét",
        "Camera",
        "Pin",
        "Sạc",
        "Hệ điều hành",
        "Bảo hành",
        "RAM",
        "Dung lượng",
        "Màu"
    ],
    "Tai nghe": [
        "Kiểu đeo",
        "Kết nối",
        "Chống ồn",
        "Thời lượng nghe",
        "Bảo hành"
    ],
    "Sạc dự phòng": [
        "Dung lượng pin",
        "Công suất đầu ra",
        "Cổng sạc",
        "Bảo hành"
    ]
}
MOBILE_IMAGES = {
    "Điện thoại": [
        "iphone.png",
        "galaxy.png",
        "pixel.png",
        "midrange.png"
    ],
    "Tai nghe": [
        "tai-nghe-bluetooth-huawei-freebuds-se4.webp",
        "tai-nghe-bluetooth-xiaomi-redmi-buds-6.webp",
        "tai-nghe-chup-tai-sony-wh-ch520.webp"
    ],
    "Sạc dự phòng": [
        "sac-du-phong-anker-a1695-25000mah-165w.webp",
        "sac-du-phong-belkin-polymer-pocket-power-20000mah-65w.webp"
    ]
}
SOURCE_FIELDS["mach-mobile-demo"] = tuple(dict.fromkeys(key for fields in MOBILE_CATEGORIES.values() for key in fields))

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Value = Annotated[str, StringConstraints(strip_whitespace=True, max_length=350)]


class TemplateAttribute(BaseModel):
    id: UUID
    label: Label
    source: Annotated[str, StringConstraints(max_length=80)] = ""
    kind: Literal["text", "number", "choice"] = "text"
    unit: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] = ""
    choices: list[Label] = Field(default_factory=list, max_length=30)
    required: bool = False
    public: bool = False


class TemplateDefinition(BaseModel):
    id: UUID
    revision: int = Field(default=0, ge=0)
    name: Label
    fields: list[TemplateAttribute] = Field(min_length=1, max_length=60)
    archived: bool = False

    @model_validator(mode="after")
    def unique_fields(self):
        ids = [field.id for field in self.fields]
        sources = [field.source for field in self.fields if field.source]
        labels = [field.label.casefold() for field in self.fields]
        if len(set(ids)) != len(ids) or len(set(sources)) != len(sources) or len(set(labels)) != len(labels):
            raise ValueError("Tên và trường đồng bộ của mỗi thuộc tính phải là duy nhất.")
        if any(field.kind == "choice" and (not field.choices or len(set(field.choices)) != len(field.choices))
               for field in self.fields):
            raise ValueError("Thuộc tính lựa chọn cần có các phương án khác nhau.")
        return self


class ProductAttributes(BaseModel):
    revision: int = Field(default=0, ge=0)
    template: UUID | Literal["shop", ""] = ""
    values: dict[UUID, Value] = Field(default_factory=dict, max_length=120)


def view(row):
    return {**row.definition, "revision": row.revision}


async def list_templates(db, org_id):
    rows = await db.scalars(select(CatalogProductTemplate).where(CatalogProductTemplate.organization_id == org_id))
    return sorted((view(row) for row in rows), key=lambda item: item["name"].casefold())


async def put_template(db, org, body):
    if any(field.source and field.source not in SOURCE_FIELDS.get(org.slug, ()) for field in body.fields):
        raise HTTPException(422, "Mẫu có trường đồng bộ chưa được cửa hàng hỗ trợ.")
    definition = body.model_dump(mode="json", exclude={"revision"})
    row = await db.scalar(select(CatalogProductTemplate).where(
        CatalogProductTemplate.organization_id == org.id, CatalogProductTemplate.id == body.id,
    ).with_for_update())
    if row:
        if row.revision != body.revision:
            if row.definition == definition:
                return view(row)
            raise HTTPException(409, "Mẫu đã thay đổi. Hãy mở lại để lấy bản mới nhất.")
        existing = {field["id"]: field for field in row.definition["fields"]}
        for field in definition["fields"]:
            old = existing.get(field["id"])
            if old and (old["source"], old["kind"], old["unit"]) != (field["source"], field["kind"], field["unit"]):
                raise HTTPException(422, "Hãy tạo thuộc tính mới để thay đổi kiểu, đơn vị hoặc trường đồng bộ.")
        row.definition = definition
        row.revision += 1
    else:
        if body.revision:
            raise HTTPException(409, "Mẫu không còn khả dụng.")
        created = await db.execute(insert(CatalogProductTemplate).values(
            organization_id=org.id, id=body.id, definition=definition, revision=1,
        ).on_conflict_do_nothing().returning(CatalogProductTemplate))
        row = created.scalar_one_or_none()
        if row is None:
            raise HTTPException(409, "Mẫu vừa được tạo. Hãy mở lại danh sách mẫu.")
    return view(row)


async def get_attributes(db, org_id, external_id):
    row = await db.get(CatalogProductAttributes, (org_id, external_id))
    return {**row.data, "revision": row.revision} if row else ProductAttributes().model_dump(mode="json")


async def validate_attributes(db, org_id, external_id, body, specs=None):
    current = await get_attributes(db, org_id, external_id)
    proposed = body.model_dump(mode="json", exclude={"revision"})
    if current["revision"] != body.revision:
        if proposed == {key: current[key] for key in ("template", "values")}:
            return current
        raise HTTPException(409, "Thông số đã thay đổi. Hãy tải lại sản phẩm.")
    if isinstance(body.template, UUID):
        template = await db.get(CatalogProductTemplate, (org_id, body.template))
        if not template or (template.definition["archived"] and current["template"] != str(body.template)):
            raise HTTPException(422, "Mẫu sản phẩm không còn khả dụng.")
        fields = template.definition["fields"]
    else:
        fields = []
    values = proposed["values"]
    rules = {field["id"]: field for field in fields if not field["source"]}
    changed = {key for key in set(values) | set(current["values"]) if values.get(key) != current["values"].get(key)}
    if changed - rules.keys():
        raise HTTPException(422, "Có thuộc tính không thuộc mẫu đang chọn.")
    for field in fields:
        source = field["source"]
        if source and specs is None:
            continue
        value = (specs.get(source, "") if source else values.get(field["id"], "")).strip()
        if field["required"] and not value:
            raise HTTPException(422, f"Cần nhập {field['label']}.")
        if not value or source or field["id"] not in changed:
            continue
        if field["kind"] == "choice" and value not in field["choices"]:
            raise HTTPException(422, f"Hãy chọn một giá trị hợp lệ cho {field['label']}.")
        if field["kind"] == "number":
            try:
                valid = Decimal(value.replace(",", ".")).is_finite() and all(c in "0123456789.,-" for c in value)
            except InvalidOperation:
                valid = False
            if not valid:
                raise HTTPException(422, f"{field['label']} phải là số.")
    return current


async def write_attributes(db, org_id, external_id, body, current):
    data = body.model_dump(mode="json", exclude={"revision"})
    if data == {key: current[key] for key in ("template", "values")}:
        return current
    revision = current["revision"]
    statement = insert(CatalogProductAttributes).values(
        organization_id=org_id, external_id=external_id, data=data, revision=revision + 1,
    )
    if revision:
        statement = statement.on_conflict_do_update(
            index_elements=["organization_id", "external_id"],
            set_={"data": data, "revision": revision + 1},
            where=CatalogProductAttributes.revision == revision,
        )
    else:
        statement = statement.on_conflict_do_nothing()
    changed = await db.scalar(statement.returning(CatalogProductAttributes.revision))
    if changed is None:
        raise HTTPException(409, "Thông số đã thay đổi. Hãy tải lại sản phẩm.")
    return {**data, "revision": changed}
