"""
Configuration file for MediBiz Pro
===================================
Keep this file private - DO NOT commit to git!
Add config.py to your .gitignore file

Author: AI Architecture Team
Version: 1.0
"""

# ============================================================================
# OpenAI API Configuration
# ============================================================================

# API key should be entered through the application UI
# DO NOT hardcode your API key here for security reasons
# Get your API key from: https://platform.openai.com/api-keys
OPENAI_API_KEY = None  # Enter via UI sidebar when deploying to Streamlit Cloud


# ============================================================================
# Application Settings
# ============================================================================

APP_TITLE = "MediBiz Pro"
APP_SUBTITLE = "Medical & Pharmaceutical Instruments Business Management System"
APP_ICON = "🏥"
APP_VERSION = "1.0.0"


# ============================================================================
# Data Configuration
# ============================================================================

# Data directory (relative to app.py location)
DATA_DIR = "./synthetic_data"

# Knowledge graph file path
KNOWLEDGE_GRAPH_PATH = "./knowledge_graph.pkl"


# ============================================================================
# UI Configuration
# ============================================================================

# Primary color scheme
PRIMARY_COLOR = "#1f77b4"
SECONDARY_COLOR = "#ff7f0e"
SUCCESS_COLOR = "#2ca02c"
WARNING_COLOR = "#ff9800"
ERROR_COLOR = "#d62728"

# Page layout
PAGE_LAYOUT = "wide"
INITIAL_SIDEBAR_STATE = "expanded"


# ============================================================================
# Business Configuration
# ============================================================================

# Currency symbol
CURRENCY_SYMBOL = "₹"

# GST Rates
GST_RATES = [5, 12, 18, 28]

# Payment terms options
PAYMENT_TERMS = ["Net 15", "Net 30", "Net 45", "Net 60", "Due on Receipt"]

# Order status options
ORDER_STATUS_OPTIONS = ["Confirmed", "Pending", "Shipped", "Delivered", "Cancelled"]
PAYMENT_STATUS_OPTIONS = ["Paid", "Pending", "Partially_Paid", "Overdue"]


# ============================================================================
# Analytics Configuration
# ============================================================================

# Customer segmentation thresholds
RFM_RECENCY_DAYS = 90
RFM_FREQUENCY_ORDERS = 5
RFM_MONETARY_AMOUNT = 500000

# Low stock threshold multiplier
LOW_STOCK_MULTIPLIER = 0.8

# Forecast periods (months)
FORECAST_PERIODS = 3


# ============================================================================
# AI Assistant Configuration
# ============================================================================

# Enable/disable AI features
AI_ASSISTANT_ENABLED = True

# GPT model to use
GPT_MODEL = "gpt-3.5-turbo"

# Maximum conversation history to maintain
MAX_CONVERSATION_HISTORY = 10

# Enable pattern matching fallback (when API key not available)
ENABLE_PATTERN_MATCHING = True


# ============================================================================
# Export Configuration
# ============================================================================

# Default export formats
EXPORT_FORMATS = ["CSV", "Excel"]

# Date format for exports
EXPORT_DATE_FORMAT = "%Y-%m-%d"


# ============================================================================
# Development Settings
# ============================================================================

# Enable debug mode (shows additional info)
DEBUG_MODE = False

# Show query details in AI Assistant
SHOW_QUERY_DETAILS = True

# Cache timeout (seconds)
CACHE_TTL = 3600