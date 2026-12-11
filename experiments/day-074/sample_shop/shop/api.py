from shop.models import Item, MemberCustomer, Order
from shop.services.orders import OrderService
from shop.storage.memory import InMemoryRepository


def build_service() -> OrderService:
    return OrderService(InMemoryRepository())


def checkout_demo() -> int:
    svc = build_service()
    order = Order("o-1", "c-1", [(Item("A", "Apple", 120), 3)])
    return svc.place_order(order, MemberCustomer("c-1", rank="gold"))


if __name__ == "__main__":
    print(checkout_demo())
