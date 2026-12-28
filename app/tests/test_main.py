from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import delete
from sqlmodel import col, select

from app.config import admin_settings
from app.database.models import (
    DeliveryPartner,
    Order,
    Product,
    ProductEvent,
    ProductTag,
    RefundRequest,
    Review,
    Seller,
    Tag,
    TagName,
)
from app.database.redis import _db as redis_client
from app.database.session import async_session, engine
from app.main import app
from app.services import notification as notification_module
from app.utils import decode_access_token, generate_url_safe_token


async def _cleanup_test_records(
    seller_emails: list[str],
    partner_emails: list[str],
    product_ids: list[UUID],
    created_tag_names: list[TagName],
    redis_jtis: list[str],
    test_order_ids: list[str] | None = None,
) -> None:
    async with async_session() as session:
        if test_order_ids:
            await session.execute(
                delete(RefundRequest).where(
                    col(RefundRequest.order_id).in_(test_order_ids)
                )
            )
            await session.execute(
                delete(Order).where(col(Order.id).in_(test_order_ids))
            )
        if product_ids:
            await session.execute(
                delete(Review).where(col(Review.product_id).in_(product_ids))
            )
            await session.execute(
                delete(ProductEvent).where(
                    col(ProductEvent.product_id).in_(product_ids)
                )
            )
            await session.execute(
                delete(ProductTag).where(
                    col(ProductTag.product_id).in_(product_ids)
                )
            )
            await session.execute(
                delete(Product).where(col(Product.id).in_(product_ids))
            )
        if seller_emails:
            await session.execute(
                delete(Seller).where(col(Seller.email).in_(seller_emails))
            )
        if partner_emails:
            await session.execute(
                delete(DeliveryPartner).where(
                    col(DeliveryPartner.email).in_(partner_emails)
                )
            )
        for tag_name in created_tag_names:
            remaining = await session.scalar(
                select(ProductTag)
                .join(Tag, col(ProductTag.tag_id) == col(Tag.id))
                .where(col(Tag.name) == tag_name)
            )
            if remaining is None:
                await session.execute(delete(Tag).where(col(Tag.name) == tag_name))
        await session.commit()

    if redis_jtis:
        await redis_client.delete(*redis_jtis)


async def _get_user_id_by_email(
    model: type[Seller] | type[DeliveryPartner], email: str
) -> UUID:
    async with async_session() as session:
        user_id = await session.scalar(
            select(model.id).where(col(model.email) == email)
        )
        assert user_id is not None
        return user_id


async def _tag_exists(tag_name: TagName) -> bool:
    async with async_session() as session:
        tag = await session.scalar(select(Tag).where(col(Tag.name) == tag_name))
        return tag is not None


