import asyncio
import os
import sys

# Setup path so we can import app modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.models.organization import Organization
from app.services.product_lookup_service import search_products_scored
from app.services.product_sync import ProductSyncService
from app.services.rag_engine import RAGEngine
import uuid

async def test_custom_fields():
    org_id_str = "f567cc4b-abc8-4228-9010-e933ef0a6a43"
    org_id = uuid.UUID(org_id_str)
    
    print(f"--- BẮT ĐẦU TEST LẤY CUSTOM FIELD CHO TENANT: {org_id_str} ---")
    
    async with AsyncSessionLocal() as db:
        # 1. Check mapping config
        org_result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = org_result.scalar_one_or_none()
        if not org:
            print("❌ Không tìm thấy Organization.")
            return
            
        print("✅ Đã tìm thấy Organization:", org.name)
        mappings = org.product_sync_config.get("mappings") if org.product_sync_config else None
        
        has_custom = False
        if mappings:
            custom = mappings.get("custom_fields", [])
            print(f"✅ Cấu hình Custom Fields hiện tại: {custom}")
            if custom:
                has_custom = True
        else:
            print("⚠️ Chưa có mapping config.")

        if not has_custom:
            print("⚠️ Org này chưa cấu hình trường tuỳ chỉnh (custom_fields) nào.")
        
        # 2. Resync một product để update vector embedding
        from app.models.product import Product
        prod_res = await db.execute(select(Product).where(Product.organization_id == org_id).limit(1))
        prod = prod_res.scalar_one_or_none()
        
        if prod:
            print(f"🔄 Đang cập nhật Vector Embedding cho sản phẩm '{prod.name}'...")
            raw_data = prod.extra_data
            if raw_data and mappings:
                from app.services.grouped_mapping_engine import GroupedMappingEngine
                from app.services.embedding_builder import EmbeddingBuilder
                from app.services.product_lookup_service import get_embedding_service
                
                engine = GroupedMappingEngine(mappings)
                mapped = engine.run(raw_data)
                
                builder = EmbeddingBuilder()
                embedding_text = builder.build_product_embedding_text(mapped)
                
                emb_service = await get_embedding_service(db, org_id)
                new_vec = await emb_service.generate_embedding(embedding_text)
                
                prod.embedding = new_vec
                await db.commit()
                print("✅ Đã update Vector Embedding có chứa custom fields.")
                print(f"   Văn bản Embedding:\n   {embedding_text}\n")
            else:
                print("⚠️ Sản phẩm không có raw extra_data hoặc ko có mappings.")
        else:
            print("⚠️ Org này chưa có sản phẩm nào.")

        # 3. Test hàm lookup AI (Search)
        query = "Author 5" 
        print(f"\n🔍 Thử nghiệm RAG Search với AI Lookup: Query='{query}'")
        res = await search_products_scored(db, org_id, query=query, top_k=2, similarity_threshold=0.0)
        
        print(f"📦 Trả về {len(res['products'])} sản phẩm.")
        
        for idx, p in enumerate(res['products']):
            print(f"\n--- SẢN PHẨM {idx+1}: {p['name']} ---")
            fields = p.get('fields', {})
            print("Các thuộc tính (fields) AI sẽ nhận được:")
            for k, v in fields.items():
                print(f"  - {k}: {v}")
                
            # Check for mapping engine
            print("\n💡 Phân tích Custom Fields:")
            custom_count = 0
            if mappings and mappings.get("custom_fields"):
                for cf in mappings["custom_fields"]:
                    caption = cf.get("caption")
                    if caption in fields:
                        print(f"  ✅ THÀNH CÔNG: Lấy được custom field '{caption}' = {fields[caption]}")
                        custom_count += 1
                    else:
                        print(f"  ❌ THẤT BẠI: Không thấy giá trị cho '{caption}' trong fields. (Có thể product này không có data cho jmespath đó)")
            
        print("\n--- TEST KẾT THÚC ---")

if __name__ == "__main__":
    asyncio.run(test_custom_fields())
