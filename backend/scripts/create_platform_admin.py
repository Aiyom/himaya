import argparse
import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.tenants.models import Tenant
from app.modules.tenants.service import create_tenant


async def create_platform_admin(email: str, password: str, full_name: str) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        tenant = (
            await session.execute(select(Tenant).where(Tenant.is_internal.is_(True)))
        ).scalar_one_or_none()
        if tenant is None:
            tenant = await create_tenant(session, name="Himaya Internal")
            tenant.is_internal = True

        user = (
            await session.execute(select(User).where(User.email == email.lower()))
        ).scalar_one_or_none()
        if user is None:
            user = User(
                email=email.lower(),
                password_hash=hash_password(password),
                full_name=full_name,
                tenant_id=tenant.id,
                role="platform_admin",
            )
            session.add(user)
        else:
            user.password_hash = hash_password(password)
            user.full_name = full_name
            user.tenant_id = tenant.id
            user.role = "platform_admin"
            user.is_active = True
        await session.commit()
    await engine.dispose()
    print(f"Platform admin ready: {email.lower()}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Himaya Platform Admin")
    args = parser.parse_args()
    asyncio.run(create_platform_admin(args.email, args.password, args.name))


if __name__ == "__main__":
    main()
