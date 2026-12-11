# Graph Report - skill_run  (2026-12-11)

## Corpus Check
- Corpus is ~523 words - fits in a single context window. You may not need a graph.

## Summary
- 62 nodes · 121 edges · 11 communities (3 shown, 8 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Design Notes Concepts
- Order Pricing Flow
- API Demo Models
- Repository Interface
- Notification Dispatch
- InMemory Repository
- Sqlite Repository

## God Nodes (most connected - your core abstractions)
1. `Order` - 12 edges
2. `Repository` - 11 edges
3. `OrderService` - 10 edges
4. `calculate_total()` - 10 edges
5. `Customer` - 9 edges
6. `InMemoryRepository` - 9 edges
7. `test_place_order_saves()` - 8 edges
8. `Item` - 6 edges
9. `checkout_demo()` - 5 edges
10. `MemberCustomer` - 5 edges

## Surprising Connections (you probably didn't know these)
- `test_calculate_total_non_member()` --calls--> `Item`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `Item`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `InMemoryRepository`  [EXTRACTED]
  tests/test_orders.py → shop/storage/memory.py
- `test_calculate_total_non_member()` --calls--> `Order`  [EXTRACTED]
  tests/test_orders.py → shop/models.py
- `test_place_order_saves()` --calls--> `Order`  [EXTRACTED]
  tests/test_orders.py → shop/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Repository pattern with swappable storage backends** — docs_design_repository, docs_design_sqliterepository, docs_design_inmemoryrepository [EXTRACTED 1.00]

## Communities (11 total, 8 thin omitted)

### Community 0 - "Design Notes Concepts"
Cohesion: 0.21
Nodes (10): calculate_total, InMemoryRepository, Member discount (silver 5%, gold 10%), notify, Order flow, Repository, Sample shop design notes, Slack notification (not wired) (+2 more)

### Community 1 - "Order Pricing Flow"
Cohesion: 0.41
Nodes (8): Customer, Order, OrderService, apply_tax(), calculate_total(), member_discount(), test_calculate_total_non_member(), test_place_order_saves()

### Community 2 - "API Demo Models"
Cohesion: 0.36
Nodes (4): build_service(), checkout_demo(), Item, MemberCustomer

## Knowledge Gaps
- **2 isolated node(s):** `SqliteRepository`, `InMemoryRepository`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 18 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Repository` connect `Repository Interface` to `Order Pricing Flow`, `Notification Dispatch`, `InMemory Repository`, `Sqlite Repository`, `Sqlite Module Imports`?**
  _High betweenness centrality (0.177) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Order` (e.g. with `OrderService` and `calculate_total()`) actually correct?**
  _`Order` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `SqliteRepository`, `InMemoryRepository` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `InMemoryRepository` connect `InMemory Repository` to `Order Pricing Flow`, `API Demo Models`, `Repository Interface`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `OrderService` (e.g. with `Order` and `Repository`) actually correct?**
  _`OrderService` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Why does `SqliteRepository` connect `Sqlite Repository` to `Repository Interface`, `Sqlite Module Imports`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `calculate_total()` (e.g. with `Customer` and `Order`) actually correct?**
  _`calculate_total()` has 3 INFERRED edges - model-reasoned connections that need verification._