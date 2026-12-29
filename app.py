from flask import Flask, render_template_string, request, jsonify
import sqlite3
import json
from datetime import datetime

app = Flask(__name__)

MENU = [
    {
        "id": 1,
        "name": "Spicy Shrimp Rice",
        "category": "Rice",
        "price": 89,
        "image": "https://images.unsplash.com/photo-1559847844-5315695dadae?w=600&q=85"
    },
    {
        "id": 2,
        "name": "Garlic Rice Bowl",
        "category": "Rice",
        "price": 79,
        "image": "https://images.unsplash.com/photo-1516684732162-798a0062be99?w=600&q=85"
    },
    {
        "id": 3,
        "name": "Seafood Noodles",
        "category": "Noodles",
        "price": 109,
        "image": "https://images.unsplash.com/photo-1563379926898-05f4575a45d8?w=600&q=85"
    },
    {
        "id": 4,
        "name": "Beef Tacos",
        "category": "Snacks",
        "price": 84,
        "image": "https://images.unsplash.com/photo-1565299585323-38d6b0865b47?w=600&q=85"
    },
    {
        "id": 5,
        "name": "Crispy Chicken",
        "category": "Snacks",
        "price": 99,
        "image": "https://images.unsplash.com/photo-1569058242253-92a9c755a0ec?w=600&q=85"
    },
    {
        "id": 6,
        "name": "Chicken Pasta",
        "category": "Pasta",
        "price": 94,
        "image": "https://images.unsplash.com/photo-1551183053-bf91a1d81141?w=600&q=85"
    },
    {
        "id": 7,
        "name": "Veggie Bowl",
        "category": "Vegetarian",
        "price": 74,
        "image": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=600&q=85"
    },
    {
        "id": 8,
        "name": "Cafe Tea",
        "category": "Drinks",
        "price": 29,
        "image": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=600&q=85"
    },
    {
        "id": 9,
        "name": "Chocolate Cake",
        "category": "Dessert",
        "price": 34,
        "image": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600&q=85"
    }
]