async def _run_all_api_tests() -> None:
    unique = uuid4().hex[:8]
    seller_email = f"test_seller_{unique}@example.com"
    partner_email = f"test_partner_{unique}@example.com"
    test_zip = 99000 + (int(unique[:4], 16) % 900)

    seller_emails = [seller_email]
    partner_emails = [partner_email]
    product_ids: list[UUID] = []
    created_tag_names: list[TagName] = []
    redis_jtis: list[str] = []
    test_order_ids: list[str] = []

    tag_existed_before = await _tag_exists(TagName.EXPRESS)

    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            # 0. OpenAPI & Middleware
            docs_res = await client.get("/docs")
            assert docs_res.status_code == 200
            assert "X-Process-Time" in docs_res.headers

            spec_res = await client.get("/openapi.json")
            assert spec_res.status_code == 200
            spec = spec_res.json()
            assert spec["info"]["title"] == "Shoply"
            assert len(spec["paths"]) >= 24

            # 1. Seller signup + unverified login rejection + verification
            seller_signup = await client.post(
                "/seller/signup",
                json={
                    "name": "Test Seller",
                    "email": seller_email,
                    "zip_code": test_zip,
                    "address": "123 Test St",
                    "password": "Password123!",
                },
            )
            assert seller_signup.status_code == 200
            assert seller_signup.json()["email"] == seller_email

            unverified_login = await client.post(
                "/seller/login",
                data={"username": seller_email, "password": "Password123!"},
            )
            assert unverified_login.status_code == 403

            bad_verify = await client.get(
                "/seller/verify", params={"token": "bad-token"}
            )
            assert bad_verify.status_code == 400

            seller_id = await _get_user_id_by_email(Seller, seller_email)
            seller_verify_token = generate_url_safe_token({"id": str(seller_id)})
            seller_verify = await client.get(
                "/seller/verify", params={"token": seller_verify_token}
            )
            assert seller_verify.status_code == 200

            bad_login = await client.post(
                "/seller/login",
                data={"username": seller_email, "password": "WrongPassword!"},
            )
            assert bad_login.status_code == 401

            seller_login = await client.post(
                "/seller/login",
                data={"username": seller_email, "password": "Password123!"},
            )
            assert seller_login.status_code == 200
            seller_token = seller_login.json()["access_token"]
            seller_headers = {"Authorization": f"Bearer {seller_token}"}
            seller_payload = decode_access_token(seller_token)
            assert seller_payload is not None
            redis_jtis.append(seller_payload["jti"])

            seller_dash = await client.get("/seller/dashboard", headers=seller_headers)
            assert seller_dash.status_code == 200
            assert seller_dash.json()["email"] == seller_email

            # Seller forgot / reset password flow
            assert (
                await client.get(
                    "/seller/forgot_password", params={"email": seller_email}
                )
            ).status_code == 200
            assert (
                await client.get(
                    "/seller/reset_password_form", params={"token": "sample"}
                )
            ).status_code == 200
            seller_reset_token = generate_url_safe_token(
                {"id": str(seller_id)}, salt="password-reset"
            )
            assert (
                await client.post(
                    "/seller/reset_password",
                    params={"token": "invalid"},
                    data={"password": "NewPass123!"},
                )
            ).status_code == 400
            assert (
                await client.post(
                    "/seller/reset_password",
                    params={"token": seller_reset_token},
                    data={"password": "NewPass123!"},
                )
            ).status_code == 200

            # 2. Delivery partner signup + verification + login + profile update
            partner_signup = await client.post(
                "/partner/signup",
                json={
                    "name": "Test Partner",
                    "email": partner_email,
                    "serviceable_zipcode": [test_zip],
                    "max_handling_capacity": 5,
                    "password": "PartnerPass123!",
                },
            )
            assert partner_signup.status_code == 200
            partner_id = UUID(partner_signup.json()["id"])

            assert (
                await client.post(
                    "/partner/login",
                    data={"username": partner_email, "password": "PartnerPass123!"},
                )
            ).status_code == 403

            partner_verify_token = generate_url_safe_token({"id": str(partner_id)})
            assert (
                await client.get(
                    "/partner/verify", params={"token": partner_verify_token}
                )
            ).status_code == 200

            partner_login = await client.post(
                "/partner/login",
                data={"username": partner_email, "password": "PartnerPass123!"},
            )
            assert partner_login.status_code == 200
            partner_token = partner_login.json()["access_token"]
            partner_headers = {"Authorization": f"Bearer {partner_token}"}
            partner_payload = decode_access_token(partner_token)
            assert partner_payload is not None
            redis_jtis.append(partner_payload["jti"])

            assert (
                await client.get("/partner/dashboard", headers=partner_headers)
            ).status_code == 200
            partner_patch = await client.patch(
                "/partner/profile",
                headers=partner_headers,
                json={"max_handling_capacity": 10},
            )
            assert partner_patch.status_code == 200
            assert partner_patch.json()["max_handling_capacity"] == 10

            # Partner forgot / reset password flow
            assert (
                await client.get(
                    "/partner/forgot_password", params={"email": partner_email}
                )
            ).status_code == 200
            assert (
                await client.get(
                    "/partner/reset_password_form", params={"token": "sample"}
                )
            ).status_code == 200

            # 3. Product create + get + track + timeline + patch + tags + review + delete
            no_partner_product = await client.post(
                "/products",
                headers=seller_headers,
                json={
                    "name": "Unreachable Item",
                    "price": 49.99,
                    "stock": 5,
                    "destination": test_zip + 1,
                    "client_contact_email": "buyer@example.com",
                },
            )
            assert no_partner_product.status_code == 406

            create_product = await client.post(
                "/products",
                headers=seller_headers,
                json={
                    "name": "Mechanical Keyboard",
                    "price": 129.99,
                    "stock": 10,
                    "destination": test_zip,
                    "client_contact_email": "buyer@example.com",
                    "client_contact_phone": "+1-555-0100",
                },
            )
            assert create_product.status_code == 200
            product_data = create_product.json()
            product_id = UUID(product_data["id"])
            product_ids.append(product_id)
            assert product_data["name"] == "Mechanical Keyboard"

            assert (await client.get(f"/{product_id}")).status_code == 200
            assert (await client.get(f"/{uuid4()}")).status_code == 404

            track_res = await client.get("/track", params={"id": str(product_id)})
            assert track_res.status_code == 200
            assert "Mechanical Keyboard" in track_res.text
            assert (
                await client.get("/track", params={"id": str(uuid4())})
            ).status_code == 404

            timeline_res = await client.get(f"/products/{product_id}/timeline")
            assert timeline_res.status_code == 200
            assert len(timeline_res.json()) >= 1

            patch_res = await client.patch(
                "/products",
                params={"id": str(product_id)},
                headers=partner_headers,
                json={
                    "status": "in_transit",
                    "location": test_zip,
                    "description": "In transit hub",
                },
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["status"] == "in_transit"

            # Tag routes
            add_tag_res = await client.post(
                "/products/tag",
                params={"id": str(product_id), "tag_name": TagName.EXPRESS.value},
            )
            assert add_tag_res.status_code == 200
            assert any(
                t["name"] == TagName.EXPRESS.value for t in add_tag_res.json()["tags"]
            )
            if not tag_existed_before:
                created_tag_names.append(TagName.EXPRESS)

            get_by_tag_res = await client.get(
                "/products/tag", params={"tag_name": TagName.EXPRESS.value}
            )
            assert get_by_tag_res.status_code == 200
            assert any(p["id"] == str(product_id) for p in get_by_tag_res.json())

            remove_tag_res = await client.delete(
                "/products/tag",
                params={"id": str(product_id), "tag_name": TagName.EXPRESS.value},
            )
            assert remove_tag_res.status_code == 200
            assert remove_tag_res.json()["tags"] == []

            # Review routes
            assert (
                await client.get("/review", params={"token": "sample"})
            ).status_code == 200
            assert (
                await client.post(
                    "/review",
                    params={"token": "bad-token"},
                    data={"rating": 5, "comments": "Great"},
                )
            ).status_code == 400
            review_token = generate_url_safe_token(
                {"id": str(product_id)}, salt="product-review"
            )
            review_res = await client.post(
                "/review",
                params={"token": review_token},
                data={"rating": 5, "comments": "Fast delivery!"},
            )
            assert review_res.status_code == 200

            # 3b. Admin routes (before product deletion so admin sees product & review)
            assert (
                await client.post(
                    "/admin/login",
                    data={"username": "wrong@example.com", "password": "wrong"},
                )
            ).status_code == 401
            admin_login = await client.post(
                "/admin/login",
                data={
                    "username": admin_settings.ADMIN_EMAIL,
                    "password": admin_settings.ADMIN_PASSWORD,
                },
            )
            assert admin_login.status_code == 200
            admin_token = admin_login.json()["access_token"]
            admin_headers = {"Authorization": f"Bearer {admin_token}"}
            admin_payload = decode_access_token(admin_token)
            assert admin_payload is not None
            redis_jtis.append(admin_payload["jti"])

            admin_dash = await client.get("/admin/dashboard", headers=admin_headers)
            assert admin_dash.status_code == 200
            assert admin_dash.json()["total_products"] >= 1
            assert admin_dash.json()["total_reviews"] >= 1

            admin_products = await client.get("/admin/products", headers=admin_headers)
            assert admin_products.status_code == 200
            assert any(p["id"] == str(product_id) for p in admin_products.json())

            admin_sellers = await client.get("/admin/sellers", headers=admin_headers)
            assert admin_sellers.status_code == 200
            assert any(s["email"] == seller_email for s in admin_sellers.json())

            admin_partners = await client.get("/admin/partners", headers=admin_headers)
            assert admin_partners.status_code == 200
            assert any(p["email"] == partner_email for p in admin_partners.json())

            admin_reviews = await client.get("/admin/reviews", headers=admin_headers)
            assert admin_reviews.status_code == 200
            assert any(r["product_id"] == str(product_id) for r in admin_reviews.json())

            # 3c. AI Assistant max-words guardrail & Admin HITL Refund Approval
            long_msg = " ".join(["refund"] * 505)
            chat_res = await client.post(
                "/assistant/chat",
                json={"message": long_msg, "customer_id": "test-user"},
            )
            assert chat_res.status_code == 200
            assert "500 words" in chat_res.json()["answer"]

            test_order_id = f"ORD-TEST-{unique}"
            test_order_ids.append(test_order_id)
            test_req_id = uuid4()
            async with async_session() as session:
                session.add(
                    Order(
                        id=test_order_id,
                        customer="Test Customer",
                        status="Delayed",
                        amount=Decimal("42.00"),
                        delivered=False,
                        refunded=False,
                    )
                )
                session.add(
                    RefundRequest(
                        id=test_req_id,
                        thread_id=str(uuid4()),
                        order_id=test_order_id,
                        decision="pending",
                        amount=Decimal("42.00"),
                    )
                )
                await session.commit()

            reqs_res = await client.get("/admin/refund-requests", headers=admin_headers)
            assert reqs_res.status_code == 200
            assert any(r["id"] == str(test_req_id) for r in reqs_res.json())

            decide_res = await client.post(
                f"/admin/refund-requests/{test_req_id}/decide",
                headers=admin_headers,
                json={"approved": True, "manager_note": "Approved in test"},
            )
            assert decide_res.status_code == 200
            assert decide_res.json()["decision"] == "approved"

            assert (
                await client.get("/admin/logout", headers=admin_headers)
            ).status_code == 200
            assert (
                await client.get("/admin/dashboard", headers=admin_headers)
            ).status_code == 401

            # Delete product
            del_res = await client.delete(
                "/products/",
                params={"id": str(product_id)},
                headers=seller_headers,
            )
            assert del_res.status_code == 200
            assert (
                await client.delete(
                    "/products/",
                    params={"id": str(product_id)},
                    headers=seller_headers,
                )
            ).status_code == 404

            # 4. Logout & JWT blacklist verification
            assert (
                await client.get("/seller/logout", headers=seller_headers)
            ).status_code == 200
            assert (
                await client.post(
                    "/products",
                    headers=seller_headers,
                    json={
                        "name": "Blocked",
                        "price": 10.0,
                        "stock": 1,
                        "destination": test_zip,
                        "client_contact_email": "buyer@example.com",
                    },
                )
            ).status_code == 401

            assert (
                await client.get("/partner/logout", headers=partner_headers)
            ).status_code == 200
            assert (
                await client.get("/partner/dashboard", headers=partner_headers)
            ).status_code == 401
    finally:
        await _cleanup_test_records(
            seller_emails=seller_emails,
            partner_emails=partner_emails,
            product_ids=product_ids,
            created_tag_names=created_tag_names,
            redis_jtis=redis_jtis,
            test_order_ids=test_order_ids,
        )
        await engine.dispose()


def test_all_api_endpoints(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(admin_settings, "ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setattr(admin_settings, "ADMIN_PASSWORD", "AdminPass123!")
    monkeypatch.setattr(
        notification_module.send_email_task, "delay", lambda *a, **kw: None
    )
    monkeypatch.setattr(
        notification_module.send_email_with_template_task,
        "delay",
        lambda *a, **kw: None,
    )
    asyncio.run(_run_all_api_tests())
