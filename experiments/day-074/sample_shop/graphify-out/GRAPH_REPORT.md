# Graph Report - sample_shop  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 49 nodes · 105 edges · 8 communities (3 shown, 5 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f16da644`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Order
- api.py
- Repository
- sqlite.py
- orders.py

## God Nodes (most connected - your core abstractions)
1. `Order` - 12 edges
2. `Repository` - 11 edges
3. `OrderService` - 10 edges
4. `calculate_total()` - 10 edges
5. `Customer` - 9 edges
6. `InMemoryRepository` - 9 edges
7. `test_place_order_saves()` - 8 edges
8. `Item` - 6 edges
9. `MemberCustomer` - 5 edges
10. `SqliteRepository` - 5 edges

## Surprising Connections (you probably didn't know these)
- `test_place_order_saves()` --calls--> `Customer`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `Item`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `Order`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `InMemoryRepository`  [EXTRACTED]
  tests/test_orders.py → shop/storage/memory.py
- `test_calculate_total_non_member()` --calls--> `Customer`  [EXTRACTED]
  tests/test_orders.py → shop/models.py

## Import Cycles
- None detected.

## Communities (8 total, 5 thin omitted)

### Community 0 - "Order"
Cohesion: 0.42
Nodes (7): Customer, Item, Order, apply_tax(), calculate_total(), member_discount(), test_calculate_total_non_member()

### Community 1 - "api.py"
Cohesion: 0.25
Nodes (4): build_service(), checkout_demo(), MemberCustomer, InMemoryRepository

### Community 2 - "Repository"
Cohesion: 0.36
Nodes (3): OrderService, Repository, test_place_order_saves()

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Repository` connect `Repository` to `api.py`, `sqlite.py`, `orders.py`?**
  _High betweenness centrality (0.287) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Order` (e.g. with `OrderService` and `calculate_total()`) actually correct?**
  _`Order` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Why does `InMemoryRepository` connect `api.py` to `Order`, `Repository`?**
  _High betweenness centrality (0.140) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `OrderService` (e.g. with `Order` and `Repository`) actually correct?**
  _`OrderService` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Why does `SqliteRepository` connect `sqlite.py` to `Repository`?**
  _High betweenness centrality (0.112) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `calculate_total()` (e.g. with `Customer` and `Order`) actually correct?**
  _`calculate_total()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 2 inferred relationships involving `Customer` (e.g. with `calculate_total()` and `member_discount()`) actually correct?**
  _`Customer` has 2 INFERRED edges - model-reasoned connections that need verification._