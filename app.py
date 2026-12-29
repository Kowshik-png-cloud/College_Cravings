import streamlit as st
import pandas as pd
import sqlite3
import json

from datetime import datetime
from contextlib import closing
from html import escape


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Campus Cravings",
    page_icon="🍔",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #f8f7f2;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: #fffdf7;
    border-right: 1px solid #e4e2d9;
}

.hero {
    background: linear-gradient(120deg, #194c3c, #34745a);
    padding: 30px;
    border-radius: 22px;
    color: white;
    margin-bottom: 24px;
}

.hero h1 {
    color: white;
    font-size: 38px;
    margin: 0;
    letter-spacing: -1.5px;
}

.hero p {
    color: #e1efdf;
    font-size: 16px;
    margin-top: 8px;
    margin-bottom: 0;
}

.hero-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #c5e6be;
    margin-bottom: 8px;
}

.food-card {
    background: #ffffff;
    border: 1px solid #e4e2d9;
    border-radius: 20px;
    padding: 22px;
    margin-bottom: 10px;
    min-height: 200px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.05);
    transition: transform 0.2s ease;
}

.food-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 18px rgba(0,0,0,0.09);
}

.food-icon {
    font-size: 48px;
    margin-bottom: 8px;
    line-height: 1.3;
}

.food-name {
    font-size: 22px;
    font-weight: 750;
    color: #24392e;
    margin-bottom: 4px;
}

.food-category {
    font-size: 14px;
    color: #73786f;
    margin-bottom: 10px;
}

.food-price {
    font-size: 22px;
    font-weight: 700;
    color: #e65b2b;
    margin-bottom: 12px;
}

.available {
    display: inline-block;
    background: #e0f2df;
    color: #28623a;
    border-radius: 20px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}

.unavailable {
    display: inline-block;
    background: #ffe0db;
    color: #a43324;
    border-radius: 20px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}

[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border: 1px solid #e4e2d9;
    border-radius: 16px;
}

.stButton > button {
    border-radius: 12px;
    font-weight: 600;
}

.stButton > button[kind="primary"] {
    background: #ef6030;
    border-color: #ef6030;
    color: white;
}

.stButton > button[kind="primary"]:hover {
    background: #d84f21;
    border-color: #d84f21;
}

