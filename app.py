"""
Medical & Pharmaceutical Instruments Business Management System
================================================================
Main Streamlit Application with Login and API Key Management

Author: AI Software Architect Team
Version: 2.0 - With Login and Secure API Key Management
"""
from nl_to_sql import NLToSQLConverter
from knowledge_graph_page import show_knowledge_graph_page
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

# Import configuration
import config

# Page configuration
st.set_page_config(
    page_title="MediBiz Pro - Medical Instruments CRM",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# LOGIN SYSTEM
# ============================================================================

def check_password():
    """Returns `True` if the user has entered the correct password."""

    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if (st.session_state["username"] == "sherlock" and
            st.session_state["password"] == "elementary"):
            st.session_state["password_correct"] = True
            del st.session_state["password"]  # Don't store password
            del st.session_state["username"]  # Don't store username
        else:
            st.session_state["password_correct"] = False

    # First time - show login page
    if "password_correct" not in st.session_state:
        # Display login form
        st.markdown("""
            <style>
            .login-title {
                text-align: center;
                color: #1f77b4;
                font-size: 2.5rem;
                font-weight: bold;
                margin-bottom: 1rem;
            }
            .login-subtitle {
                text-align: center;
                color: #666;
                margin-bottom: 2rem;
            }
            </style>
        """, unsafe_allow_html=True)

        # Create centered login form
        col1, col2, col3 = st.columns([1, 2, 1])

        with col2:
            st.markdown('<div class="login-title">🏥 MediBiz Pro</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-subtitle">Medical Instruments Business Management</div>', unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### 🔐 Login")

            st.text_input("Username", key="username", placeholder="Enter username")
            st.text_input("Password", type="password", key="password", placeholder="Enter password")
            st.button("Login", on_click=password_entered, type="primary", use_container_width=True)

            st.markdown("---")
            st.caption("Default credentials: sherlock / elementary")

        return False

    # Password correct
    elif st.session_state["password_correct"]:
        return True

    # Password incorrect
    else:
        col1, col2, col3 = st.columns([1, 2, 1])

        with col2:
            st.markdown('<div class="login-title">🏥 MediBiz Pro</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-subtitle">Medical Instruments Business Management</div>', unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### 🔐 Login")

            st.text_input("Username", key="username", placeholder="Enter username")
            st.text_input("Password", type="password", key="password", placeholder="Enter password")
            st.button("Login", on_click=password_entered, type="primary", use_container_width=True)

            st.error("😕 Incorrect username or password")
            st.markdown("---")
            st.caption("Default credentials: sherlock / elementary")

        return False

# ============================================================================
# CUSTOM CSS STYLING
# ============================================================================

st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .success-message {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .warning-message {
        padding: 1rem;
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .error-message {
        padding: 1rem;
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
    }
    .stTabs [data-baseweb="tab"] {
        height: 3rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

# Data directory (from config)
DATA_DIR = config.DATA_DIR

# ============================================================================
# DATA LOADING FUNCTIONS
# ============================================================================

@st.cache_data
def load_data():
    """Load all CSV data files"""
    try:
        data = {
            'products': pd.read_csv(f'{DATA_DIR}/products.csv'),
            'suppliers': pd.read_csv(f'{DATA_DIR}/suppliers.csv'),
            'customers': pd.read_csv(f'{DATA_DIR}/customers.csv'),
            'product_suppliers': pd.read_csv(f'{DATA_DIR}/product_suppliers.csv'),
            'purchase_orders': pd.read_csv(f'{DATA_DIR}/purchase_orders.csv'),
            'purchase_order_items': pd.read_csv(f'{DATA_DIR}/purchase_order_items.csv'),
            'sales_orders': pd.read_csv(f'{DATA_DIR}/sales_orders.csv'),
            'sales_order_items': pd.read_csv(f'{DATA_DIR}/sales_order_items.csv'),
            'inventory': pd.read_csv(f'{DATA_DIR}/inventory.csv')
        }

        # Convert date columns
        data['purchase_orders']['po_date'] = pd.to_datetime(data['purchase_orders']['po_date'])
        data['sales_orders']['so_date'] = pd.to_datetime(data['sales_orders']['so_date'])

        return data
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None

# ============================================================================
# UI COMPONENTS
# ============================================================================

def show_header():
    """Display application header"""
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        st.markdown('<p class="main-header">🏥 MediBiz Pro</p>', unsafe_allow_html=True)
        st.markdown('<p style="text-align: center; color: #666;">Medical & Pharmaceutical Instruments Business Management System</p>', unsafe_allow_html=True)

def show_sidebar():
    """Display sidebar navigation with API key input"""
    with st.sidebar:
        st.image("https://via.placeholder.com/200x80/1f77b4/ffffff?text=MediBiz+Pro", use_container_width=True)
        st.markdown("---")

        # =================================================================
        # API KEY INPUT SECTION
        # =================================================================
        with st.expander("🔑 OpenAI API Key Configuration", expanded=False):
            st.markdown("""
            Enter your OpenAI API key to enable full AI capabilities.
            
            Get your key from: [OpenAI Platform](https://platform.openai.com/api-keys)
            """)

            # Initialize session state for API key if not exists
            if 'openai_api_key' not in st.session_state:
                st.session_state.openai_api_key = ""

            api_key_input = st.text_input(
                "API Key",
                value=st.session_state.openai_api_key,
                type="password",
                placeholder="sk-...",
                help="Your OpenAI API key will be stored only for this session"
            )

            if api_key_input != st.session_state.openai_api_key:
                st.session_state.openai_api_key = api_key_input
                if api_key_input:
                    st.success("✅ API Key saved!")
                else:
                    st.info("ℹ️ No API key set - AI features will use pattern matching")

        # Show API key status
        if st.session_state.get('openai_api_key'):
            st.success("🤖 AI Mode: Full GPT-3.5")
        else:
            st.info("🔍 AI Mode: Pattern Matching")

        st.markdown("---")

        # =================================================================
        # NAVIGATION MENU
        # =================================================================
        st.markdown("### 📊 Navigation")

        # Navigation options
        page = st.radio(
            "Select Page",
            [
                "🏠 Dashboard",
                "📦 Products",
                "👥 Customers",
                "🏭 Suppliers",
                "🛒 Purchase Orders",
                "💰 Sales Orders",
                "📊 Inventory",
                "📈 Analytics",
                "🔗 Supply Chain KG",
                "💬 AI Assistant"
            ],
            key="navigation"
        )

        st.markdown("---")

        # =================================================================
        # QUICK STATS
        # =================================================================
        data = load_data()
        if data:
            st.markdown("### 📈 Quick Stats")
            st.metric("Total Products", f"{len(data['products']):,}")
            st.metric("Active Customers", f"{len(data['customers']):,}")
            st.metric("Total Orders", f"{len(data['sales_orders']):,}")

            # Calculate total sales
            total_sales = data['sales_orders']['net_amount'].sum()
            st.metric("Total Sales", f"₹{total_sales/1e6:.1f}M")

        st.markdown("---")

        # =================================================================
        # LOGOUT BUTTON
        # =================================================================
        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            # Clear session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        st.markdown("---")
        st.markdown("### ℹ️ About")
        st.info("**Version:** 2.0\n\n**Location:** Bangalore, India\n\n**Period:** Jan-Oct 2024")

        return page

# ============================================================================
# PAGE FUNCTIONS - Import from original file
# ============================================================================

def show_dashboard(data):
    """Display main dashboard"""
    st.markdown("## 🏠 Dashboard Overview")
    st.markdown("---")

    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_sales = data['sales_orders']['net_amount'].sum()
        st.metric(
            label="💰 Total Sales",
            value=f"₹{total_sales/1e6:.1f}M",
            delta=f"{len(data['sales_orders'][data['sales_orders']['so_status']=='Delivered'])} orders"
        )

    with col2:
        total_profit = data['sales_order_items']['profit_amount'].sum()
        avg_margin = (total_profit / total_sales) * 100 if total_sales > 0 else 0
        st.metric(
            label="📈 Total Profit",
            value=f"₹{total_profit/1e6:.1f}M",
            delta=f"{avg_margin:.1f}% margin"
        )

    with col3:
        active_customers = len(data['customers'][data['customers']['is_active']])
        st.metric(
            label="👥 Active Customers",
            value=f"{active_customers:,}",
            delta=f"{len(data['customers']['customer_type'].unique())} types"
        )

    with col4:
        total_inventory_value = (data['inventory']['quantity_available'] *
                                data['inventory']['unit_cost_price']).sum()
        st.metric(
            label="📦 Inventory Value",
            value=f"₹{total_inventory_value/1e6:.1f}M",
            delta=f"{len(data['inventory'])} SKUs"
        )

    st.markdown("---")

    # Charts Section
    col1, col2 = st.columns(2)

    with col1:
        # Monthly Sales Trend
        st.markdown("### 📈 Monthly Sales Trend")

        monthly_sales = data['sales_orders'].copy()
        monthly_sales['month'] = monthly_sales['so_date'].dt.to_period('M').astype(str)
        monthly_agg = monthly_sales.groupby('month')['net_amount'].sum().reset_index()

        fig = px.line(monthly_agg, x='month', y='net_amount',
                     title="Sales Over Time",
                     labels={'net_amount': 'Sales (₹)', 'month': 'Month'})
        fig.update_traces(line_color='#1f77b4', line_width=3)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Sales by Category
        st.markdown("### 📦 Sales by Category")

        category_sales = data['sales_order_items'].merge(
            data['products'][['product_id', 'category']],
            on='product_id'
        )
        category_agg = category_sales.groupby('category')['line_total'].sum().reset_index()
        category_agg = category_agg.sort_values('line_total', ascending=False)

        fig = px.bar(category_agg, x='category', y='line_total',
                    title="Revenue by Product Category",
                    labels={'line_total': 'Revenue (₹)', 'category': 'Category'})
        fig.update_traces(marker_color='#ff7f0e')
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Additional Insights
    col1, col2 = st.columns(2)

    with col1:
        # Top 5 Products
        st.markdown("### 🏆 Top 5 Products by Revenue")

        product_sales = data['sales_order_items'].merge(
            data['products'][['product_id', 'product_name']],
            on='product_id'
        )
        top_products = product_sales.groupby('product_name')['line_total'].sum().reset_index()
        top_products = top_products.sort_values('line_total', ascending=False).head(5)

        fig = px.bar(top_products, x='line_total', y='product_name', orientation='h',
                    labels={'line_total': 'Revenue (₹)', 'product_name': 'Product'})
        fig.update_traces(marker_color='#2ca02c')
        fig.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Customer Type Distribution
        st.markdown("### 👥 Customer Type Distribution")

        customer_types = data['customers']['customer_type'].value_counts().reset_index()
        customer_types.columns = ['customer_type', 'count']

        fig = px.pie(customer_types, values='count', names='customer_type',
                    title="Customer Distribution")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Recent Orders
    st.markdown("### 📋 Recent Sales Orders")
    recent_orders = data['sales_orders'].merge(
        data['customers'][['customer_id', 'customer_name']],
        on='customer_id'
    ).sort_values('so_date', ascending=False).head(10)

    display_cols = ['so_id', 'customer_name', 'so_date', 'net_amount', 'so_status', 'payment_status']
    st.dataframe(recent_orders[display_cols], use_container_width=True, hide_index=True)

def show_products_page(data):
    """Display products management page"""
    st.markdown("## 📦 Products Management")
    st.markdown("---")

    # Product Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Products", f"{len(data['products']):,}")

    with col2:
        active_products = len(data['products'][data['products']['is_active']])
        st.metric("Active Products", f"{active_products:,}")

    with col3:
        categories = len(data['products']['category'].unique())
        st.metric("Categories", f"{categories}")

    with col4:
        # Products table doesn't have price - show manufacturers instead
        manufacturers = len(data['products']['manufacturer'].unique())
        st.metric("Manufacturers", f"{manufacturers}")

    st.markdown("---")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        category_filter = st.multiselect(
            "Filter by Category",
            options=data['products']['category'].unique(),
            default=[]
        )

    with col2:
        status_filter = st.selectbox(
            "Filter by Status",
            options=["All", "Active", "Inactive"]
        )

    with col3:
        search_term = st.text_input("Search Products", "")

    # Apply filters
    filtered_products = data['products'].copy()

    if category_filter:
        filtered_products = filtered_products[filtered_products['category'].isin(category_filter)]

    if status_filter == "Active":
        filtered_products = filtered_products[filtered_products['is_active'] == True]
    elif status_filter == "Inactive":
        filtered_products = filtered_products[filtered_products['is_active'] == False]

    if search_term:
        # Search in product_name, manufacturer, and hsn_code
        mask = (
            data['products']['product_name'].str.contains(search_term, case=False, na=False) |
            data['products']['manufacturer'].str.contains(search_term, case=False, na=False)
        )
        if 'hsn_code' in data['products'].columns:
            mask = mask | data['products']['hsn_code'].str.contains(search_term, case=False, na=False)
        filtered_products = filtered_products[mask]

    st.markdown(f"### Showing {len(filtered_products)} products")

    # Display products table with actual columns
    display_cols = ['product_id', 'product_name', 'category', 'sub_category',
                   'manufacturer', 'hsn_code', 'min_stock_level', 'max_stock_level',
                   'reorder_point', 'is_active']

    # Only show columns that exist
    display_cols = [col for col in display_cols if col in filtered_products.columns]

    st.dataframe(filtered_products[display_cols], use_container_width=True, hide_index=True)

    # Export option
    st.markdown("---")
    if st.button("📥 Export Products to CSV"):
        csv = filtered_products.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name="products_export.csv",
            mime="text/csv"
        )

def show_customers_page(data):
    """Display customers management page"""
    st.markdown("## 👥 Customers Management")
    st.markdown("---")

    # Customer Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Customers", f"{len(data['customers']):,}")

    with col2:
        active_customers = len(data['customers'][data['customers']['is_active']])
        st.metric("Active Customers", f"{active_customers:,}")

    with col3:
        customer_types = len(data['customers']['customer_type'].unique())
        st.metric("Customer Types", f"{customer_types}")

    with col4:
        # Calculate average order value per customer
        customer_sales = data['sales_orders'].groupby('customer_id')['net_amount'].sum()
        avg_value = customer_sales.mean()
        st.metric("Avg Customer Value", f"₹{avg_value/1000:.1f}K")

    st.markdown("---")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        type_filter = st.multiselect(
            "Filter by Type",
            options=data['customers']['customer_type'].unique(),
            default=[]
        )

    with col2:
        city_filter = st.multiselect(
            "Filter by City",
            options=data['customers']['city'].unique(),
            default=[]
        )

    with col3:
        search_term = st.text_input("Search Customers", "")

    # Apply filters
    filtered_customers = data['customers'].copy()

    if type_filter:
        filtered_customers = filtered_customers[filtered_customers['customer_type'].isin(type_filter)]

    if city_filter:
        filtered_customers = filtered_customers[filtered_customers['city'].isin(city_filter)]

    if search_term:
        filtered_customers = filtered_customers[
            filtered_customers['customer_name'].str.contains(search_term, case=False, na=False) |
            filtered_customers['contact_person'].str.contains(search_term, case=False, na=False)
        ]

    st.markdown(f"### Showing {len(filtered_customers)} customers")

    # Display customers table
    display_cols = ['customer_id', 'customer_name', 'customer_type', 'city',
                   'contact_person', 'phone', 'email', 'is_active']
    st.dataframe(filtered_customers[display_cols], use_container_width=True, hide_index=True)

    # Customer analytics
    st.markdown("---")
    st.markdown("### 📊 Customer Analytics")

    col1, col2 = st.columns(2)

    with col1:
        # Top customers by revenue
        customer_revenue = data['sales_orders'].merge(
            data['customers'][['customer_id', 'customer_name']],
            on='customer_id'
        )
        top_customers = customer_revenue.groupby('customer_name')['net_amount'].sum().reset_index()
        top_customers = top_customers.sort_values('net_amount', ascending=False).head(10)

        fig = px.bar(top_customers, x='net_amount', y='customer_name', orientation='h',
                    title="Top 10 Customers by Revenue",
                    labels={'net_amount': 'Revenue (₹)', 'customer_name': 'Customer'})
        fig.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Customer distribution by type
        type_dist = data['customers']['customer_type'].value_counts().reset_index()
        type_dist.columns = ['customer_type', 'count']

        fig = px.pie(type_dist, values='count', names='customer_type',
                    title="Customer Distribution by Type")
        st.plotly_chart(fig, use_container_width=True)

def show_suppliers_page(data):
    """Display suppliers management page"""
    st.markdown("## 🏭 Suppliers Management")
    st.markdown("---")

    # Supplier Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Suppliers", f"{len(data['suppliers']):,}")

    with col2:
        active_suppliers = len(data['suppliers'][data['suppliers']['is_active']])
        st.metric("Active Suppliers", f"{active_suppliers:,}")

    with col3:
        cities = len(data['suppliers']['city'].unique())
        st.metric("Cities", f"{cities}")

    with col4:
        total_po = data['purchase_orders']['net_amount'].sum()
        st.metric("Total Purchases", f"₹{total_po/1e6:.1f}M")

    st.markdown("---")

    # Filters
    col1, col2 = st.columns(2)

    with col1:
        city_filter = st.multiselect(
            "Filter by City",
            options=data['suppliers']['city'].unique(),
            default=[]
        )

    with col2:
        search_term = st.text_input("Search Suppliers", "")

    # Apply filters
    filtered_suppliers = data['suppliers'].copy()

    if city_filter:
        filtered_suppliers = filtered_suppliers[filtered_suppliers['city'].isin(city_filter)]

    if search_term:
        filtered_suppliers = filtered_suppliers[
            filtered_suppliers['supplier_name'].str.contains(search_term, case=False, na=False) |
            filtered_suppliers['contact_person'].str.contains(search_term, case=False, na=False)
        ]

    st.markdown(f"### Showing {len(filtered_suppliers)} suppliers")

    # Display suppliers table
    display_cols = ['supplier_id', 'supplier_name', 'city', 'contact_person',
                   'phone', 'email', 'payment_terms', 'is_active']
    st.dataframe(filtered_suppliers[display_cols], use_container_width=True, hide_index=True)

def show_purchase_orders_page(data):
    """Display purchase orders page"""
    st.markdown("## 🛒 Purchase Orders")
    st.markdown("---")

    # PO Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total POs", f"{len(data['purchase_orders']):,}")

    with col2:
        total_po_value = data['purchase_orders']['net_amount'].sum()
        st.metric("Total Value", f"₹{total_po_value/1e6:.1f}M")

    with col3:
        confirmed_pos = len(data['purchase_orders'][data['purchase_orders']['po_status']=='Confirmed'])
        st.metric("Confirmed", f"{confirmed_pos:,}")

    with col4:
        avg_po_value = data['purchase_orders']['net_amount'].mean()
        st.metric("Avg PO Value", f"₹{avg_po_value/1000:.1f}K")

    st.markdown("---")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=data['purchase_orders']['po_status'].unique(),
            default=[]
        )

    with col2:
        payment_filter = st.multiselect(
            "Filter by Payment Status",
            options=data['purchase_orders']['payment_status'].unique(),
            default=[]
        )

    with col3:
        date_range = st.date_input(
            "Date Range",
            value=(data['purchase_orders']['po_date'].min(),
                   data['purchase_orders']['po_date'].max())
        )

    # Apply filters
    filtered_pos = data['purchase_orders'].copy()

    if status_filter:
        filtered_pos = filtered_pos[filtered_pos['po_status'].isin(status_filter)]

    if payment_filter:
        filtered_pos = filtered_pos[filtered_pos['payment_status'].isin(payment_filter)]

    if len(date_range) == 2:
        filtered_pos = filtered_pos[
            (filtered_pos['po_date'].dt.date >= date_range[0]) &
            (filtered_pos['po_date'].dt.date <= date_range[1])
        ]

    st.markdown(f"### Showing {len(filtered_pos)} purchase orders")

    # Display POs with supplier names
    pos_with_suppliers = filtered_pos.merge(
        data['suppliers'][['supplier_id', 'supplier_name']],
        on='supplier_id'
    )

    display_cols = ['po_id', 'supplier_name', 'po_date', 'net_amount',
                   'po_status', 'payment_status']
    st.dataframe(pos_with_suppliers[display_cols], use_container_width=True, hide_index=True)

def show_sales_orders_page(data):
    """Display sales orders page"""
    st.markdown("## 💰 Sales Orders")
    st.markdown("---")

    # SO Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total SOs", f"{len(data['sales_orders']):,}")

    with col2:
        total_so_value = data['sales_orders']['net_amount'].sum()
        st.metric("Total Value", f"₹{total_so_value/1e6:.1f}M")

    with col3:
        delivered_sos = len(data['sales_orders'][data['sales_orders']['so_status']=='Delivered'])
        st.metric("Delivered", f"{delivered_sos:,}")

    with col4:
        avg_so_value = data['sales_orders']['net_amount'].mean()
        st.metric("Avg SO Value", f"₹{avg_so_value/1000:.1f}K")

    st.markdown("---")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=data['sales_orders']['so_status'].unique(),
            default=[]
        )

    with col2:
        payment_filter = st.multiselect(
            "Filter by Payment Status",
            options=data['sales_orders']['payment_status'].unique(),
            default=[]
        )

    with col3:
        date_range = st.date_input(
            "Date Range",
            value=(data['sales_orders']['so_date'].min(),
                   data['sales_orders']['so_date'].max()),
            key="so_date_range"
        )

    # Apply filters
    filtered_sos = data['sales_orders'].copy()

    if status_filter:
        filtered_sos = filtered_sos[filtered_sos['so_status'].isin(status_filter)]

    if payment_filter:
        filtered_sos = filtered_sos[filtered_sos['payment_status'].isin(payment_filter)]

    if len(date_range) == 2:
        filtered_sos = filtered_sos[
            (filtered_sos['so_date'].dt.date >= date_range[0]) &
            (filtered_sos['so_date'].dt.date <= date_range[1])
        ]

    st.markdown(f"### Showing {len(filtered_sos)} sales orders")

    # Display SOs with customer names
    sos_with_customers = filtered_sos.merge(
        data['customers'][['customer_id', 'customer_name']],
        on='customer_id'
    )

    display_cols = ['so_id', 'customer_name', 'so_date', 'net_amount',
                   'so_status', 'payment_status']
    st.dataframe(sos_with_customers[display_cols], use_container_width=True, hide_index=True)

def show_inventory_page(data):
    """Display inventory management page"""
    st.markdown("## 📊 Inventory Management")
    st.markdown("---")

    # Inventory Statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_items = data['inventory']['quantity_available'].sum()
        st.metric("Total Items", f"{total_items:,}")

    with col2:
        inventory_value = (data['inventory']['quantity_available'] *
                          data['inventory']['unit_cost_price']).sum()
        st.metric("Inventory Value", f"₹{inventory_value/1e6:.1f}M")

    with col3:
        unique_products = len(data['inventory']['product_id'].unique())
        st.metric("Unique Products", f"{unique_products:,}")

    with col4:
        # Low stock items - only if min_stock_level exists
        try:
            if 'min_stock_level' in data['products'].columns:
                inventory_with_products = data['inventory'].merge(
                    data['products'][['product_id', 'min_stock_level']],
                    on='product_id'
                )
                low_stock = inventory_with_products[
                    inventory_with_products['quantity_available'] < inventory_with_products['min_stock_level']
                ]
                st.metric("Low Stock Items", f"{len(low_stock):,}", delta="⚠️")
            else:
                st.metric("Low Stock Items", "N/A")
        except Exception as e:
            st.metric("Low Stock Items", "N/A")

    st.markdown("---")

    # Inventory table with product details
    # Build merge columns based on what exists
    merge_cols = ['product_id', 'product_name', 'category']
    if 'min_stock_level' in data['products'].columns:
        merge_cols.append('min_stock_level')
    if 'reorder_point' in data['products'].columns:
        merge_cols.append('reorder_point')

    inventory_detailed = data['inventory'].merge(
        data['products'][merge_cols],
        on='product_id'
    )

    # Add stock status
    def get_stock_status(row):
        has_min_stock = 'min_stock_level' in row.index
        has_reorder = 'reorder_point' in row.index

        if has_min_stock and row['quantity_available'] < row['min_stock_level']:
            return "⚠️ Low Stock"
        elif has_reorder and row['quantity_available'] < row['reorder_point']:
            return "🔄 Reorder Soon"
        else:
            return "✅ Good"

    inventory_detailed['stock_status'] = inventory_detailed.apply(get_stock_status, axis=1)

    # Filters
    col1, col2 = st.columns(2)

    with col1:
        category_filter = st.multiselect(
            "Filter by Category",
            options=inventory_detailed['category'].unique(),
            default=[]
        )

    with col2:
        stock_filter = st.selectbox(
            "Stock Status",
            options=["All", "Low Stock", "Reorder Soon", "Good"]
        )

    # Apply filters
    filtered_inventory = inventory_detailed.copy()

    if category_filter:
        filtered_inventory = filtered_inventory[filtered_inventory['category'].isin(category_filter)]

    if stock_filter == "Low Stock":
        filtered_inventory = filtered_inventory[filtered_inventory['stock_status'] == "⚠️ Low Stock"]
    elif stock_filter == "Reorder Soon":
        filtered_inventory = filtered_inventory[filtered_inventory['stock_status'] == "🔄 Reorder Soon"]
    elif stock_filter == "Good":
        filtered_inventory = filtered_inventory[filtered_inventory['stock_status'] == "✅ Good"]

    st.markdown(f"### Showing {len(filtered_inventory)} items")

    # Calculate inventory value per item
    filtered_inventory['inventory_value'] = (filtered_inventory['quantity_available'] *
                                            filtered_inventory['unit_cost_price'])

    # Build display columns based on what exists (using reorder_point not reorder_level)
    preferred_cols = ['product_name', 'category', 'quantity_available', 'min_stock_level',
                     'reorder_point', 'unit_cost_price', 'inventory_value', 'stock_status']
    display_cols = [col for col in preferred_cols if col in filtered_inventory.columns]

    # Ensure we have at least basic columns
    if not display_cols:
        display_cols = filtered_inventory.columns.tolist()

    st.dataframe(filtered_inventory[display_cols], use_container_width=True, hide_index=True)

def show_analytics_page(data):
    """Display advanced analytics page"""
    st.markdown("## 📈 Business Analytics")
    st.markdown("---")

    # Tabs for different analytics
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Sales Analytics",
        "👥 Customer Analytics",
        "📦 Product Analytics",
        "💹 Profit Analytics"
    ])

    with tab1:
        show_sales_analytics(data)

    with tab2:
        show_customer_analytics(data)

    with tab3:
        show_product_analytics(data)

    with tab4:
        show_profit_analytics(data)

def show_sales_analytics(data):
    """Show sales analytics"""
    st.markdown("### 📊 Sales Performance Analysis")

    # Monthly sales trend
    monthly_sales = data['sales_orders'].copy()
    monthly_sales['month'] = monthly_sales['so_date'].dt.to_period('M').astype(str)
    monthly_agg = monthly_sales.groupby('month').agg({
        'so_id': 'count',
        'net_amount': 'sum'
    }).reset_index()
    monthly_agg.columns = ['month', 'order_count', 'revenue']

    col1, col2 = st.columns(2)

    with col1:
        fig = px.line(monthly_agg, x='month', y='revenue',
                     title="Monthly Revenue Trend",
                     labels={'revenue': 'Revenue (₹)', 'month': 'Month'})
        fig.update_traces(line_color='#1f77b4', line_width=3)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(monthly_agg, x='month', y='order_count',
                    title="Monthly Order Volume",
                    labels={'order_count': 'Number of Orders', 'month': 'Month'})
        fig.update_traces(marker_color='#ff7f0e')
        st.plotly_chart(fig, use_container_width=True)

def show_customer_analytics(data):
    """Show customer analytics"""
    st.markdown("### 👥 Customer Insights")

    # Customer purchase patterns
    customer_orders = data['sales_orders'].groupby('customer_id').agg({
        'so_id': 'count',
        'net_amount': 'sum',
        'so_date': ['min', 'max']
    }).reset_index()

    customer_orders.columns = ['customer_id', 'order_count', 'total_revenue', 'first_order', 'last_order']
    customer_orders = customer_orders.merge(
        data['customers'][['customer_id', 'customer_name', 'customer_type']],
        on='customer_id'
    )

    # Top customers
    top_customers = customer_orders.sort_values('total_revenue', ascending=False).head(10)

    fig = px.bar(top_customers, x='total_revenue', y='customer_name', orientation='h',
                title="Top 10 Customers by Revenue",
                labels={'total_revenue': 'Total Revenue (₹)', 'customer_name': 'Customer'})
    fig.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig, use_container_width=True)

