# Six kinds of diagrams

Read the part about the kind you are drawing. All examples show the same small shop, so that you can see how the kinds fit
together. The words in them are examples: never carry a part, a limit or a rule from here into a document.

## For every kind

- Put a label that contains brackets into double quotes, such as `a["Pay (card)"]`. Without them nothing is drawn.
- Never use `end` as the short name of a node or participant. It closes a block, and what follows can disappear without a
  message. In a label write `End`, because some viewers stumble over the small word.
- Use no colours, icons or styles. Many viewers drop them, and a meaning carried by colour is lost.
- A drawing can come out without an error and still lack a line. Compare it with its source after every change.

## context

**Shows** the system as one box, every kind of person who uses it, and every other system it depends on or serves.
**Leaves out** what is inside the system, its databases included.

```mermaid
C4Context
    title Context of the shop
    Person(customer, "Customer", "Orders and pays online")
    Person(clerk, "Warehouse clerk", "Packs and ships orders")
    System(shop, "Shop", "Takes orders and follows them until they are shipped")
    System_Ext(payment, "Payment provider", "Charges cards")
    System_Ext(mail, "Mail service", "Delivers emails")
    Rel(customer, shop, "Places orders with", "HTTPS")
    Rel(clerk, shop, "Marks orders as shipped in", "HTTPS")
    Rel(shop, payment, "Charges cards through", "HTTPS")
    Rel(shop, mail, "Sends confirmations through", "SMTP")
```

- A person is a role, not a name or a team. Two roles with different rights are two persons.
- Say below the drawing what happens when an outside system does not answer, if a source tells.
- "Outside" means that this project cannot change it. A service of the same company can be outside too.

## container

**Shows** each part that is started or deployed on its own, and each place that keeps data, with its technology.
**Leaves out** the modules inside a part.

```mermaid
C4Container
    title Parts of the shop
    Person(customer, "Customer", "Orders and pays online")
    Person(clerk, "Warehouse clerk", "Packs and ships orders")
    System_Boundary(shop, "Shop") {
        Container(web, "Web app", "TypeScript", "Shows products, cart and orders")
        Container(api, "Order API", "Python", "Decides about orders and stock")
        ContainerDb(db, "Database", "PostgreSQL", "Keeps products, stock and orders")
    }
    System_Ext(payment, "Payment provider", "Charges cards")
    System_Ext(mail, "Mail service", "Delivers emails")
    Rel(customer, web, "Places orders in", "HTTPS")
    Rel(clerk, web, "Marks orders as shipped in", "HTTPS")
    Rel(web, api, "Sends orders to", "JSON over HTTPS")
    Rel(api, db, "Reads and writes orders in", "SQL")
    Rel(api, payment, "Charges cards through", "HTTPS")
    Rel(api, mail, "Sends confirmations through", "SMTP")
```

- A library, a class or a folder is not a container, however important it is. The test: can it be started, stopped or
  replaced alone?
- A message broker drawn as one box hides who talks to whom. Draw each queue or topic by its name.
- Draw an arrow from the part that starts the exchange. For an exchange in both directions, name what each one sends.
- What this drawing cannot say belongs into the rules: which part may not talk to which, and who alone writes which data.

## data

**Shows** the things the system keeps, how many of one belong to another, and the few attributes that carry a rule.
**Leaves out** the other columns, indexes and types that only the database needs.

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_LINE : contains
    PRODUCT ||--o{ ORDER_LINE : "is ordered in"
    ORDER {
        string number PK
        string stage
        decimal total
    }
    PRODUCT {
        string code PK
        int in_stock
    }
```

| Sign | Means |
|---|---|
| `\|\|--\|\|` | one to one |
| `\|\|--o{` | one to any number, none included |
| `\|\|--\|{` | one to at least one |
| `}o--o{` | many to many. Usually a thing of its own is missing in between, such as ORDER_LINE |

- Read each line aloud in both directions: "An order belongs to one customer; a customer can have no order." If you cannot
  say whether none is allowed, that is an open question.
- At most eight attributes for one thing. The terminal drops the rest.
- Money needs a currency and a way of rounding, a time needs a time zone. A source has to say which.

## flow

**Shows** one flow from what starts it to each way it can end, with every branch.
**Leaves out** which function or class does a step.

```mermaid
flowchart TD
    start([Customer confirms the order]) --> stock{Everything in stock?}
    stock -->|no| refused([Order refused, nothing charged])
    stock -->|yes| reserve[Reserve the items for 15 minutes]
    reserve --> pay{Payment accepted?}
    pay -->|yes| paid([Order is Paid])
    pay -->|no, or no answer| release[Release the items]
    release --> cancelled([Order is Cancelled])
```

- `([text])` is a start or an end, `[text]` a step, `{text?}` a question. Every arrow that leaves a question has its answer
  on it, and the answers cover every case, "no answer" too.
- Every path reaches an end. A path that stops in the middle is a missing decision.
- Look at each step for these: it fails, it is done twice, two people do it at once, somebody without permission tries,
  the input is empty or far too large. Draw those that change what happens, and put the others into the table of failures.
- The example under the drawing uses real values: "One lamp is left. Anna and Ben confirm at the same moment. Anna's order is
  Paid, Ben sees 'sold out' and is not charged." Such an example becomes a scenario of the spec, and then a test.

## sequence

**Shows** who calls whom, in which order, and who waits, for one flow.
**Leaves out** calls inside one part, unless a rule depends on their order.

```mermaid
sequenceDiagram
    actor C as Customer
    participant W as Web app
    participant A as Order API
    participant P as Payment provider
    C->>W: Confirms the order
    W->>A: Place order
    A->>P: Charge the card
    alt accepted
        P-->>A: Payment reference
        A-->>W: Order is Paid
    else declined, or no answer in 10 seconds
        A->>A: Release the items
        A-->>W: Order is Cancelled
    end
```

- `->>` is a call, `-->>` its answer, `-)` a message nobody waits for. `alt` and `else` hold the branches, `opt` something
  that happens only sometimes, `loop` a repetition. Each of them is closed with `end`.
- The participants have the names they have in the container drawing.
- For each call to another system, say how long the caller waits and what it does then. If it tries again, say whether
  the other side can receive the same request twice without harm.

## state

**Shows** every stage one thing can be in, and what moves it from one to the next.
**Leaves out** what the parts do along the way; that is the flow.

```mermaid
stateDiagram-v2
    [*] --> New: placed
    New --> Paid: paid
    New --> Cancelled: declined
    Paid --> Shipped: shipped
    Shipped --> [*]
    Cancelled --> [*]
```

| From | To | When | Done by |
|---|---|---|---|
| New | Paid | The payment provider accepts | Order API |
| New | Cancelled | The payment is declined, or there is no answer in 10 seconds | Order API |
| Paid | Shipped | The clerk marks the order as shipped | Order API |

- One or two words on each arrow, the full condition in the table. The terminal cuts off long words beside a branch.
- A change that is not drawn is forbidden. Say so, and name the ones somebody will ask for, such as cancelling a paid order.
- For each stage, ask of the sources what happens if nothing more comes. A thing that can wait for ever is an open question.
