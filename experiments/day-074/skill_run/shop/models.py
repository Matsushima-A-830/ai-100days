from dataclasses import dataclass, field


@dataclass
class Item:
    sku: str
    name: str
    unit_price: int  # yen


@dataclass
class Order:
    order_id: str
    customer_id: str
    lines: list = field(default_factory=list)  # list[tuple[Item, int]]

    def subtotal(self) -> int:
        return sum(item.unit_price * qty for item, qty in self.lines)


class Customer:
    def __init__(self, customer_id: str, is_member: bool = False):
        self.customer_id = customer_id
        self.is_member = is_member


class MemberCustomer(Customer):
    def __init__(self, customer_id: str, rank: str = "silver"):
        super().__init__(customer_id, is_member=True)
        self.rank = rank