def show_product_analytics(data):
    """Show product analytics"""
    st.markdown("### 📦 Product Performance")

    # Product sales analysis
    product_sales = data['sales_order_items'].merge(
        data['products'][['product_id', 'product_name', 'category']],
        on='product_id'
    )

    product_agg = product_sales.groupby(['product_name', 'category']).agg({
        'quantity_ordered': 'sum',
        'line_total': 'sum',
        'profit_amount': 'sum'
    }).reset_index()

    # Top products by revenue
    top_products = product_agg.sort_values('line_total', ascending=False).head(15)

    fig = px.bar(top_products, x='line_total', y='product_name', orientation='h',
                title="Top 15 Products by Revenue",
                labels={'line_total': 'Revenue (₹)', 'product_name': 'Product'})
    fig.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig, use_container_width=True)

    # Category analysis
    category_agg = product_sales.groupby('category').agg({
        'line_total': 'sum',
        'profit_amount': 'sum'
    }).reset_index()

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(category_agg, values='line_total', names='category',
                    title="Revenue Distribution by Category")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.pie(category_agg, values='profit_amount', names='category',
                    title="Profit Distribution by Category")
        st.plotly_chart(fig, use_container_width=True)

def show_profit_analytics(data):
    """Show profit analytics"""
    st.markdown("### 💹 Profitability Analysis")

    # Overall metrics
    col1, col2, col3 = st.columns(3)

    total_revenue = data['sales_orders']['net_amount'].sum()
    total_profit = data['sales_order_items']['profit_amount'].sum()
    profit_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0

    with col1:
        st.metric("Total Revenue", f"₹{total_revenue/1e6:.1f}M")

    with col2:
        st.metric("Total Profit", f"₹{total_profit/1e6:.1f}M")

    with col3:
        st.metric("Profit Margin", f"{profit_margin:.1f}%")

    st.markdown("---")

    # Profit by category
    category_profit = data['sales_order_items'].merge(
        data['products'][['product_id', 'category']],
        on='product_id'
    )

    category_agg = category_profit.groupby('category').agg({
        'line_total': 'sum',
        'profit_amount': 'sum'
    }).reset_index()

    category_agg['profit_margin'] = (category_agg['profit_amount'] / category_agg['line_total'] * 100)

    fig = px.bar(category_agg, x='category', y='profit_margin',
                title="Profit Margin by Category",
                labels={'profit_margin': 'Profit Margin (%)', 'category': 'Category'})
    fig.update_traces(marker_color='#2ca02c')
    st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# AI ASSISTANT PAGE - With API Key Check and Fixed Quick Queries