.bill-box {
    background: white;
    border: 1px solid #e4e2d9;
    border-radius: 16px;
    padding: 20px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# DATABASE
# ==================================================

DATABASE = "campus_cravings.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS foods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price REAL NOT NULL,
                    available INTEGER NOT NULL,
                    icon TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student TEXT NOT NULL,
                    items TEXT NOT NULL,
                    total REAL NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            count = conn.execute(
                "SELECT COUNT(*) FROM foods"
            ).fetchone()[0]

            if count == 0:

                foods = [
                    ("Chicken Biryani", "Meals", 120, 1, "🍗"),
                    ("Veg Biryani", "Meals", 90, 1, "🍚"),
                    ("Cheese Burger", "Snacks", 80, 1, "🍔"),
                    ("French Fries", "Snacks", 50, 1, "🍟"),
                    ("Pizza Slice", "Snacks", 70, 1, "🍕"),
                    ("Chicken Pasta", "Meals", 110, 1, "🍝"),
                    ("Veg Sandwich", "Snacks", 55, 1, "🥪"),
                    ("Masala Dosa", "Breakfast", 60, 1, "🥞"),
                    ("Idli", "Breakfast", 35, 1, "🍽️"),
                    ("Samosa", "Snacks", 20, 1, "🥟"),
                    ("Cold Coffee", "Drinks", 65, 1, "☕"),
                    ("Mango Juice", "Drinks", 45, 1, "🥭"),
                    ("Chocolate Brownie", "Dessert", 55, 1, "🍫"),
                    ("Ice Cream", "Dessert", 40, 0, "🍨")
                ]

                conn.executemany("""
                    INSERT INTO foods
                    (name, category, price, available, icon)
                    VALUES (?, ?, ?, ?, ?)
                """, foods)


def get_foods():

    with closing(get_connection()) as conn:

        return pd.read_sql_query(
            "SELECT * FROM foods ORDER BY id",
            conn
        )


def get_orders():

    with closing(get_connection()) as conn:

        return pd.read_sql_query(
            "SELECT * FROM orders ORDER BY id DESC",
            conn
        )


initialize_database()


# ==================================================
# SESSION STATE
# ==================================================

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "last_order" not in st.session_state:
    st.session_state.last_order = None

if "student_name" not in st.session_state:
    st.session_state.student_name = ""


# ==================================================
# CART FUNCTIONS
# ==================================================

def add_to_cart(food_id):

    cart = st.session_state.cart

    cart[food_id] = min(
        cart.get(food_id, 0) + 1,
        99
    )


def remove_from_cart(food_id):

    st.session_state.cart.pop(food_id, None)


def get_cart_details(foods):

    cart_items = []
    total = 0

    food_lookup = foods.set_index("id")

    for food_id, qty in st.session_state.cart.items():

        if food_id not in food_lookup.index:
            continue

        food = food_lookup.loc[food_id]

        price = float(food["price"])

        amount = round(price * qty, 2)

        cart_items.append({
            "id": int(food_id),
            "name": str(food["name"]),
            "price": price,
            "qty": int(qty),
            "amount": amount,
            "available": bool(food["available"])
        })

        total += amount

    return cart_items, round(total, 2)


# ==================================================
# ORDER FUNCTIONS
# ==================================================

def save_order(student, items):

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            verified_items = []
            total = 0

            for item in items:

                food = conn.execute("""
                    SELECT * FROM foods WHERE id = ?
                """, (item["id"],)).fetchone()

                if food is None or not food["available"]:
                    raise ValueError(
                        "An item is no longer available."
                    )

                qty = int(item["qty"])

                if not 1 <= qty <= 99:
                    raise ValueError("Invalid quantity.")

                price = float(food["price"])

                amount = round(price * qty, 2)

                verified_items.append({
                    "id": food["id"],
                    "name": food["name"],
                    "price": price,
                    "qty": qty,
                    "amount": amount
                })

                total += amount

            total = round(total, 2)

            created = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            cursor = conn.execute("""
                INSERT INTO orders
                (student, items, total, status, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                student,
                json.dumps(verified_items),
                total,
                "Preparing",
                created
            ))

            return {
                "id": cursor.lastrowid,
                "student": student,
                "items": verified_items,
                "total": total,
                "created_at": created
            }


def update_order_status(order_id, status):

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("""
                UPDATE orders
                SET status = ?
                WHERE id = ?
            """, (
                status,
                int(order_id)
            ))


# ==================================================
# BILL GENERATION
# ==================================================

def generate_bill(
    order_id,
    student,
    items,
    total,
    created_at
):

    lines = [
        "================================",
        "       CAMPUS CRAVINGS",
        "        CANTEEN RECEIPT",
        "================================",
        f"Order ID: CC-{order_id}",
        f"Student: {student}",
        f"Date: {created_at}",
        "--------------------------------"
    ]

    for item in items:

        lines.append(
            f"{item['name']} x {item['qty']}"
        )

        lines.append(
            f"    Rs. {item['amount']:.2f}"
        )

    lines.extend([
        "--------------------------------",
        f"TOTAL: Rs. {total:.2f}",
        "================================",
        "Thank you for ordering!",
        "================================"
    ])

    return "\n".join(lines)


# ==================================================
# LOAD DATA
# ==================================================

foods = get_foods()

orders = get_orders()


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.title("🍔 Campus Cravings")

    st.caption(
        "Smart Canteen Management"
    )

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "🍽️ Food Menu",
            "🛒 My Cart",
            "📦 Track Orders",
            "📊 Dashboard",
            "⚙️ Canteen Management"
        ]
    )

    st.divider()

    cart_count = sum(
        st.session_state.cart.values()
    )

    st.metric(
        "🛒 Cart items",
        cart_count
    )

    st.caption(
        "Campus Cravings • Canteen System"
    )


# ==================================================
# HEADER
# ==================================================

st.markdown(
    '<div class="hero">'
    '<div class="hero-label">SMART CANTEEN</div>'
    '<h1>🍔 Campus Cravings</h1>'
    '<p>Browse fresh campus favorites, '
    'place orders and track your food.</p>'
    '</div>',
    unsafe_allow_html=True
)


# ==================================================
# PAGE 1: FOOD MENU
# ==================================================

if page == "🍽️ Food Menu":

    st.subheader("🍽️ Explore Food Menu")

    search_col, category_col = st.columns(
        [2, 1]
    )

    with search_col:

        search = st.text_input(
            "🔍 Search food",
            placeholder="Search for burger, biryani..."
        )

    with category_col:

        categories = [
            "All Categories"
        ] + sorted(
            foods["category"].unique().tolist()
        )

        category = st.selectbox(
            "Food category",
            categories
        )

    available_only = st.checkbox(
        "Show available items only"
    )

    filtered = foods.copy()

    if search:

        filtered = filtered[
            filtered["name"].str.contains(
                search,
                case=False,
                regex=False,
                na=False
            )
        ]

    if category != "All Categories":

        filtered = filtered[
            filtered["category"] == category
        ]

    if available_only:

        filtered = filtered[
            filtered["available"] == 1
        ]

    st.caption(
        f"{len(filtered)} food items found"
    )

    if filtered.empty:

        st.info(
            "No food items found."
        )

    # Three food cards per row

    columns = st.columns(3)

    for index, (_, food) in enumerate(
        filtered.iterrows()
    ):

        with columns[index % 3]:

            available = bool(
                food["available"]
            )

            status_class = (
                "available"
                if available
                else "unavailable"
            )

            status_text = (
                "● Available"
                if available
                else "● Sold out"
            )

            # Fixed HTML rendering.
            # String concatenation prevents Markdown
            # from displaying the HTML as code.

            card_html = (
                '<div class="food-card">'

                f'<div class="food-icon">'
                f'{escape(str(food["icon"]))}'
                f'</div>'

                f'<div class="food-name">'
                f'{escape(str(food["name"]))}'
                f'</div>'

                f'<div class="food-category">'
                f'{escape(str(food["category"]))}'
                f'</div>'

                f'<div class="food-price">'
                f'₹{food["price"]:.2f}'
                f'</div>'

                f'<span class="{status_class}">'
                f'{status_text}'
                f'</span>'

                '</div>'
            )

            st.markdown(
                card_html,
                unsafe_allow_html=True
            )

            st.button(
                "➕ Add to Cart",
                key=f"add_{food['id']}",
                disabled=not available,
                type="primary",
                use_container_width=True,
                on_click=add_to_cart,
                args=(
                    int(food["id"]),
                )
            )


# ==================================================
# PAGE 2: SHOPPING CART
# ==================================================

elif page == "🛒 My Cart":

    st.subheader("🛒 Your Shopping Cart")

    cart_items, total = get_cart_details(
        foods
    )

    if not cart_items:

        st.info(
            "Your cart is empty. "
            "Add food from the menu."
        )

    else:

        cart_col, bill_col = st.columns(
            [2, 1]
        )

        with cart_col:

            for item in cart_items:

                with st.container(
                    border=True
                ):

                    st.markdown(
                        f"### {item['name']}"
                    )

                    st.caption(
                        f"₹{item['price']:.2f} per item"
                    )

                    qty = st.number_input(
                        "Quantity",
                        min_value=1,
                        max_value=99,
                        value=int(item["qty"]),
                        step=1,
                        key=f"qty_{item['id']}"
                    )

                    st.session_state.cart[
                        item["id"]
                    ] = int(qty)

                    amount = (
                        item["price"] * qty
                    )

                    st.write(
                        f"**Amount:** ₹{amount:.2f}"
                    )

                    st.button(
                        "🗑️ Remove",
                        key=f"remove_{item['id']}",
                        on_click=remove_from_cart,
                        args=(
                            item["id"],
                        )
                    )

        # Recalculate totals after quantity changes

        cart_items, total = get_cart_details(
            foods
        )

        with bill_col:

            st.subheader("🧾 Bill Summary")

            bill_df = pd.DataFrame(
                cart_items
            )[
                ["name", "qty", "amount"]
            ]

            bill_df = bill_df.rename(
                columns={
                    "name": "Food",
                    "qty": "Qty",
                    "amount": "Amount ₹"
                }
            )

            st.dataframe(
                bill_df,
                hide_index=True,
                use_container_width=True
            )

            st.metric(
                "Total Bill",
                f"₹{total:.2f}"
            )

            student = st.text_input(
                "Student name",
                key="student_name",
                placeholder="Enter your name"
            )

            unavailable = any(
                not item["available"]
                for item in cart_items
            )

            if unavailable:

                st.warning(
                    "An item is sold out. "
                    "Remove it before ordering."
                )

            if st.button(
                "✅ Place Order",
                type="primary",
                use_container_width=True,
                disabled=unavailable
            ):

                if not student.strip():

                    st.error(
                        "Enter your student name."
                    )

                else:

                    try:

                        order = save_order(
                            student.strip(),
                            cart_items
                        )

                        bill = generate_bill(
                            order["id"],
                            order["student"],
                            order["items"],
                            order["total"],
                            order["created_at"]
                        )

                        st.session_state.last_order = {
                            "id": order["id"],
                            "bill": bill
                        }

                        st.session_state.cart = {}

                        st.rerun()

                    except ValueError as error:

                        st.error(
                            str(error)
                        )

    # Show the latest receipt

    if st.session_state.last_order:

        last_order = (
            st.session_state.last_order
        )

        st.success(
            f"Order CC-{last_order['id']} "
            "placed successfully!"
        )

        st.code(
            last_order["bill"],
            language="text"
        )

        st.download_button(
            "⬇️ Download Bill",
            data=last_order["bill"],
            file_name=(
                f"bill_CC-{last_order['id']}.txt"
            ),
            mime="text/plain"
        )


# ==================================================
# PAGE 3: TRACK ORDERS
# ==================================================

elif page == "📦 Track Orders":

    st.subheader("📦 Track Your Order")

    order_number = st.number_input(
        "Enter Order ID",
        min_value=1,
        value=1,
        step=1
    )

    if st.button(
        "🔍 Track Order"
    ):

        current_orders = get_orders()

        result = current_orders[
            current_orders["id"] == order_number
        ]

        if result.empty:

            st.error(
                "Order not found."
            )

        else:

            order = result.iloc[0]

            st.markdown(
                f"### Order CC-{order['id']}"
            )

            st.write(
                f"**Student:** {order['student']}"
            )

            st.write(
                f"**Placed:** {order['created_at']}"
            )

            st.write(
                f"**Total:** ₹{order['total']:.2f}"
            )

            status = order["status"]

            if status == "Preparing":

                st.info(
                    "🍳 Your food is being prepared."
                )

                st.progress(40)

            elif status == "Ready":

                st.success(
                    "✅ Your food is ready to collect."
                )

                st.progress(80)

            elif status == "Completed":

                st.success(
                    "🎉 Order completed."
                )

                st.progress(100)

            else:

                st.error(
                    "This order was cancelled."
                )

            items = json.loads(
                order["items"]
            )

            item_df = pd.DataFrame(items)[
                ["name", "qty", "amount"]
            ]

            item_df = item_df.rename(
                columns={
                    "name": "Food",
                    "qty": "Quantity",
                    "amount": "Amount ₹"
                }
            )

            st.dataframe(
                item_df,
                hide_index=True,
                use_container_width=True
            )

            bill = generate_bill(
                int(order["id"]),
                order["student"],
                items,
                float(order["total"]),
                order["created_at"]
            )

            st.download_button(
                "⬇️ Download Receipt",
                data=bill,
                file_name=(
                    f"CC-{order_number}.txt"
                ),
                mime="text/plain"
            )

    st.caption(
        "Click Track Order again to refresh the status."
    )


# ==================================================
# PAGE 4: DASHBOARD
# ==================================================

elif page == "📊 Dashboard":

    st.subheader("📊 Canteen Dashboard")

    if orders.empty:

        st.info(
            "No orders yet. Place an order "
            "to see dashboard statistics."
        )

    else:

        valid_orders = orders[
            orders["status"] != "Cancelled"
        ].copy()

        total_orders = len(orders)

        total_sales = valid_orders[
            "total"
        ].sum()

        preparing = len(
            orders[
                orders["status"] == "Preparing"
            ]
        )

        ready = len(
            orders[
                orders["status"] == "Ready"
            ]
        )

        # Dashboard metrics

        m1, m2, m3, m4 = st.columns(
            4
        )

        m1.metric(
            "📦 Total Orders",
            total_orders
        )

        m2.metric(
            "💰 Sales Value",
            f"₹{total_sales:,.2f}"
        )

        m3.metric(
            "🍳 Preparing",
            preparing
        )

        m4.metric(
            "✅ Ready",
            ready
        )

        st.caption(
            "Sales value excludes cancelled orders "
            "and includes unpaid orders."
        )

        st.divider()

        # Daily sales chart

        st.markdown(
            "### 📈 Daily Sales"
        )

        sales = valid_orders.copy()

        sales["date"] = pd.to_datetime(
            sales["created_at"]
        ).dt.date

        daily_sales = sales.groupby(
            "date"
        )["total"].sum()

        if not daily_sales.empty:

            st.line_chart(
                daily_sales
            )

        else:

            st.info(
                "No sales data available."
            )

        st.divider()

        # Popular food items

        st.markdown(
            "### 🏆 Popular Food Items"
        )

        food_sales = []

        for _, order in valid_orders.iterrows():

            items = json.loads(
                order["items"]
            )

            for item in items:

                food_sales.append({
                    "Food": item["name"],
                    "Quantity": item["qty"],
                    "Revenue": item["amount"]
                })

        if food_sales:

            food_df = pd.DataFrame(
                food_sales
            )

            popular = food_df.groupby(
                "Food",
                as_index=False
            ).agg({
                "Quantity": "sum",
                "Revenue": "sum"
            })

            popular = popular.sort_values(
                "Quantity",
                ascending=False
            )

            st.bar_chart(
                popular.set_index(
                    "Food"
                )[["Quantity"]]
            )

            st.dataframe(
                popular,
                hide_index=True,
                use_container_width=True
            )

            st.success(
                "🏆 Most popular food: "
                + str(
                    popular.iloc[0]["Food"]
                )
            )

        else:

            st.info(
                "No popular food data yet."
            )

        # Order history

        st.divider()

        st.markdown(
            "### 📜 Order History"
        )

        history = orders[
            [
                "id",
                "student",
                "total",
                "status",
                "created_at"
            ]
        ].rename(
            columns={
                "id": "Order ID",
                "student": "Student",
                "total": "Amount ₹",
                "status": "Status",
                "created_at": "Date"
            }
        )

        st.dataframe(
            history,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "⬇️ Export Order History",
            data=history.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="campus_orders.csv",
            mime="text/csv"
        )


# ==================================================
# PAGE 5: CANTEEN MANAGEMENT
# ==================================================

elif page == "⚙️ Canteen Management":

    st.subheader(
        "⚙️ Canteen Management"
    )

    tab1, tab2, tab3 = st.tabs([
        "Food Availability",
        "Add Food",
        "Manage Orders"
    ])

    # ----------------------------------------------
    # EDIT FOOD DETAILS
    # ----------------------------------------------

    with tab1:

        st.markdown(
            "### Manage Food Items"
        )

        editable = foods[
            [
                "id",
                "name",
                "category",
                "price",
                "available"
            ]
        ].copy()

        editable["available"] = (
            editable["available"].astype(bool)
        )

        with st.form(
            "edit_foods"
        ):

            edited = st.data_editor(
                editable,
                disabled=["id"],
                hide_index=True,
                use_container_width=True,
                column_config={

                    "price": st.column_config.NumberColumn(
                        "Price ₹",
                        min_value=0.01,
                        format="₹%.2f"
                    ),

                    "available": st.column_config.CheckboxColumn(
                        "Available"
                    )

                }
            )

            save = st.form_submit_button(
                "💾 Save Changes",
                type="primary"
            )

        if save:

            invalid = (
                edited["name"].isna().any()
                or edited["category"].isna().any()
                or edited["price"].isna().any()
                or (edited["price"] <= 0).any()
                or edited["name"].astype(str).str.strip().eq("").any()
                or edited["category"].astype(str).str.strip().eq("").any()
            )

            if invalid:

                st.error(
                    "Enter valid food details."
                )

            else:

                with closing(
                    get_connection()
                ) as conn:

                    with conn:

                        for _, row in edited.iterrows():

                            conn.execute("""
                                UPDATE foods

                                SET name = ?,
                                    category = ?,
                                    price = ?,
                                    available = ?

                                WHERE id = ?
                            """, (
                                str(row["name"]).strip(),
                                str(row["category"]).strip(),
                                float(row["price"]),
                                int(row["available"]),
                                int(row["id"])
                            ))

                st.success(
                    "Food menu updated."
                )

    # ----------------------------------------------
    # ADD NEW FOOD
    # ----------------------------------------------

    with tab2:

        st.markdown(
            "### Add New Food"
        )

        with st.form(
            "new_food"
        ):

            name = st.text_input(
                "Food name"
            )

            category = st.selectbox(
                "Category",
                [
                    "Breakfast",
                    "Meals",
                    "Snacks",
                    "Drinks",
                    "Dessert"
                ]
            )

            price = st.number_input(
                "Price ₹",
                min_value=1.0,
                value=50.0,
                step=1.0
            )

            icon = st.text_input(
                "Food emoji",
                value="🍽️"
            )

            available = st.checkbox(
                "Available",
                value=True
            )

            submitted = st.form_submit_button(
                "➕ Add Food",
                type="primary"
            )

        if submitted:

            if not name.strip():

                st.error(
                    "Enter a food name."
                )

            else:

                with closing(
                    get_connection()
                ) as conn:

                    with conn:

                        conn.execute("""
                            INSERT INTO foods
                            (
                                name,
                                category,
                                price,
                                available,
                                icon
                            )

                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            name.strip(),
                            category,
                            price,
                            int(available),
                            icon
                        ))

                st.success(
                    "Food added successfully."
                )

    # ----------------------------------------------
    # MANAGE ORDER STATUS
    # ----------------------------------------------

    with tab3:

        st.markdown(
            "### Update Order Status"
        )

        if orders.empty:

            st.info(
                "No orders available."
            )

        else:

            order_id = st.selectbox(
                "Select Order",
                orders["id"].tolist(),
                format_func=lambda x: f"CC-{x}"
            )

            selected = orders[
                orders["id"] == order_id
            ].iloc[0]

            st.write(
                f"**Student:** {selected['student']}"
            )

            st.write(
                "**Current Status:** "
                f"{selected['status']}"
            )

            st.write(
                f"**Total:** ₹{selected['total']:.2f}"
            )

            item_df = pd.DataFrame(
                json.loads(selected["items"])
            )[
                ["name", "qty", "amount"]
            ]

            st.dataframe(
                item_df,
                hide_index=True,
                use_container_width=True
            )

            statuses = [
                "Preparing",
                "Ready",
                "Completed",
                "Cancelled"
            ]

            new_status = st.selectbox(
                "New Status",
                statuses,
                index=statuses.index(
                    selected["status"]
                )
            )

            if st.button(
                "💾 Update Status",
                type="primary"
            ):

                update_order_status(
                    order_id,
                    new_status
                )

                st.success(
                    "Order status updated."
                )

                st.rerun()


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "🍔 Campus Cravings | "
    "Smart Canteen Management | "
    "Built with Streamlit & Pandas"
)