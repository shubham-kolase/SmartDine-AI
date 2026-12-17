
import os
import streamlit_authenticator as stauth
import streamlit as st
import pandas as pd
import plotly.express as px

from db import init, query, execute, checkout, totals, roundint
from invoice import invoice
from analytics import assistant, context
from forecasting import render_forecast
from styles import apply_styles


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="SmartDine AI",
    page_icon="🍽️",
    layout="wide"
)

apply_styles()

init()


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def config(k, d=""):
    try:
        return st.secrets.get(k, os.getenv(k, d))
    except Exception:
        return os.getenv(k, d)


def money(n):
    return f"₹{n / 100:,.2f}"


# ==================================================
# PERSISTENT LOGIN AUTHENTICATION
# ==================================================

demo_email = str(
    config(
        "DEMO_EMAIL",
        "admin@smartdine.demo"
    )
).strip().lower()

password_hash = config("DEMO_PASSWORD_HASH")
cookie_key = config("COOKIE_KEY")

# Validate authentication configuration
if not password_hash or not cookie_key:

    st.error(
        "Authentication configuration is missing. "
        "Please configure application secrets."
    )

    st.stop()


# Authentication credentials
credentials = {
    "usernames": {
        demo_email: {
            "email": demo_email,
            "first_name": "Restaurant",
            "last_name": "Admin",
            "password": password_hash,
            "roles": ["admin"]
        }
    }
}


# Initialize persistent authentication
authenticator = stauth.Authenticate(
    credentials=credentials,
    cookie_name="smartdine_auth_v2",
    cookie_key=cookie_key,
    cookie_expiry_days=8 / 24,
    auto_hash=False
)
# Login page
if not st.session_state.get("authentication_status"):

    st.title("🍽️ SmartDine AI")

    st.caption(
        "Smart restaurant billing and business intelligence"
    )


# Login widget and cookie-based reauthentication
authenticator.login(
    location="main",
    fields={
        "Form name": "Restaurant Login",
        "Username": "Email",
        "Password": "Password",
        "Login": "Sign in"
    }
)


# Verify authentication status
auth_status = st.session_state.get(
    "authentication_status"
)

if auth_status is False:

    st.error("Invalid email or password.")
    st.stop()

elif auth_status is None:

    st.info("Please sign in to access SmartDine AI.")
    st.stop()

# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("🍽️ SmartDine AI")

st.sidebar.caption("Restaurant Management System")

st.sidebar.success("Welcome, Restaurant Admin")

page = st.sidebar.radio(
    "Workspace",
    [
        "Dashboard",
        "New bill",
        "Menu & inventory",
        "Bill history",
        "AI insights"
    ]
)

st.sidebar.divider()

st.sidebar.caption("Demo restaurant • INR")


# Clear business session data during logout
def clear_business_session(data=None):

    keys = [
        "cart",
        "last_bill",
        "ai_answer",
        "ai_offline",
        "ai_answer_mode",
        "business_question",
        "forecast_mode",
        "auth"
    ]

    for key in keys:
        st.session_state.pop(key, None)


# Secure logout and cookie removal
authenticator.logout(
    button_name="Sign out",
    location="sidebar",
    callback=clear_business_session
)

if not st.session_state.get("authentication_status"):
    st.rerun()