def get_db():
    conn = sqlite3.connect("campus.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer TEXT NOT NULL,
                service TEXT NOT NULL,
                items TEXT NOT NULL,
                total REAL NOT NULL,
                status TEXT NOT NULL,
                created TEXT NOT NULL
            )
        """)


@app.get("/")
def home():
    return render_template_string(PAGE, menu=MENU)


@app.get("/orders")
def get_orders():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT 50"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.post("/orders")
def place_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid order"), 400

    items = data.get("items", [])
    if not isinstance(items, list) or not items:
        return jsonify(error="Your cart is empty"), 400

    catalog = {item["id"]: item for item in MENU}
    clean_items = []
    subtotal = 0

    for item in items:
        if not isinstance(item, dict):
            return jsonify(error="Invalid item"), 400

        item_id = item.get("id")
        qty = item.get("qty")

        if (
            type(item_id) is not int
            or item_id not in catalog
            or type(qty) is not int
            or not 1 <= qty <= 99
        ):
            return jsonify(error="Invalid quantity or item"), 400

        product = catalog[item_id]
        subtotal += product["price"] * qty

        clean_items.append({
            "name": product["name"],
            "qty": qty
        })

    service = data.get("service", "Dine in")

    if service not in ["Dine in", "Takeaway", "Delivery"]:
        return jsonify(error="Invalid service"), 400

    customer = str(data.get("customer", "")).strip()[:80] or "Guest"
    promo = str(data.get("promo", "")).strip().upper()

    if promo not in ["", "CAMPUS5"]:
        return jsonify(error="Invalid promo code"), 400

    discount = round(subtotal * 0.05, 2) if promo else 0
    tax = round((subtotal - discount) * 0.05, 2)
    total = round(subtotal - discount + tax, 2)

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO orders
            (customer, service, items, total, status, created)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer,
            service,
            json.dumps(clean_items),
            total,
            "Cooking",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))

        order_id = cursor.lastrowid

    return jsonify(id=order_id, total=total), 201


@app.patch("/orders/<int:order_id>")
def update_order(order_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if status not in [
        "Cooking", "Ready to serve", "Completed", "Cancelled"
    ]:
        return jsonify(error="Invalid status"), 400

    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id)
        )

        if cursor.rowcount == 0:
            return jsonify(error="Order not found"), 404

    return jsonify(ok=True)


PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Campus Cravings</title>

<style>
* {
    box-sizing: border-box;
}

:root {
    --primary: #f06432;
    --green: #254f40;
    --background: #f5f5ef;
    --surface: #fffefa;
    --text: #242822;
    --muted: #73786f;
    --border: #e2e5dc;
}

body {
    margin: 0;
    background: var(--background);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont,
                 "Segoe UI", sans-serif;
}

button, input, select {
    font: inherit;
}

button {
    cursor: pointer;
}

button, input, select {
    border-radius: 10px;
}

.app {
    display: grid;
    grid-template-columns: 190px minmax(0, 1fr);
    min-height: 100vh;
}

.sidebar {
    background: var(--surface);
    border-right: 1px solid var(--border);
    padding: 25px 15px;
    position: sticky;
    top: 0;
    height: 100vh;
}

.brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 22px;
    font-weight: 800;
    letter-spacing: -1px;
    line-height: 1.1;
    margin-bottom: 45px;
}

.logo {
    background: var(--primary);
    color: white;
    border-radius: 15px;
    width: 45px;
    height: 45px;
    display: grid;
    place-items: center;
    font-size: 25px;
}

.label {
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 1.5px;
    color: var(--muted);
}

.nav {
    display: block;
    width: 100%;
    text-align: left;
    border: 0;
    background: transparent;
    padding: 14px 10px;
    margin-top: 8px;
    font-weight: 600;
    color: var(--muted);
}

.nav.active {
    background: #ffe7db;
    color: #a83e18;
}

main {
    padding: 25px;
    min-width: 0;
}

.header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 22px;
}

h1, h2, h3, p {
    margin: 0;
}

h1 {
    font-size: 34px;
    letter-spacing: -1.8px;
}

h2 {
    font-size: 23px;
    letter-spacing: -0.8px;
}

.open {
    border-radius: 30px;
    background: #e3efdf;
    color: var(--green);
    padding: 9px 14px;
    font-size: 12px;
    font-weight: 700;
}

.workspace {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 300px;
    gap: 20px;
    align-items: start;
}

.hero {
    border-radius: 20px;
    min-height: 180px;
    padding: 26px;
    display: flex;
    align-items: center;
    color: white;
    background:
      linear-gradient(90deg, #234c3c 0%,
      #234c3cf0 38%, #234c3c30 100%),
      url("https://images.unsplash.com/photo-1559847844-5315695dadae?w=1000&q=85")
      center / cover;
}

.hero h2 {
    font-size: clamp(28px, 3vw, 43px);
    letter-spacing: -1.8px;
    margin: 7px 0;
}

.hero .label {
    color: #c5e6be;
}

.hero p {
    color: #e2ede0;
}

.section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin: 24px 0 12px;
}

.search, input, select {
    border: 1px solid var(--border);
    background: var(--surface);
    padding: 10px;
    color: var(--text);
    min-width: 0;
}

.categories {
    display: flex;
    gap: 7px;
    overflow-x: auto;
    padding-bottom: 12px;
}

.category {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--muted);
    padding: 8px 15px;
    border-radius: 25px;
    white-space: nowrap;
}

.category.active {
    background: var(--green);
    color: white;
}

.products {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 13px;
}

.card, .cart, .queue-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    overflow: hidden;
}

.card {
    display: flex;
    flex-direction: column;
}

.card img {
    width: 100%;
    height: clamp(115px, 13vw, 200px);
    object-fit: cover;
}

.card-body {
    padding: 12px;
    display: flex;
    flex-direction: column;
    flex: 1;
    gap: 8px;
}

.tag {
    align-self: flex-start;
    background: #e7f0e4;
    color: var(--green);
    padding: 4px 9px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 650;
}

.price {
    color: var(--muted);
    font-size: 14px;
}

.add {
    border: 1px solid #f4c7b5;
    background: #fff1e8;
    color: #a33c18;
    padding: 10px;
    font-weight: 700;
    margin-top: auto;
}

.add:hover, .primary:hover {
    background: #d94c20;
    color: white;
}

.cart {
    padding: 18px;
    position: sticky;
    top: 15px;
}

.service {
    display: flex;
    gap: 4px;
    margin: 16px 0;
    background: #f0f1e9;
    padding: 4px;
    border-radius: 12px;
}

.service button {
    flex: 1;
    border: 0;
    background: transparent;
    padding: 9px 4px;
    font-size: 12px;
}

.service button.active {
    background: var(--green);
    color: white;
}

.full {
    width: 100%;
}

.cart-item {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 0;
    border-bottom: 1px solid var(--border);
}

.cart-item img {
    width: 45px;
    height: 45px;
    border-radius: 10px;
    object-fit: cover;
}

.item-name {
    flex: 1;
    font-weight: 650;
    font-size: 13px;
}

.step {
    display: flex;
    align-items: center;
    gap: 6px;
}

.step button {
    border: 1px solid var(--border);
    background: var(--surface);
    width: 25px;
    height: 25px;
    padding: 0;
}

.totals {
    background: #f0f2e9;
    padding: 14px;
    border-radius: 12px;
    margin: 15px 0;
}

.total-row {
    display: flex;
    justify-content: space-between;
    color: var(--muted);
    font-size: 13px;
    margin: 7px 0;
}

.grand {
    border-top: 1px solid var(--border);
    padding-top: 12px;
    color: var(--text);
    font-size: 18px;
    font-weight: 750;
}

.primary {
    background: var(--primary);
    color: white;
    border: 0;
    padding: 13px;
    font-weight: 750;
}

.primary:disabled {
    opacity: .55;
    cursor: not-allowed;
}

.queue {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 9px;
}

.queue-card {
    padding: 12px;
}

.badge {
    display: inline-block;
    background: #f6e7c9;
    color: #80550d;
    font-size: 11px;
    font-weight: 700;
    padding: 5px 8px;
    border-radius: 20px;
    margin: 5px 0;
}

.muted {
    color: var(--muted);
    font-size: 13px;
}

.link {
    border: 0;
    background: transparent;
    color: #a83e18;
    font-weight: 700;
}

#notice {
    color: var(--green);
    font-size: 13px;
    margin: 10px 0;
}

dialog {
    width: min(550px, 94vw);
    max-height: 85vh;
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 20px;
    background: var(--surface);
}

dialog::backdrop {
    background: #18271d66;
}

.history-row {
    border-bottom: 1px solid var(--border);
    padding: 14px 0;
    display: flex;
    justify-content: space-between;
    gap: 8px;
}

.mobile-cart {
    display: none;
}

@media (max-width: 1100px) {
    .app {
        grid-template-columns: 70px minmax(0, 1fr);
    }

    .brand span, .sidebar .label, .nav-text {
        display: none;
    }

    .workspace {
        grid-template-columns: minmax(0, 1fr) 265px;
        gap: 13px;
    }

    main {
        padding: 16px;
    }
}

@media (max-width: 820px) {
    .workspace {
        grid-template-columns: 1fr;
    }

    .cart {
        position: static;
    }

    .mobile-cart {
        display: block;
        position: fixed;
        bottom: 12px;
        right: 12px;
        border: 0;
        background: var(--green);
        color: white;
        padding: 12px 18px;
        border-radius: 25px;
        z-index: 5;
    }

    body {
        padding-bottom: 55px;
    }
}

@media (max-width: 550px) {
    .app {
        display: block;
    }

    .sidebar {
        height: auto;
        position: static;
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px;
    }

    .brand {
        margin: 0;
    }

    .nav {
        width: auto;
        margin: 0;
    }

    .products {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .queue {
        grid-template-columns: 1fr;
    }

    .hero {
        min-height: 145px;
        padding: 18px;
    }

    .search {
        width: 135px;
    }
}
</style>
</head>

<body>

<div class="app">

<aside class="sidebar">
    <div class="brand">
        <div class="logo">🍜</div>
        <span>Campus<br>Cravings</span>
    </div>

    <div class="label">WORKSPACE</div>

    <button class="nav active" onclick="goHome()">
        ▦ <span class="nav-text">Food counter</span>
    </button>

    <button class="nav" onclick="showHistory()">
        ▤ <span class="nav-text">Order history</span>
    </button>
</aside>

<main>

<header class="header">
    <div>
        <div class="label">CAMPUS CAFETERIA</div>
        <h1>Food counter</h1>
    </div>
    <div class="open">● Counter open</div>
</header>

<div class="workspace">

<section>

<div class="hero">
    <div>
        <div class="label">CAMPUS CRAVINGS</div>
        <h2>Good food, fast orders.</h2>
        <p>Fresh campus favorites, ready to order.</p>
    </div>
</div>

<div class="section-head">
    <div>
        <div class="label">LIVE ACTIVITY</div>
        <h2>Order queue</h2>
    </div>

    <button class="link" onclick="showHistory()">
        View all →
    </button>
</div>

<div id="queue" class="queue"></div>

<div class="section-head">
    <div>
        <div class="label">EXPLORE THE MENU</div>
        <h2>Food menu</h2>
    </div>

    <input
        class="search"
        id="search"
        placeholder="Search food..."
        oninput="renderMenu()"
    >
</div>

<div id="categories" class="categories"></div>
<div id="products" class="products"></div>

</section>

<aside class="cart" id="cartPanel">

<div class="label">CHECKOUT</div>
<h2>Current order</h2>

<div class="service" id="service">
    <button class="active" onclick="setService(this, 'Dine in')">
        Dine in
    </button>
    <button onclick="setService(this, 'Takeaway')">
        Takeaway
    </button>
    <button onclick="setService(this, 'Delivery')">
        Delivery
    </button>
</div>

<input
    id="customer"
    class="full"
    placeholder="Customer name"
>

<div class="section-head">
    <h3>Order items</h3>
    <button class="link" onclick="clearCart()">Clear</button>
</div>

<div id="cartItems"></div>

<div class="totals">
    <div class="total-row">
        <span>Subtotal</span>
        <strong id="subtotal">₹0</strong>
    </div>

    <div class="total-row">
        <span>Discount</span>
        <strong id="discount">₹0</strong>
    </div>

    <div class="total-row">
        <span>Tax (5%)</span>
        <strong id="tax">₹0</strong>
    </div>

    <div class="total-row grand">
        <span>Total</span>
        <span id="total">₹0</span>
    </div>
</div>

<div style="display:flex; gap:6px">
    <input
        id="promo"
        style="width:100%"
        placeholder="Promo code"
    >
    <button class="link" onclick="applyPromo()">Apply</button>
</div>

<div id="notice" role="status"></div>

<button
    class="primary full"
    id="checkout"
    onclick="placeOrder()"
>
    Place order →
</button>

<p class="muted" style="text-align:center; margin-top:9px">
    Local order recording
</p>

</aside>
</div>
</main>
</div>

<button class="mobile-cart" onclick="viewCart()">
    View cart · <span id="mobileCount">0</span>
</button>

<dialog id="history">
    <div class="section-head">
        <h2>Order history</h2>
        <button class="link"
          onclick="document.getElementById('history').close()">
          Close ✕
        </button>
    </div>
    <div id="historyList"></div>
</dialog>

<script>
const menu = {{ menu|tojson }};
const cart = new Map();

let category = "All";
let service = "Dine in";
let promo = "";

const $ = id => document.getElementById(id);

const money = n => "₹" + n.toFixed(2);

const escapeHTML = value =>
    String(value).replace(/[&<>"']/g, c => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[c]));

const categories = [
    "All",
    ...new Set(menu.map(item => item.category))
];

function renderCategories() {
    $("categories").innerHTML = "";

    categories.forEach(cat => {
        const btn = document.createElement("button");

        btn.className =
            "category " + (cat === category ? "active" : "");

        btn.textContent = cat;

        btn.onclick = () => {
            category = cat;
            renderCategories();
            renderMenu();
        };

        $("categories").appendChild(btn);
    });
}

function renderMenu() {
    const search = $("search").value.toLowerCase().trim();

    const filtered = menu.filter(item =>
        (category === "All" || item.category === category)
        && item.name.toLowerCase().includes(search)
    );

    $("products").innerHTML = filtered.map(item => `
        <article class="card">
            <img
                src="${item.image}"
                alt="${item.name}"
                loading="lazy"
            >

            <div class="card-body">
                <span class="tag">${item.category}</span>
                <h3>${item.name}</h3>
                <p class="price">${money(item.price)}</p>

                <button
                    class="add"
                    onclick="changeQty(${item.id}, 1)"
                >
                    + Add to order
                </button>
            </div>
        </article>
    `).join("") || "<p>No food found.</p>";
}

function changeQty(id, delta) {
    const qty = Math.min(
        99,
        Math.max(0, (cart.get(id) || 0) + delta)
    );

    if (qty === 0) {
        cart.delete(id);
    } else {
        cart.set(id, qty);
    }

    renderCart();
}

function calculate() {
    let subtotal = 0;

    cart.forEach((qty, id) => {
        const item = menu.find(p => p.id === id);
        subtotal += item.price * qty;
    });

    const discount = promo
        ? Math.round(subtotal * 5) / 100
        : 0;

    const tax =
        Math.round((subtotal - discount) * 5) / 100;

    const total = subtotal - discount + tax;

    return {subtotal, discount, tax, total};
}

function renderCart() {
    let html = "";
    let count = 0;

    cart.forEach((qty, id) => {
        const item = menu.find(p => p.id === id);
        count += qty;

        html += `
            <div class="cart-item">
                <img src="${item.image}" alt="">

                <div class="item-name">
                    ${item.name}
                    <div class="muted">
                        ${money(item.price * qty)}
                    </div>
                </div>

                <div class="step">
                    <button onclick="changeQty(${id}, -1)">
                        −
                    </button>
                    <span>${qty}</span>
                    <button onclick="changeQty(${id}, 1)">
                        +
                    </button>
                </div>
            </div>
        `;
    });

    $("cartItems").innerHTML = html ||
        '<p class="muted">Add a dish to start your order.</p>';

    const totals = calculate();

    $("subtotal").textContent = money(totals.subtotal);
    $("discount").textContent = money(totals.discount);
    $("tax").textContent = money(totals.tax);
    $("total").textContent = money(totals.total);
    $("mobileCount").textContent = count;
    $("checkout").disabled = cart.size === 0;
}

function setService(button, value) {
    service = value;

    document.querySelectorAll("#service button")
        .forEach(b => b.classList.remove("active"));

    button.classList.add("active");
}

function applyPromo() {
    const code = $("promo").value.trim().toUpperCase();

    promo = code === "CAMPUS5" ? code : "";

    $("notice").textContent = promo
        ? "5% discount applied."
        : code
            ? "Invalid promo code."
            : "Promo removed.";

    renderCart();
}

function clearCart() {
    cart.clear();
    promo = "";
    $("promo").value = "";
    $("notice").textContent = "";
    renderCart();
}

async function placeOrder() {
    if (!cart.size) return;

    $("checkout").disabled = true;

    const items = Array.from(
        cart.entries(),
        ([id, qty]) => ({id, qty})
    );

    try {
        const response = await fetch("/orders", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                customer: $("customer").value,
                service,
                items,
                promo
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Order failed");
        }

        clearCart();

        $("customer").value = "";

        $("notice").textContent =
            `Order #CC-${data.id} placed successfully.`;

        await loadOrders();

    } catch (error) {
        $("notice").textContent = error.message;

    } finally {
        renderCart();
    }
}

async function loadOrders() {
    try {
        const response = await fetch("/orders");

        if (!response.ok) {
            throw new Error("Could not load orders");
        }

        const orders = await response.json();

        $("queue").innerHTML = orders.slice(0, 3)
            .map(order => `
                <div class="queue-card">
                    <div class="muted">#CC-${order.id}</div>

                    <div class="badge">
                        ${escapeHTML(order.status)}
                    </div>

                    <h3>${escapeHTML(order.customer)}</h3>

                    <p class="muted">
                        ${escapeHTML(order.service)}
                    </p>

                    <strong>${money(order.total)}</strong>
                </div>
            `).join("") ||
            '<p class="muted">No orders yet.</p>';

        if (!$("history").open) {
            renderHistory(orders);
        }

    } catch (error) {
        $("queue").textContent =
            "Unable to load orders. Please refresh.";
    }
}

function renderHistory(orders) {
    $("historyList").innerHTML = orders.map(order => {
        const items = JSON.parse(order.items);

        const details = items.map(item =>
            `${escapeHTML(item.name)} × ${item.qty}`
        ).join(", ");

        const statuses = [
            "Cooking",
            "Ready to serve",
            "Completed",
            "Cancelled"
        ];

        return `
            <div class="history-row">
                <div>
                    <strong>
                        #CC-${order.id} ·
                        ${escapeHTML(order.customer)}
                    </strong>

                    <p class="muted">
                        ${details}
                    </p>

                    <p class="muted">
                        ${money(order.total)}
                    </p>
                </div>

                <select
                    onchange="updateStatus(
                        ${order.id}, this.value
                    )"
                >
                    ${statuses.map(status => `
                        <option
                            ${status === order.status
                              ? "selected" : ""}
                        >
                            ${status}
                        </option>
                    `).join("")}
                </select>
            </div>
        `;
    }).join("") ||
    '<p class="muted">No orders yet.</p>';
}

async function updateStatus(id, status) {
    try {
        const response = await fetch(`/orders/${id}`, {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({status})
        });

        if (!response.ok) {
            throw new Error("Update failed");
        }

        await loadOrders();

    } catch (error) {
        alert(error.message);
    }
}

async function showHistory() {
    const response = await fetch("/orders");
    const orders = await response.json();

    renderHistory(orders);
    $("history").showModal();
}

function goHome() {
    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}

function viewCart() {
    $("cartPanel").scrollIntoView({
        behavior: "smooth"
    });
}

renderCategories();
renderMenu();
renderCart();
loadOrders();

setInterval(() => {
    if (!$("history").open) {
        loadOrders();
    }
}, 20000);
</script>

</body>
</html>
"""


if __name__ == "__main__":
    init_db()
    app.run(debug=True)