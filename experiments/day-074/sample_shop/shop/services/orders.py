from shop.models import Order
from shop.services.notify import notify
from shop.services.pricing import calculate_total
from shop.storage.base import Repository


class OrderService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def place_order(self, order: Order, customer) -> int:
        total = calculate_total(order, customer)
        self.repo.put(order.order_id, {"customer": customer.customer_id, "total": total})
        notify("email", customer.customer_id, f"order {order.order_id}: {total} yen")
        return total

    def find(self, order_id: str):
        return self.repo.get(order_id)
