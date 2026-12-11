from shop.models import Customer, Order

TAX_RATE = 0.10


def member_discount(customer: Customer, amount: int) -> int:
    if not customer.is_member:
        return 0
    rank = getattr(customer, "rank", "silver")
    return amount * (10 if rank == "gold" else 5) // 100


def apply_tax(amount: int) -> int:
    return int(amount * (1 + TAX_RATE))


def calculate_total(order: Order, customer: Customer) -> int:
    subtotal = order.subtotal()
    discounted = subtotal - member_discount(customer, subtotal)
    return apply_tax(discounted)
