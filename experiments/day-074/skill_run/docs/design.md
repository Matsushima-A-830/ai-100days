# Sample shop design notes

## Pricing policy

Members get a discount before tax: silver members 5%, gold members 10%.
Tax (10%) is applied after the discount. The pricing rules live in `calculate_total`.

## Storage

Orders are persisted through the `Repository` interface. Production uses
`SqliteRepository`; the demo and tests use `InMemoryRepository`.

## Notifications

After an order is placed the customer is notified by email via `notify`.
Slack notification exists but is not wired into the order flow yet.