# ============================================================================

def show_ai_assistant_page(data):
    """Display AI Assistant page with natural language query interface"""
    st.markdown("## 💬 AI Business Assistant")
    st.markdown("*Ask me anything about your business in natural language*")
    st.markdown("---")

    # Initialize session state for conversation history
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []

    # =================================================================
    # CHECK API KEY - Get from session state
    # =================================================================
    api_key = st.session_state.get('openai_api_key', '')

    # Show API key status prominently if not set
    if not api_key or api_key.strip() == "":
        st.warning("""
        ⚠️ **OpenAI API Key Required**
        
        Please enter your OpenAI API key in the sidebar (click on 🔑 OpenAI API Key Configuration) 
        to enable full AI capabilities with GPT-3.5.
        
        Without an API key, the assistant will use limited pattern matching mode.
        """)

    # Initialize converter with API key from session state
    converter = NLToSQLConverter(api_key=api_key if api_key and api_key.strip() != "" else None)

    # =================================================================
    # QUICK QUESTION CHIPS - PROPERLY FIXED (Using correct Streamlit pattern)
    # =================================================================
    st.markdown("### 💬 Quick Questions")
    st.caption("👆 Click any question below to auto-fill it in the text box")

    quick_questions = [
        "Show me sales by product category",
        "Show me top 10 products by profit",
        "Which customer types buy the most?",
        "Which month had the highest revenue?",
        "What's the average order value?",
        "Which categories are most profitable?",
        "What's the customer retention rate?",
        "What's the total inventory value?",
        "Show customers who haven't ordered recently"
    ]

    # Initialize flag for button clicks
    if 'clicked_question' not in st.session_state:
        st.session_state.clicked_question = None

    # Create buttons in columns
    cols = st.columns(3)
    for idx, question in enumerate(quick_questions):
        with cols[idx % 3]:
            # Button sets a flag, doesn't modify widget state directly
            if st.button(question, key=f"quick_q_{idx}", use_container_width=True):
                st.session_state.clicked_question = question
                st.rerun()

    st.markdown("---")

    # =================================================================
    # MAIN QUERY INPUT - Set default value BEFORE widget creation
    # =================================================================
    st.markdown("### Ask me anything about your business:")

    # Determine the default value BEFORE creating the widget
    default_value = ""
    if st.session_state.clicked_question:
        default_value = st.session_state.clicked_question
        st.session_state.clicked_question = None  # Clear the flag immediately

    # Text area with default value (not using key for state management)
    query_input = st.text_area(
        "",
        value=default_value,
        placeholder="E.g., What were the sales for Medical Devices in September? or Show me customers in Bangalore",
        height=100
    )

    col1, col2 = st.columns([1, 5])
    with col1:
        ask_button = st.button("🚀 Ask AI", type="primary", use_container_width=True)
    with col2:
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.conversation_history = []
            st.rerun()

    # =================================================================
    # PROCESS QUERY
    # =================================================================
    if ask_button and query_input.strip():
        # No need to clear - widget will reset on rerun

        # Check if API key is available for better experience
        if not api_key or api_key.strip() == "":
            st.info("💡 Using pattern matching mode. For better results, add your OpenAI API key in the sidebar.")

        with st.spinner("🤔 Analyzing your question..."):

            # Get result from NL to SQL converter
            if api_key and api_key.strip() != "":
                result = converter.query_with_gpt(query_input, st.session_state.conversation_history)
            else:
                result = converter.query_with_pattern_matching(query_input)

            # Store in conversation history with serializable format
            if result.get('success'):
                # Convert DataFrame to serializable format
                result_to_store = {
                    'success': result.get('success'),
                    'explanation': result.get('explanation'),
                    'nl_response': result.get('nl_response'),  # Natural language explanation
                    'query_type': result.get('query_type'),
                    'python_code': result.get('python_code'),
                    'answer_format': result.get('answer_format')
                }

                # Handle DataFrame result
                if isinstance(result.get('result'), pd.DataFrame):
                    result_to_store['result_type'] = 'dataframe'
                    result_to_store['result_data'] = result['result'].to_dict('records')
                    result_to_store['result_columns'] = result['result'].columns.tolist()
                elif isinstance(result.get('result'), (int, float)):
                    result_to_store['result_type'] = 'number'
                    result_to_store['result_data'] = result['result']
                else:
                    result_to_store['result_type'] = 'string'
                    result_to_store['result_data'] = str(result.get('result'))

                # Add to conversation
                st.session_state.conversation_history.append({
                    'role': 'user',
                    'content': query_input
                })
                st.session_state.conversation_history.append({
                    'role': 'assistant',
                    'content': result_to_store
                })

                st.rerun()
            else:
                st.error(f"❌ {result.get('error', 'Unknown error occurred')}")

    # =================================================================
    # DISPLAY CONVERSATION HISTORY
    # =================================================================
    if st.session_state.conversation_history:
        st.markdown("---")
        st.markdown("## 💬 Conversation")

        for idx, message in enumerate(st.session_state.conversation_history):
            if message['role'] == 'user':
                # User message
                with st.chat_message("user"):
                    st.markdown(message['content'])

            else:
                # Assistant message
                with st.chat_message("assistant"):
                    content = message['content']

                    if isinstance(content, dict) and content.get('success'):

                        # ============================================
                        # NATURAL LANGUAGE RESPONSE (Primary Display)
                        # ============================================
                        if content.get('nl_response'):
                            # Show natural language explanation prominently
                            st.markdown(content['nl_response'])
                            st.markdown("")  # Spacing
                        else:
                            # Fallback to technical explanation
                            st.success(f"✅ {content.get('explanation', 'Query completed')}")

                        # ============================================
                        # DATA DISPLAY (Secondary - in Expander)
                        # ============================================
                        result_type = content.get('result_type')

                        if result_type == 'dataframe':
                            # Reconstruct DataFrame
                            result_df = pd.DataFrame(content['result_data'])
                            if len(result_df) > 0:
                                result_df.columns = content.get('result_columns', result_df.columns)

                                # Show preview or full table based on size
                                if len(result_df) <= 10:
                                    # Small table - show directly
                                    with st.expander("📊 View Detailed Data", expanded=True):
                                        st.dataframe(result_df, use_container_width=True, hide_index=True)
                                else:
                                    # Large table - show in collapsed expander
                                    with st.expander(f"📊 View Detailed Data ({len(result_df)} rows)"):
                                        st.dataframe(result_df, use_container_width=True, hide_index=True)

                                        # Add download button for large datasets
                                        csv = result_df.to_csv(index=False)
                                        st.download_button(
                                            label="📥 Download CSV",
                                            data=csv,
                                            file_name=f"query_result_{idx}.csv",
                                            mime="text/csv"
                                        )

                        elif result_type == 'number':
                            # Show number in a metric card
                            value = content['result_data']
                            if isinstance(value, (int, float)):
                                with st.expander("📊 Detailed Result"):
                                    st.metric(
                                        label="Result",
                                        value=f"₹{value:,.2f}" if value > 1000 else f"{value:,.2f}"
                                    )

                        elif result_type == 'string':
                            # Show string result
                            with st.expander("📊 Detailed Result"):
                                st.info(content['result_data'])

                        # ============================================
                        # QUERY CODE (Tertiary - in Expander)
                        # ============================================
                        if content.get('python_code'):
                            with st.expander("🔍 View Query Code"):
                                st.code(content['python_code'], language='python')
                                st.caption(f"Query Type: {content.get('query_type', 'N/A')}")

                    else:
                        # Error message
                        st.error(f"❌ {content.get('error', 'Query failed')}")

    # =================================================================
    # INFORMATION SECTION
    # =================================================================
    with st.expander("ℹ️ How to use the AI Assistant"):
        st.markdown("""
        **The AI Assistant can help you with:**

        📊 **Data Analysis:**
        - Sales analysis by period, product, customer
        - Revenue and profit calculations
        - Product performance metrics

        👥 **Customer Insights:**
        - Customer segmentation
        - Top customers by revenue
        - Customer retention analysis

        📦 **Inventory Management:**
        - Stock levels and availability
        - Low stock alerts
        - Inventory value calculations

        🏭 **Supplier Analytics:**
        - Supplier performance
        - Purchase order analysis
        - Supplier comparison

        **Example Questions:**
        - "What were the total sales in July?"
        - "Show me the top 10 products by profit"
        - "Which customers haven't ordered in the last 60 days?"
        - "What's the inventory value by category?"
        - "Compare sales between Q1 and Q2"

        **Tip:** The AI will provide insights in natural language along with detailed data tables!
        """)

        if not api_key or api_key.strip() == "":
            st.warning("""
            ⚠️ **OpenAI API Key not configured**

            The assistant is running in limited mode with pattern matching.
            Add your API key in the sidebar to enable full AI capabilities with GPT-3.5.
            
            Click on "🔑 OpenAI API Key Configuration" in the sidebar to add your key.
            """)
        else:
            st.success("✅ **API Key Active** - Full AI capabilities enabled with GPT-3.5!")