st.title(page)


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.caption(
        "Monitor your restaurant's sales, inventory "
        "and business performance."
    )

    s = context()

    a, b, c, d = st.columns(4)

    a.metric(
        "Total revenue",
        f"₹{s['sales']['revenue']:,.2f}"
    )

    b.metric(
        "Completed bills",
        s["sales"]["bills"]
    )

    c.metric(
        "Menu items",
        len(query(
            "SELECT id FROM menu WHERE active=1"
        ))
    )

    d.metric(
        "Low stock",
        len(s["low_stock"])
    )

    daily = pd.DataFrame(query("""
        SELECT substr(created, 1, 10) AS day,
               SUM(total)/100.0 AS revenue
        FROM bills
        GROUP BY day
        ORDER BY day
    """))

    top = pd.DataFrame(s["popular"])

    a, b = st.columns(2)

    with a:

        st.subheader("Daily revenue")

        if not daily.empty:

            fig = px.bar(
                daily,
                x="day",
                y="revenue",
                labels={
                    "day": "Date",
                    "revenue": "Revenue (INR)"
                },
                color_discrete_sequence=["#0D9488"]
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.info("Create a bill to see revenue.")

    with b:

        st.subheader("Popular dishes")

        if not top.empty:

            fig = px.bar(
                top,
                x="name",
                y="units",
                labels={
                    "name": "Dish",
                    "units": "Units sold"
                },
                color_discrete_sequence=["#0D9488"]
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.info("No sales recorded.")

    st.subheader("Recent bills")

    recent_bills = query("""
        SELECT id,
               created,
               customer,
               payment,
               total/100.0 AS total_INR
        FROM bills
        ORDER BY created DESC
        LIMIT 10
    """)

    st.dataframe(
        pd.DataFrame(recent_bills),
        use_container_width=True,
        hide_index=True
    )


# ==================================================
# NEW BILL
# ==================================================

elif page == "New bill":

    st.caption(
        "Create customer orders and generate invoices."
    )

    cart = st.session_state.setdefault("cart", {})

    menu = query("""
        SELECT *
        FROM menu
        WHERE active=1
        ORDER BY category, name
    """)

    lookup = {
        r["id"]: r for r in menu
    }

    left, right = st.columns([3, 2])

    # Menu selection
    with left:

        st.subheader("Select dishes")

        search = st.text_input("Search dishes")

        cat = st.selectbox(
            "Category",
            ["All"] + sorted({
                r["category"] for r in menu
            })
        )

        filtered = [
            r for r in menu
            if search.lower() in r["name"].lower()
            and (
                cat == "All"
                or cat == r["category"]
            )
        ]

        if not filtered:

            st.info("No matching dishes found.")

        for r in filtered:

            a, b, c = st.columns([3, 2, 1])

            a.write(r["name"])

            b.write(
                f"{money(r['price'])} · "
                f"{r['stock']} left"
            )

            if c.button(
                "Add",
                key=f"add{r['id']}",
                disabled=(
                    cart.get(r["id"], 0) >= r["stock"]
                )
            ):

                cart[r["id"]] = (
                    cart.get(r["id"], 0) + 1
                )

                st.rerun()

    # Current order
    with right:

        st.subheader("Current order")

        sub = 0

        if not cart:

            st.info("Add dishes to create an order.")

        for i, q in list(cart.items()):

            if i not in lookup:

                del cart[i]
                continue

            r = lookup[i]

            a, b, c = st.columns([3, 1, 1])

            a.write(
                f"{r['name']} × {q}"
            )

            sub += r["price"] * q

            if b.button(
                "−",
                key=f"minus{i}"
            ):

                if q == 1:
                    del cart[i]
                else:
                    cart[i] -= 1

                st.rerun()

            if c.button(
                "×",
                key=f"remove{i}"
            ):

                del cart[i]
                st.rerun()

        st.divider()

        customer = st.text_input(
            "Customer",
            value="Walk-in"
        )

        mode = st.radio(
            "Order type",
            ["Dine-in", "Takeaway"],
            horizontal=True
        )

        if mode == "Dine-in":

            table = st.selectbox(
                "Table",
                [str(i) for i in range(1, 13)]
            )

        else:

            table = "N/A"

        payment = st.selectbox(
            "Payment method",
            ["Cash", "UPI", "Card"]
        )

        discount = st.number_input(
            "Discount %",
            min_value=0,
            max_value=100,
            value=0
        )

        tax = st.number_input(
            "Demo tax %",
            min_value=0,
            max_value=100,
            value=5
        )

        s, d, t, total = totals(
            sub,
            discount,
            tax
        )

        st.write(f"Subtotal: {money(s)}")
        st.write(f"Discount: {money(d)}")
        st.write(f"Tax: {money(t)}")

        st.metric(
            "Amount payable",
            money(total)
        )

        st.caption(
            "Payment method is recorded for billing. "
            "No online payment is processed."
        )

        if st.button(
            "Confirm payment & create bill",
            type="primary",
            disabled=not cart
        ):

            try:

                st.session_state.last_bill = checkout(
                    cart,
                    customer,
                    table,
                    mode,
                    payment,
                    discount,
                    tax
                )

                cart.clear()

                st.rerun()

            except Exception as e:

                st.error(str(e))

        # Download last completed invoice
        if st.session_state.get("last_bill"):

            bid = st.session_state.last_bill

            st.success(
                f"Last completed invoice: {bid}"
            )

            st.download_button(
                "Download invoice PDF",
                invoice(bid),
                f"{bid}.pdf",
                "application/pdf"
            )


# ==================================================
# MENU AND INVENTORY
# ==================================================

elif page == "Menu & inventory":

    st.caption(
        "Manage restaurant dishes, pricing "
        "and available stock."
    )

    rows = query("""
        SELECT *
        FROM menu
        ORDER BY name
    """)

    st.dataframe(
        pd.DataFrame([
            {
                **r,
                "price": r["price"] / 100
            }
            for r in rows
        ]),
        hide_index=True,
        use_container_width=True
    )

    # Add new dish
    with st.expander("➕ Add dish"):

        with st.form("addmenu"):

            n = st.text_input("Name")

            k = st.text_input("Category")

            p = st.number_input(
                "Price INR",
                min_value=1.0
            )

            s = st.number_input(
                "Stock",
                min_value=0,
                step=1
            )

            go = st.form_submit_button(
                "Save dish",
                type="primary"
            )

        if go:

            try:

                if not n.strip() or not k.strip():

                    raise ValueError(
                        "Name and category required."
                    )

                execute(
                    """
                    INSERT INTO menu(
                        name,
                        category,
                        price,
                        stock
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        n.strip(),
                        k.strip(),
                        roundint(p * 100),
                        s
                    )
                )

                st.rerun()

            except Exception as e:

                st.error(str(e))

    # Edit existing dish
    if rows:

        st.subheader("Edit dish")

        i = st.selectbox(
            "Select dish",
            [r["id"] for r in rows],
            format_func=lambda i: next(
                r["name"]
                for r in rows
                if r["id"] == i
            )
        )

        r = next(
            r for r in rows
            if r["id"] == i
        )

        with st.form(f"edit{i}"):

            n = st.text_input(
                "Name",
                r["name"]
            )

            k = st.text_input(
                "Category",
                r["category"]
            )

            p = st.number_input(
                "Price INR",
                min_value=0.01,
                value=r["price"] / 100
            )

            s = st.number_input(
                "Available units",
                min_value=0,
                value=r["stock"]
            )

            active = st.checkbox(
                "Available for sale",
                bool(r["active"])
            )

            go = st.form_submit_button(
                "Update",
                type="primary"
            )

        if go:

            try:

                if not n.strip() or not k.strip():

                    raise ValueError(
                        "Name and category required."
                    )

                execute(
                    """
                    UPDATE menu
                    SET name=?,
                        category=?,
                        price=?,
                        stock=?,
                        active=?
                    WHERE id=?
                    """,
                    (
                        n.strip(),
                        k.strip(),
                        roundint(p * 100),
                        s,
                        int(active),
                        i
                    )
                )

                st.rerun()

            except Exception as e:

                st.error(str(e))


# ==================================================
# BILL HISTORY
# ==================================================

elif page == "Bill history":

    st.caption(
        "View previous transactions and download invoices."
    )

    search = st.text_input(
        "Search invoice or customer"
    )

    rows = query(
        """
        SELECT id,
               created,
               customer,
               mode,
               payment,
               total/100.0 AS total_INR
        FROM bills
        WHERE id LIKE ?
           OR customer LIKE ?
        ORDER BY created DESC
        """,
        (
            "%" + search + "%",
            "%" + search + "%"
        )
    )

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    if rows:

        st.download_button(
            "Export CSV",
            df.to_csv(index=False),
            "sales.csv",
            "text/csv"
        )

        st.subheader("Invoice details")

        bid = st.selectbox(
            "Select invoice",
            [r["id"] for r in rows]
        )

        items = query(
            """
            SELECT name,
                   qty,
                   price/100.0 AS unit_INR
            FROM lines
            WHERE bill_id=?
            """,
            (bid,)
        )

        st.dataframe(
            pd.DataFrame(items),
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download PDF",
            invoice(bid),
            f"{bid}.pdf",
            "application/pdf"
        )

    else:

        st.info("No matching invoices found.")


# ==================================================
# AI INSIGHTS
# ==================================================

elif page == "AI insights":

    st.caption(
        "Get intelligent insights to improve your "
        "restaurant performance."
    )

    st.subheader("🤖 Business assistant")

    key = config("GROQ_API_KEY")

    if key:

        st.caption("🟢 AI assistant configured")

    else:

        st.caption("🟡 Offline analytics mode")

    # Business-friendly example questions
    with st.expander("💡 Example questions"):

        st.markdown("""
        - What is my total restaurant revenue?
        - Which dishes are selling the most?
        - Which items need restocking?
        - Predict revenue for the next seven days.
        - Which day has the highest predicted revenue?
        - How can I increase restaurant revenue?
        - Suggest strategies to improve restaurant sales.
        """)

    # Question input - outside the expander
    q = st.text_input(
        "Ask SmartDine AI",
        placeholder=(
            "Example: How is my restaurant performing?"
        ),
        key="business_question"
    )

    # Analyze button
    if st.button(
        "✨ Analyze",
        type="primary",
        disabled=not q.strip()
    ):

        with st.spinner(
            "Analyzing your restaurant data..."
        ):

            try:

                st.session_state["ai_answer"] = assistant(
                    q,
                    key
                )

                st.session_state["ai_offline"] = (
                    not bool(key)
                )

                st.session_state["ai_answer_mode"] = (
                    st.session_state.get(
                        "forecast_mode",
                        "Demo historical sales"
                    )
                )

            except Exception:

                st.session_state["ai_offline"] = True

                try:

                    st.session_state["ai_answer"] = assistant(
                        q,
                        ""
                    )

                except Exception:

                    st.session_state["ai_answer"] = (
                        "Unable to analyze data right now. "
                        "Please try again."
                    )

                st.session_state["ai_answer_mode"] = (
                    st.session_state.get(
                        "forecast_mode",
                        "Demo historical sales"
                    )
                )

    # Avoid displaying an outdated response when
    # the forecasting data source has changed
    current_mode = st.session_state.get(
        "forecast_mode",
        "Demo historical sales"
    )

    if (
        st.session_state.get("ai_answer")
        and st.session_state.get("ai_answer_mode")
        != current_mode
    ):

        st.session_state.pop("ai_answer", None)
        st.session_state.pop("ai_offline", None)
        st.session_state.pop("ai_answer_mode", None)

    # Display AI response
    if st.session_state.get("ai_answer"):

        if st.session_state.get("ai_offline"):

            st.warning("Using offline analytics.")

        with st.container(border=True):

            st.markdown("### SmartDine AI Response")

            st.markdown(
                st.session_state["ai_answer"]
            )

        if st.button("Clear response"):

            st.session_state.pop("ai_answer", None)
            st.session_state.pop("ai_offline", None)
            st.session_state.pop("ai_answer_mode", None)

            st.rerun()

    # Revenue forecasting
    st.divider()

    render_forecast()
