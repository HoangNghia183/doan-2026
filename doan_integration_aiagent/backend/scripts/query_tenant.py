import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

async def main():
    db_url = 'postgresql+asyncpg://chatbot:chatbot_password@localhost:5432/chatbot'
    engine = create_async_engine(db_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        try:
            result = await session.execute(text("SELECT name, base_price, brand FROM products WHERE organization_id = 'f567cc4b-abc8-4228-9010-e933ef0a6a43' LIMIT 5"))
            products = result.fetchall()
            for p in products:
                print('Product:', p[0], '| Price:', p[1], '| Brand:', p[2])
        except Exception as e:
            print('Products error:', e)

if __name__ == '__main__':
    asyncio.run(main())