# ============================================================================
# MAIN APPLICATION ENTRY POINT
# ============================================================================

def main():
    """Main application function"""

    # Check login first
    if not check_password():
        return  # Stop here if not logged in

    # Show header
    show_header()

    # Show sidebar and get selected page
    selected_page = show_sidebar()

    # Load data
    data = load_data()

    if data is None:
        st.error("❌ Failed to load data. Please check if data files exist in the synthetic_data directory.")
        return

    # Route to appropriate page
    if selected_page == "🏠 Dashboard":
        show_dashboard(data)
    elif selected_page == "📦 Products":
        show_products_page(data)
    elif selected_page == "👥 Customers":
        show_customers_page(data)
    elif selected_page == "🏭 Suppliers":
        show_suppliers_page(data)
    elif selected_page == "🛒 Purchase Orders":
        show_purchase_orders_page(data)
    elif selected_page == "💰 Sales Orders":
        show_sales_orders_page(data)
    elif selected_page == "📊 Inventory":
        show_inventory_page(data)
    elif selected_page == "📈 Analytics":
        show_analytics_page(data)
    elif selected_page == "🔗 Supply Chain KG":
        show_knowledge_graph_page(data)
    elif selected_page == "💬 AI Assistant":
        show_ai_assistant_page(data)

if __name__ == "__main__":
    main()