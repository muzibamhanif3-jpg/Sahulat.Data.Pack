from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Sahulat | Service insights",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

INK = "#17332f"
MINT = "#b8e3cf"
GREEN = "#14866d"
CORAL = "#e27d60"
GOLD = "#e7b65c"
PALETTE = [GREEN, "#69b99b", GOLD, CORAL, "#7797cf", "#aa8ab9", "#e4a57b"]

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .stApp { background: #f5f7f4; }
      h1, h2, h3 { color: #17332f; font-family: 'Manrope', sans-serif; }
      .hero { padding: 1.3rem 1.55rem; border-radius: 20px; color: #f6fbf7;
        background: linear-gradient(115deg, #17332f 0%, #205849 62%, #388a70 100%); margin-bottom: 1rem; }
      .hero-kicker { color: #b8e3cf; font-size: .77rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
      .hero h1 { color: white; margin: .28rem 0; font-size: 2rem; }
      .hero p { color: #d4e8dd; margin: 0; }
      [data-testid="stMetric"] { background: white; border: 1px solid #e6ece6; border-radius: 15px; padding: 15px 17px; box-shadow: 0 4px 14px #17332f08; }
      [data-testid="stMetricLabel"] { color: #64766e; }
      [data-testid="stMetricValue"] { color: #17332f; font-family: 'Manrope', sans-serif; }
      div[data-testid="stTabs"] button { font-weight: 600; }
      .note { border-left: 4px solid #69b99b; padding: .8rem 1rem; background: #eaf4ee; border-radius: 0 12px 12px 0; color: #294d41; }
      .warn { border-left: 4px solid #e7b65c; padding: .8rem 1rem; background: #fff7e5; border-radius: 0 12px 12px 0; color: #66501d; }
    </style>
    """,
    unsafe_allow_html=True,
)


def normalize_area(series: pd.Series) -> pd.Series:
    values = series.astype("string").str.strip().str.title()
    return values.replace(
        {
            "Dha": "DHA",
            "Fb Area": "FB Area",
            "Gulshan-E-Iqbal": "Gulshan-e-Iqbal",
            "Gulistan-E-Johar": "Gulistan-e-Johar",
        }
    )


def normalize_status(series: pd.Series) -> pd.Series:
    values = series.astype("string").str.strip().str.lower()
    mapping = {
        "completed": "Completed",
        "pending": "Pending",
        "in progress": "In Progress",
        "cancelled": "Cancelled",
        "canceled": "Cancelled",
        "no-show": "No-show",
        "no show": "No-show",
    }
    return values.map(mapping).fillna(values.str.title())


def clean_table(df: pd.DataFrame, kind: str) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    if kind == "bookings":
        if "area" in df:
            df["area"] = normalize_area(df["area"])
        if "status" in df:
            df["status"] = normalize_status(df["status"])
        if "quoted_price_pkr" in df:
            df["quoted_price_pkr"] = pd.to_numeric(df["quoted_price_pkr"].astype("string").str.replace(",", "", regex=False), errors="coerce")
        for col in ["booked_at", "scheduled_for"]:
            if col in df:
                df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")
        key = "booking_id"
    elif kind == "customers":
        if "area" in df:
            df["area"] = normalize_area(df["area"])
        if "preferred_language" in df:
            df["preferred_language"] = df["preferred_language"].astype("string").str.strip().replace({"urdu": "Urdu", "english": "English", "roman urdu": "Roman Urdu"})
        if "signup_date" in df:
            df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce", format="mixed")
        key = "customer_id"
    else:
        if "amount_pkr" in df:
            df["amount_pkr"] = pd.to_numeric(df["amount_pkr"].astype("string").str.replace(",", "", regex=False), errors="coerce")
        if "paid_at" in df:
            df["paid_at"] = pd.to_datetime(df["paid_at"], errors="coerce", format="mixed")
        if "is_flagged_fraud" in df:
            df["is_flagged_fraud"] = pd.to_numeric(df["is_flagged_fraud"], errors="coerce")
        if "method" in df:
            df["method"] = df["method"].astype("string").str.strip().replace({"jazz cash": "JazzCash"})
        key = "payment_id"
    return df.drop_duplicates(subset=[key], keep="first") if key in df else df.drop_duplicates()


@st.cache_data(show_spinner=False)
def read_csv_bytes(data: bytes) -> pd.DataFrame:
    from io import BytesIO

    return pd.read_csv(BytesIO(data))


def read_local(kind: str) -> pd.DataFrame | None:
    names = {
        "bookings": ["bookings_messy.csv", "bookings.csv"],
        "customers": ["customers_messy.csv", "customers.csv"],
        "payments": ["payments_messy.csv", "payments.csv"],
    }
    roots = [Path("data"), Path(".")]
    for root in roots:
        for name in names[kind]:
            path = root / name
            if path.exists():
                return pd.read_csv(path)
    return None


def load_source(kind: str, uploaded) -> pd.DataFrame | None:
    if uploaded is not None:
        return read_csv_bytes(uploaded.getvalue())
    return read_local(kind)


def pkr(value: float) -> str:
    if pd.isna(value):
        return "—"
    return f"PKR {value:,.0f}"


def chart_layout(fig, height=360):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=25, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color=INK),
        legend_title_text="",
    )
    fig.update_xaxes(showgrid=False, linecolor="#e7ece7")
    fig.update_yaxes(gridcolor="#e9eee9", zeroline=False)
    return fig


st.markdown(
    '<div class="hero"><div class="hero-kicker">Sahulat · Karachi</div><h1>Service operations, at a glance</h1><p>Explore booking outcomes, customer patterns and recorded payments.</p></div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### Your data")
    st.caption("Upload the three CSVs, or place them in a `data/` folder beside this app.")
    up_bookings = st.file_uploader("Bookings CSV", type="csv", key="bookings_file")
    up_customers = st.file_uploader("Customers CSV", type="csv", key="customers_file")
    up_payments = st.file_uploader("Payments CSV", type="csv", key="payments_file")

try:
    raw = {
        "bookings": load_source("bookings", up_bookings),
        "customers": load_source("customers", up_customers),
        "payments": load_source("payments", up_payments),
    }
except Exception as exc:
    st.error(f"Could not read a CSV: {exc}")
    st.stop()

missing = [name for name, df in raw.items() if df is None]
if missing:
    st.info(
        "Showing the saved-results snapshot from the notebook because these source CSVs are unavailable: "
        + ", ".join(f"`{name}`" for name in missing)
        + ". Upload all three CSVs in the sidebar to unlock date filters, row-level exploration, and payment amount trends."
    )
    st.caption("Snapshot values below come from the notebook's saved analysis outputs. They are aggregate figures, so this mode cannot filter by date or inspect individual records.")

    snapshot_status = pd.Series(
        {"Completed": 4082, "Pending": 1015, "In Progress": 1006, "Cancelled": 991, "No-show": 979},
        name="Bookings",
    )
    snapshot_area = pd.Series(
        {"Korangi": 799, "Gulistan-e-Johar": 714, "DHA": 705, "FB Area": 701, "Lyari": 689,
         "North Nazimabad": 678, "Malir": 675, "Clifton": 652, "Gulshan-e-Iqbal": 645,
         "Saddar": 645, "Pechs": 587, "Nazimabad": 583}, name="Bookings"
    )
    snapshot_methods = pd.Series(
        {"Easypaisa": 870, "Card": 852, "Cash on Service": 832, "JazzCash": 880,
         "Raast": 829, "Sahulat Wallet": 825}, name="Payment records"
    )
    snapshot_language = pd.Series({"Urdu": 35.0, "English": 33.5, "Roman Urdu": 31.5}, name="Customers (%)")

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Cleaned bookings", "8,073")
    k2.metric("Completed", "50.6%", "4,082 bookings")
    k3.metric("Cancelled + no-show", "24.4%", "1,970 bookings")
    k4.metric("Payment records", "5,088")
    k5.metric("Fraud flags", "59", "1.16% of records")

    snap_overview, snap_demand, snap_people, snap_money = st.tabs(["Outcomes", "Demand", "Customers", "Payments"])
    with snap_overview:
        selected_statuses = st.multiselect("Include booking outcomes", snapshot_status.index.tolist(), default=snapshot_status.index.tolist(), key="snapshot_status")
        view_status = snapshot_status.loc[selected_statuses]
        shown_total = int(view_status.sum())
        complete_share = int(view_status.get("Completed", 0)) / shown_total * 100 if shown_total else 0
        cancelled_n = int(view_status.get("Cancelled", 0) + view_status.get("No-show", 0))
        cancel_share = cancelled_n / shown_total * 100 if shown_total else 0
        m1, m2 = st.columns(2)
        m1.metric("Bookings in selection", f"{shown_total:,}")
        m2.metric("Completion rate in selection", f"{complete_share:.1f}%", f"Cancellation/no-show: {cancel_share:.1f}%")
        status_plot = view_status.rename_axis("Status").reset_index()
        fig = px.pie(status_plot, names="Status", values="Bookings", hole=.6, color_discrete_sequence=PALETTE)
        fig.update_traces(textposition="inside", textinfo="percent", hovertemplate="%{label}<br>%{value:,}<extra></extra>")
        chart_layout(fig, 370)
        fig.add_annotation(text=f"{complete_share:.1f}%<br><sup>completed</sup>", x=.5, y=.5, showarrow=False, font=dict(size=22, color=INK))
        st.plotly_chart(fig, use_container_width=True)
    with snap_demand:
        chosen_areas = st.multiselect("Areas", snapshot_area.index.tolist(), default=snapshot_area.index.tolist(), key="snapshot_areas")
        area_plot = snapshot_area.loc[chosen_areas].sort_values().rename_axis("Area").reset_index()
        fig = px.bar(area_plot, x="Bookings", y="Area", orientation="h", color="Bookings", color_continuous_scale=["#d9eee3", GREEN])
        fig.update_layout(coloraxis_showscale=False, yaxis_title="")
        chart_layout(fig, 390)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="note"><b>Channel finding from the notebook:</b> the App accounted for 49.7% of bookings. Exact channel counts are not present in the saved output, so they are not estimated here.</div>', unsafe_allow_html=True)
    with snap_people:
        fig = px.bar(snapshot_language.rename_axis("Language").reset_index(), x="Language", y="Customers (%)", color="Language", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, yaxis_title="Share of customers (%)")
        chart_layout(fig, 350)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("The notebook reports Urdu 35%, English 33.5%, and Roman Urdu 31.5%.")
    with snap_money:
        chosen_methods = st.multiselect("Payment methods", snapshot_methods.index.tolist(), default=snapshot_methods.index.tolist(), key="snapshot_methods")
        method_plot = snapshot_methods.loc[chosen_methods].sort_values().rename_axis("Method").reset_index()
        fig = px.bar(method_plot, x="Payment records", y="Method", orientation="h", color="Payment records", color_continuous_scale=["#f8e9bf", GOLD])
        fig.update_layout(coloraxis_showscale=False, yaxis_title="")
        chart_layout(fig, 350)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="warn"><b>Data limitation:</b> the notebook output does not include a payment total. It reports payment methods and 59 flagged transactions (1.16%); no amount is inferred.</div>', unsafe_allow_html=True)
    st.markdown("#### Notebook cleaning summary")
    st.dataframe(pd.DataFrame([
        {"Dataset": "Bookings", "Rows after deduplication": 8073, "Notebook quality note": "149 missing quotes were median-filled in the notebook cleaning step"},
        {"Dataset": "Customers", "Rows after deduplication": 1200, "Notebook quality note": "40 emails remain missing; contact data should not be invented"},
        {"Dataset": "Payments", "Rows after deduplication": 5088, "Notebook quality note": "30 payment amounts were missing after numeric parsing"},
    ]), use_container_width=True, hide_index=True)
    st.stop()

bookings = clean_table(raw["bookings"], "bookings")
customers = clean_table(raw["customers"], "customers")
payments = clean_table(raw["payments"], "payments")

if "customer_id" in bookings and {"customer_id", "preferred_language"}.issubset(customers.columns):
    bookings = bookings.merge(customers[["customer_id", "preferred_language"]], on="customer_id", how="left", validate="many_to_one")

if "booked_at" in bookings:
    date_values = bookings["booked_at"].dropna()
else:
    date_values = pd.Series(dtype="datetime64[ns]")
if not date_values.empty:
    min_date, max_date = date_values.min().date(), date_values.max().date()
else:
    min_date = max_date = pd.Timestamp.today().date()

with st.sidebar:
    st.markdown("### Filters")
    date_range = st.date_input("Booking date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    def options(col):
        return sorted(bookings[col].dropna().astype(str).unique()) if col in bookings else []
    areas = options("area")
    channels = options("channel")
    statuses = options("status")
    area_pick = st.multiselect("Area", areas, default=areas)
    channel_pick = st.multiselect("Channel", channels, default=channels)
    status_pick = st.multiselect("Status", statuses, default=statuses)

filtered = bookings.copy()
if isinstance(date_range, tuple) and len(date_range) == 2 and "booked_at" in filtered:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
    filtered = filtered[filtered["booked_at"].between(start, end, inclusive="left")]
if "area" in filtered:
    filtered = filtered[filtered["area"].isin(area_pick)]
if "channel" in filtered:
    filtered = filtered[filtered["channel"].isin(channel_pick)]
if "status" in filtered:
    filtered = filtered[filtered["status"].isin(status_pick)]

completed = filtered[filtered.get("status", pd.Series(index=filtered.index, dtype="string")) == "Completed"]
lost_status = filtered.get("status", pd.Series(index=filtered.index, dtype="string")).isin(["Cancelled", "No-show"])
completion_rate = len(completed) / len(filtered) * 100 if len(filtered) else 0
loss_rate = lost_status.sum() / len(filtered) * 100 if len(filtered) else 0

matching_payments = payments[payments["booking_id"].astype(str).isin(set(filtered["booking_id"].astype(str)))] if "booking_id" in filtered and "booking_id" in payments else payments.iloc[0:0]
recorded_amount = matching_payments["amount_pkr"].sum(min_count=1) if "amount_pkr" in matching_payments else float("nan")
fraud_n = int((matching_payments["is_flagged_fraud"] == 1).sum()) if "is_flagged_fraud" in matching_payments else 0

st.caption(f"Showing {len(filtered):,} of {len(bookings):,} cleaned bookings · {len(customers):,} customers · {len(payments):,} payment records")

tab_overview, tab_bookings, tab_customers, tab_payments, tab_quality = st.tabs(["Overview", "Bookings", "Customers", "Payments", "Data quality"])

with tab_overview:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Bookings", f"{len(filtered):,}")
    c2.metric("Completed", f"{completion_rate:.1f}%", f"{len(completed):,} bookings")
    c3.metric("Cancelled + no-show", f"{loss_rate:.1f}%", f"{int(lost_status.sum()):,} bookings")
    c4.metric("Recorded payments", f"{len(matching_payments):,}")
    c5.metric("Recorded amount", pkr(recorded_amount))

    left, right = st.columns([1.05, 1])
    with left:
        st.subheader("Booking outcomes")
        if "status" in filtered and not filtered.empty:
            status_counts = filtered["status"].value_counts().rename_axis("Status").reset_index(name="Bookings")
            fig = px.pie(status_counts, names="Status", values="Bookings", hole=.62, color_discrete_sequence=PALETTE)
            fig.update_traces(textposition="inside", textinfo="percent", hovertemplate="%{label}<br>%{value:,} bookings · %{percent}<extra></extra>")
            chart_layout(fig, 350)
            fig.add_annotation(text=f"{completion_rate:.1f}%<br><sup>completed</sup>", x=.5, y=.5, showarrow=False, font=dict(size=22, color=INK))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No booking outcomes match these filters.")
    with right:
        st.subheader("Booking activity")
        if "booked_at" in filtered and filtered["booked_at"].notna().any():
            monthly = filtered.dropna(subset=["booked_at"]).assign(Month=lambda d: d["booked_at"].dt.to_period("M").dt.to_timestamp()).groupby("Month").size().rename("Bookings").reset_index()
            fig = px.area(monthly, x="Month", y="Bookings", markers=True, color_discrete_sequence=[GREEN])
            chart_layout(fig, 350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No valid booking dates to plot.")

    a, b = st.columns(2)
    with a:
        st.subheader("Where demand comes from")
        if {"area", "booking_id"}.issubset(filtered.columns):
            area_counts = filtered.groupby("area").size().sort_values().rename("Bookings").reset_index()
            fig = px.bar(area_counts, x="Bookings", y="area", orientation="h", color="Bookings", color_continuous_scale=["#d9eee3", GREEN])
            chart_layout(fig, 390)
            fig.update_layout(coloraxis_showscale=False, yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
    with b:
        st.subheader("Booking channel")
        if "channel" in filtered:
            ch = filtered["channel"].value_counts().rename_axis("Channel").reset_index(name="Bookings")
            fig = px.bar(ch, x="Channel", y="Bookings", color="Channel", color_discrete_sequence=PALETTE)
            chart_layout(fig, 390)
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
    st.markdown('<div class="warn"><b>Interpretation:</b> Booking quotes describe expected prices. Recorded payment amounts come from payment records and do not establish that every booking was paid or that all payment records are complete.</div>', unsafe_allow_html=True)

with tab_bookings:
    st.subheader("Booking performance")
    if not filtered.empty:
        x, y = st.columns(2)
        with x:
            st.markdown("#### Completion by channel")
            if {"channel", "status"}.issubset(filtered.columns):
                rates = filtered.assign(is_complete=filtered["status"].eq("Completed")).groupby("channel")["is_complete"].mean().mul(100).sort_values(ascending=False).rename("Completion rate").reset_index()
                fig = px.bar(rates, x="channel", y="Completion rate", text_auto=".1f", color_discrete_sequence=[GREEN])
                fig.update_layout(yaxis_title="Completed bookings (%)", xaxis_title="")
                chart_layout(fig, 340)
                st.plotly_chart(fig, use_container_width=True)
        with y:
            st.markdown("#### Typical quoted price by outcome")
            if {"status", "quoted_price_pkr"}.issubset(filtered.columns):
                price_data = filtered.dropna(subset=["quoted_price_pkr"])
                fig = px.box(price_data, x="status", y="quoted_price_pkr", color="status", color_discrete_sequence=PALETTE, points="outliers")
                fig.update_layout(xaxis_title="", yaxis_title="Quoted price (PKR)", showlegend=False)
                chart_layout(fig, 340)
                st.plotly_chart(fig, use_container_width=True)
        st.markdown("#### Booking records")
        cols = [c for c in ["booking_id", "booked_at", "scheduled_for", "area", "service_id", "status", "channel", "quoted_price_pkr", "preferred_language"] if c in filtered]
        st.dataframe(filtered[cols].sort_values("booked_at", ascending=False, na_position="last") if "booked_at" in cols else filtered[cols], use_container_width=True, hide_index=True)
        st.download_button("Download filtered bookings", filtered[cols].to_csv(index=False).encode("utf-8"), "sahulat_bookings_filtered.csv", "text/csv")
    else:
        st.info("No bookings match these filters.")

with tab_customers:
    st.subheader("Customer profile")
    top, bottom = st.columns(2)
    with top:
        st.markdown("#### Preferred language")
        if "preferred_language" in customers:
            languages = customers["preferred_language"].value_counts().rename_axis("Language").reset_index(name="Customers")
            fig = px.pie(languages, names="Language", values="Customers", hole=.55, color_discrete_sequence=PALETTE)
            chart_layout(fig, 340)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No preferred_language column found in customer file.")
    with bottom:
        st.markdown("#### Customer area")
        if "area" in customers:
            area_c = customers["area"].value_counts().sort_values().rename("Customers").reset_index()
            fig = px.bar(area_c, x="Customers", y="area", orientation="h", color="Customers", color_continuous_scale=["#d9eee3", GREEN])
            chart_layout(fig, 340)
            fig.update_layout(coloraxis_showscale=False, yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
    if "signup_date" in customers and customers["signup_date"].notna().any():
        st.markdown("#### Signups over time")
        monthly = customers.dropna(subset=["signup_date"]).assign(Month=lambda d: d["signup_date"].dt.to_period("M").dt.to_timestamp()).groupby("Month").size().rename("New customers").reset_index()
        fig = px.line(monthly, x="Month", y="New customers", markers=True, color_discrete_sequence=[GREEN])
        chart_layout(fig, 300)
        st.plotly_chart(fig, use_container_width=True)
    st.caption("Customer table omits names, emails, and phone numbers; this view focuses on aggregate patterns.")

with tab_payments:
    st.subheader("Payments and risk signals")
    p1, p2, p3 = st.columns(3)
    p1.metric("Payment records", f"{len(matching_payments):,}")
    p2.metric("Recorded amount", pkr(recorded_amount))
    p3.metric("Fraud flags", f"{fraud_n:,}")
    if len(matching_payments) and "method" in matching_payments:
        l, r = st.columns(2)
        with l:
            st.markdown("#### Payment methods")
            method = matching_payments.groupby("method").agg(Transactions=("payment_id", "count"), Amount=("amount_pkr", "sum")).reset_index() if "payment_id" in matching_payments else matching_payments.groupby("method").size().rename("Transactions").reset_index()
            fig = px.bar(method, x="method", y="Transactions", color="method", color_discrete_sequence=PALETTE)
            fig.update_layout(xaxis_title="", showlegend=False)
            chart_layout(fig, 340)
            st.plotly_chart(fig, use_container_width=True)
        with r:
            st.markdown("#### Amount by payment method")
            if "amount_pkr" in matching_payments:
                amounts = matching_payments.groupby("method", dropna=False)["amount_pkr"].sum(min_count=1).sort_values().rename("Recorded amount (PKR)").reset_index()
                fig = px.bar(amounts, x="Recorded amount (PKR)", y="method", orientation="h", color_discrete_sequence=[GREEN], hover_data={"Recorded amount (PKR)": ":,.0f"})
                fig.update_layout(yaxis_title="")
                chart_layout(fig, 340)
                st.plotly_chart(fig, use_container_width=True)
    if "paid_at" in matching_payments and matching_payments["paid_at"].notna().any():
        paid_monthly = matching_payments.dropna(subset=["paid_at"]).assign(Month=lambda d: d["paid_at"].dt.to_period("M").dt.to_timestamp()).groupby("Month")["amount_pkr"].sum(min_count=1).rename("Recorded amount").reset_index()
        fig = px.area(paid_monthly, x="Month", y="Recorded amount", color_discrete_sequence=[GOLD])
        fig.update_layout(yaxis_title="Recorded amount (PKR)")
        chart_layout(fig, 300)
        st.markdown("#### Recorded payment amount over time")
        st.plotly_chart(fig, use_container_width=True)
    st.markdown('<div class="warn"><b>Read carefully:</b> These are amounts recorded in the payments table, not audited revenue. A payment row is not proof of settlement, and flagged records should be reviewed separately.</div>', unsafe_allow_html=True)

with tab_quality:
    st.subheader("Data quality and cleaning notes")
    st.caption("Text whitespace, known area spellings, booking status case, duplicate IDs, and numeric/date fields are normalized in memory. Missing values are retained unless needed for a calculation.")
    info = []
    for label, frame in [("Bookings", bookings), ("Customers", customers), ("Payments", payments)]:
        info.append({"Dataset": label, "Rows after deduplication": len(frame), "Columns": len(frame.columns), "Duplicate rows remaining": int(frame.duplicated().sum()), "Missing cells": int(frame.isna().sum().sum())})
    st.dataframe(pd.DataFrame(info), use_container_width=True, hide_index=True)
    st.markdown("#### Missing values by dataset")
    selected = st.selectbox("Dataset", ["Bookings", "Customers", "Payments"])
    frame = {"Bookings": bookings, "Customers": customers, "Payments": payments}[selected]
    missing_df = frame.isna().sum().rename("Missing").reset_index(names="Column").sort_values("Missing", ascending=False)
    fig = px.bar(missing_df[missing_df["Missing"] > 0], x="Missing", y="Column", orientation="h", color_discrete_sequence=[CORAL])
    chart_layout(fig, max(260, 32 * max(1, int((missing_df["Missing"] > 0).sum()))))
    fig.update_layout(yaxis_title="")
    if (missing_df["Missing"] > 0).any():
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("No missing values in this dataset.")
    if "quoted_price_pkr" in bookings:
        n_missing = int(bookings["quoted_price_pkr"].isna().sum())
        st.write(f"Booking quotes missing after parsing: **{n_missing:,}**. Missing quoted prices are not imputed in the dashboard.")
    if "email" in customers:
        st.write(f"Customer email addresses missing: **{int(customers['email'].isna().sum()):,}**. Contact details are not filled in or shown in customer views.")
    if "amount_pkr" in payments:
        st.write(f"Payment amounts missing or unparsable: **{int(payments['amount_pkr'].isna().sum()):,}**.")

st.markdown("<div style='text-align:center;color:#78877f;padding:1.2rem 0 .3rem;font-size:.8rem'>Sahulat Data Pack · Interactive operations dashboard</div>", unsafe_allow_html=True)
