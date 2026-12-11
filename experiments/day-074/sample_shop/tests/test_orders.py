from shop.models import Customer, Item, Order
from shop.services.orders import OrderService
from shop.services.pricing import calculate_total
from shop.storage.memory import InMemoryRepository


def test_calculate_total_non_member():
    order = Order("o", "c", [(Item("A", "Apple", 100), 2)])
    assert calculate_total(order, Customer("c")) == 220


def test_place_order_saves():
    svc = OrderService(InMemoryRepository())
    order = Order("o", "c", [(Item("A", "Apple", 100), 1)])
    svc.place_order(order, Customer("c"))
    assert svc.find("o")["total"] == 110
