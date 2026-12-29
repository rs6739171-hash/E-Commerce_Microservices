from decimal import Decimal
from uuid import uuid4
from sqlalchemy import func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.core.exceptions import BadRequestError, ProductNotFound
from app.core.ws import ws_manager
from app.database.models import Customer, Order, Product
from app.schema.assistant import OrderRead
from app.schema.customer import CheckoutRequest, CheckoutResponse, CustomerCreate
from app.services.base import UserService


class CustomerService(UserService[Customer]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            Customer,
            session,
            verify_path="/customer/verify",
            reset_path="/customer/reset_password_form",
            role="customer",
        )

    async def add(self, credentials: CustomerCreate) -> Customer:
        return await self._add_user(credentials, credentials.password)

    async def get_orders(self, customer: Customer) -> list[Order]:
        result = await self.session.execute(
            select(Order)
            .where(
                or_(
                    col(Order.customer_id) == customer.id,
                    func.lower(col(Order.customer)) == customer.email.lower(),
                )
            )
            .order_by(col(Order.created_at).desc())
        )
        return list(result.scalars().all())

    async def checkout(
        self, customer: Customer, payload: CheckoutRequest
    ) -> CheckoutResponse:
        subtotal = Decimal("0.00")
        created_orders: list[Order] = []

        for item in payload.items:
            product = await self.session.get(Product, item.product_id)
            if product is None:
                raise ProductNotFound(f"Product {item.product_id} not found")
            if product.stock < item.quantity:
                raise BadRequestError(
                    f"Insufficient stock for {product.name} ({product.stock} left)"
                )
            line_amount = (
                Decimal(str(product.price)) * Decimal(item.quantity)
            ).quantize(Decimal("0.01"))
            product.stock -= item.quantity
            self.session.add(product)

            order = Order(
                id=f"ORD-{uuid4().hex[:6].upper()}",
                customer=customer.email,
                customer_id=customer.id,
                product_id=product.id,
                delivery_partner_id=product.delivery_partner_id,
                quantity=item.quantity,
                shipping_address=payload.shipping_address,
                destination_zip=payload.zip_code,
                status="Processing",
                amount=line_amount,
                delivered=False,
                refunded=False,
            )
            self.session.add(order)
            created_orders.append(order)
            subtotal += line_amount

        await self.session.commit()
        for order in created_orders:
            await self.session.refresh(order)
            await ws_manager.broadcast(
                "admin",
                {
                    "type": "order_created",
                    "order_id": order.id,
                    "customer_email": customer.email,
                    "amount": float(order.amount or Decimal("0.00")),
                },
            )

        shipping = (
            Decimal("0.00")
            if subtotal >= Decimal("150.00") or subtotal == Decimal("0.00")
            else Decimal("12.00")
        )
        total = (subtotal + shipping).quantize(Decimal("0.01"))

        return CheckoutResponse(
            orders=[OrderRead.model_validate(o, from_attributes=True) for o in created_orders],
            subtotal=subtotal.quantize(Decimal("0.01")),
            shipping=shipping,
            total=total,
        )
