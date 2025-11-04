"""
Natural Language to SQL Converter with GPT-3.5
===============================================
Converts natural language queries to SQL and executes them
against the medical instruments business database.

Author: AI Architecture Team
Phase: 2B - AI Assistant
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import json
import re
from datetime import datetime

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("Warning: OpenAI library not installed. Install with: pip install openai")


class NLToSQLConverter:
    """Converts natural language to SQL queries for the medical instruments database"""

    def __init__(self, data_dir: str = "./synthetic_data", api_key: Optional[str] = None):
        self.data_dir = data_dir
        self.client = None

        # Initialize natural language generator
        self.nl_generator = None

        if api_key and OPENAI_AVAILABLE:
            self.client = OpenAI(api_key=api_key)
            # Also initialize NL generator with same key
            try:
                from natural_language_generator import NaturalLanguageGenerator
                self.nl_generator = NaturalLanguageGenerator(api_key=api_key)
            except ImportError:
                print("Warning: Natural language generator not available")
                self.nl_generator = None

        # Load data
        self.load_data()

        # Build schema information for GPT
        self.schema_info = self._build_schema_info()

    def load_data(self):
        """Load all business data"""
        self.products = pd.read_csv(f'{self.data_dir}/products.csv')
        self.suppliers = pd.read_csv(f'{self.data_dir}/suppliers.csv')
        self.customers = pd.read_csv(f'{self.data_dir}/customers.csv')
        self.product_suppliers = pd.read_csv(f'{self.data_dir}/product_suppliers.csv')
        self.purchase_orders = pd.read_csv(f'{self.data_dir}/purchase_orders.csv')
        self.purchase_order_items = pd.read_csv(f'{self.data_dir}/purchase_order_items.csv')
        self.sales_orders = pd.read_csv(f'{self.data_dir}/sales_orders.csv')
        self.sales_order_items = pd.read_csv(f'{self.data_dir}/sales_order_items.csv')
        self.inventory = pd.read_csv(f'{self.data_dir}/inventory.csv')

        # Convert dates
        self.purchase_orders['po_date'] = pd.to_datetime(self.purchase_orders['po_date'])
        self.sales_orders['so_date'] = pd.to_datetime(self.sales_orders['so_date'])

        # Store dataframes in dict for easy access
        self.dataframes = {
            'products': self.products,
            'suppliers': self.suppliers,
            'customers': self.customers,
            'product_suppliers': self.product_suppliers,
            'purchase_orders': self.purchase_orders,
            'purchase_order_items': self.purchase_order_items,
            'sales_orders': self.sales_orders,
            'sales_order_items': self.sales_order_items,
            'inventory': self.inventory
        }

    def _build_schema_info(self) -> str:
        """Build comprehensive schema with exact columns and query patterns"""

        schema = f"""
DATABASE SCHEMA - Medical Instruments Business

CRITICAL: Always check which table contains which column!

===========================================
TABLE: sales_order_items ({len(self.sales_order_items)} records)
===========================================
Columns: {', '.join(self.sales_order_items.columns)}

Key columns:
- so_item_id: Line item ID  
- so_id: Links to sales_orders
- product_id: Links to products
- quantity_ordered: Units sold
- unit_selling_price: Price per unit
- line_total: Revenue for this line (quantity × price)
- profit_amount: Profit for this line
- gst_rate, discount_percent: Pricing details

===========================================
TABLE: sales_orders ({len(self.sales_orders)} records)
===========================================
Columns: {', '.join(self.sales_orders.columns)}

Key columns:
- so_id: Sales order ID (PRIMARY KEY)
- customer_id: Links to customers
- so_date: Order date (datetime type)
- so_status: Status (Delivered, Shipped, etc.)
- net_amount: Total order amount (after GST/discount)
- payment_status: Paid, Pending, etc.
- sales_person: Salesperson name

===========================================
TABLE: products ({len(self.products)} records)
===========================================
Columns: {', '.join(self.products.columns)}

Key columns:
- product_id: Product ID (PRIMARY KEY)
- product_name: Product name
- category: Product category
- sub_category: Sub-category
- manufacturer: Brand name

===========================================
TABLE: customers ({len(self.customers)} records)
===========================================
Columns: {', '.join(self.customers.columns)}

===========================================
COMMON QUERY PATTERNS (USE THESE!)
===========================================

1. SALES BY CATEGORY:
```python
# sales_order_items has line_total (revenue per line)
# products has category
sales_with_category = sales_order_items.merge(
    products[['product_id', 'category']], 
    on='product_id'
)
result = sales_with_category.groupby('category')['line_total'].sum().reset_index()
result.columns = ['Category', 'Total Sales']
result = result.sort_values('Total Sales', ascending=False)
```

2. TOP PRODUCTS BY REVENUE:
```python
# sales_order_items has line_total
# products has product_name
product_sales = sales_order_items.merge(
    products[['product_id', 'product_name']], 
    on='product_id'
)
result = product_sales.groupby('product_name')['line_total'].sum().reset_index()
result.columns = ['Product', 'Total Revenue']
result = result.sort_values('Total Revenue', ascending=False).head(10)
```

3. TOP PRODUCTS BY PROFIT:
```python
# sales_order_items has profit_amount
product_profit = sales_order_items.merge(
    products[['product_id', 'product_name']], 
    on='product_id'
)
result = product_profit.groupby('product_name')['profit_amount'].sum().reset_index()
result.columns = ['Product', 'Total Profit']
result = result.sort_values('Total Profit', ascending=False).head(10)
```

4. MONTHLY REVENUE:
```python
# sales_orders has so_date and net_amount
monthly = sales_orders.copy()
monthly['month'] = monthly['so_date'].dt.to_period('M').astype(str)
result = monthly.groupby('month')['net_amount'].sum().reset_index()
result.columns = ['Month', 'Revenue']
result = result.sort_values('Revenue', ascending=False)
```

5. BEST PRODUCT BY MONTH:
```python
# Need: so_date from sales_orders, product info from sales_order_items
sales_with_dates = sales_orders[['so_id', 'so_date']].merge(
    sales_order_items[['so_id', 'product_id', 'line_total']], 
    on='so_id'
)
sales_with_dates['month'] = sales_with_dates['so_date'].dt.to_period('M').astype(str)
sales_with_products = sales_with_dates.merge(
    products[['product_id', 'product_name']], 
    on='product_id'
)
result = sales_with_products.groupby(['month', 'product_name'])['line_total'].sum().reset_index()
result = result.sort_values('line_total', ascending=False).head(10)
result.columns = ['Month', 'Product', 'Revenue']
```

6. AVERAGE ORDER VALUE:
```python
# sales_orders has net_amount
result = sales_orders['net_amount'].mean()
```

7. CUSTOMERS BY CITY:
```python
# customers has city and customer_name
result = customers[customers['city'] == 'Bangalore'][['customer_name', 'customer_type', 'city']]
result.columns = ['Customer', 'Type', 'City']
```

===========================================
KEY RULES:
===========================================
1. line_total is in sales_order_items (revenue per line item)
2. net_amount is in sales_orders (total order amount)
3. profit_amount is in sales_order_items
4. so_date is in sales_orders (not in sales_order_items!)
5. To get sales by category: merge sales_order_items with products
6. To get monthly sales: use sales_orders (has so_date)
7. To get product performance by month: merge sales_orders → sales_order_items → products

ALWAYS:
- Assign final result to variable named 'result'
- Use user-friendly column names
- Sort results (usually descending for revenue/profit)
"""
        return schema.strip()

    def query_with_gpt(self, natural_language_query: str, conversation_history: List[Dict] = None) -> Dict[str, Any]:
        """Convert NL query to Pandas code using GPT-3.5 and execute with retry logic"""

        if not self.client:
            return {
                'success': False,
                'error': 'OpenAI API key not configured',
                'result': None
            }

        max_retries = 2  # Will try up to 2 times if query fails
        last_error = None

        for attempt in range(max_retries):
            try:
                # Build messages for GPT with STRICT prompting
                messages = [
                    {
                        "role": "system",
                        "content": f"""You are a Python pandas code generator for a medical instruments business database.

{self.schema_info}

CRITICAL REQUIREMENTS:
1. You MUST respond with ONLY valid JSON - no other text before or after
2. The "python_code" field MUST contain ONLY executable Python pandas code
3. NO explanations, comments, or natural language in "python_code"
4. ALWAYS assign the final result to a variable named 'result'
5. Use ONLY these dataframes: products, suppliers, customers, sales_orders, sales_order_items, purchase_orders, purchase_order_items, inventory, product_suppliers
6. Check the schema carefully - net_amount is in sales_orders, line_total is in sales_order_items
7. Follow the COMMON QUERY PATTERNS shown in the schema above

REQUIRED JSON FORMAT (respond with ONLY this, nothing else):
{{
    "explanation": "Brief explanation of what the query does",
    "query_type": "aggregation or filter or join or calculation",
    "python_code": "executable_python_code_here",
    "answer_format": "table or number or string"
}}

REMEMBER: 
- python_code must be EXECUTABLE pandas code, not explanations
- Always assign to 'result'
- Use \\n for line breaks in python_code
- No markdown, no code blocks, just the JSON
- FOLLOW THE EXAMPLES IN THE SCHEMA!
"""
                    }
                ]

                # If this is a retry, add the error context
                if attempt > 0 and last_error:
                    messages.append({
                        "role": "user",
                        "content": f"""The previous query failed with this error:
{last_error}

Please fix the code and try again. Make sure to:
1. Check which table has which columns
2. Use correct column names
3. Follow the query patterns shown in the schema"""
                    })

                # Add conversation history (only explanations, not full results)
                if conversation_history and attempt == 0:  # Only on first attempt
                    for msg in conversation_history[-3:]:  # Last 3 messages
                        if msg['role'] == 'user':
                            messages.append({
                                "role": "user",
                                "content": msg['content']
                            })
                        elif msg['role'] == 'assistant' and isinstance(msg['content'], dict):
                            if msg['content'].get('explanation'):
                                messages.append({
                                    "role": "assistant",
                                    "content": f"I analyzed: {msg['content']['explanation']}"
                                })

                # Add current query
                messages.append({
                    "role": "user",
                    "content": f"Query: {natural_language_query}\n\nRespond with ONLY the JSON format specified above."
                })

                # Call GPT-3.5 with stricter parameters
                response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    temperature=0.0,  # More deterministic
                    max_tokens=800,
                    response_format={"type": "json_object"}  # Force JSON response
                )

                # Parse response
                content = response.choices[0].message.content

                # Parse JSON
                try:
                    query_info = json.loads(content)

                    # Validate required fields
                    if 'python_code' not in query_info:
                        return {
                            'success': False,
                            'error': 'GPT response missing python_code field',
                            'result': None
                        }

                except json.JSONDecodeError as e:
                    # Try to extract JSON from response
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        try:
                            query_info = json.loads(json_match.group())
                        except:
                            return {
                                'success': False,
                                'error': f'Could not parse GPT response as JSON: {str(e)}',
                                'result': None,
                                'raw_response': content
                            }
                    else:
                        return {
                            'success': False,
                            'error': 'GPT did not return valid JSON',
                            'result': None,
                            'raw_response': content
                        }

                # Clean up python code (remove any markdown formatting)
                python_code = query_info['python_code']
                python_code = python_code.replace('```python', '').replace('```', '').strip()

                # Validate the code doesn't contain natural language
                if python_code.startswith('To ') or python_code.startswith('First') or 'we need to' in python_code.lower():
                    last_error = 'GPT returned explanation text instead of code'
                    continue  # Retry

                # Execute the query
                result = self._execute_pandas_query(python_code)

                # Check for execution errors
                if isinstance(result, str) and ('Error' in result or 'error' in result):
                    last_error = result
                    if attempt < max_retries - 1:
                        print(f"Query failed (attempt {attempt + 1}/{max_retries}), retrying...")
                        continue  # Retry with error context
                    else:
                        return {
                            'success': False,
                            'error': result,
                            'python_code': python_code,
                            'result': None,
                            'attempts': attempt + 1
                        }

                # ========================================================
                # SUCCESS - GENERATE NATURAL LANGUAGE EXPLANATION
                # ========================================================
                nl_response = None
                if self.nl_generator and result is not None:
                    try:
                        # Get knowledge graph context
                        from natural_language_generator import get_kg_context_for_result
                        kg_context = get_kg_context_for_result(
                            result,
                            natural_language_query,
                            self.dataframes
                        )

                        # Generate natural language response
                        nl_response = self.nl_generator.generate_response(
                            query=natural_language_query,
                            result=result,
                            python_code=python_code,
                            explanation=query_info.get('explanation', ''),
                            kg_context=kg_context
                        )
                    except Exception as e:
                        print(f"Could not generate natural language: {str(e)}")
                        nl_response = None

                return {
                    'success': True,
                    'explanation': query_info.get('explanation', 'Query executed successfully'),
                    'nl_response': nl_response,
                    'query_type': query_info.get('query_type', 'custom'),
                    'python_code': python_code,
                    'result': result,
                    'answer_format': query_info.get('answer_format', 'table'),
                    'attempts': attempt + 1
                }

            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    continue
                else:
                    return {
                        'success': False,
                        'error': f'Error processing query after {attempt + 1} attempts: {str(e)}',
                        'result': None
                    }

        # If we get here, all retries failed
        return {
            'success': False,
            'error': f'Query failed after {max_retries} attempts. Last error: {last_error}',
            'result': None
        }

    def _execute_pandas_query(self, code: str) -> Any:
        """Safely execute pandas query code with enhanced error reporting"""
        try:
            # Create safe namespace with dataframes
            namespace = {
                'pd': pd,
                'np': np,
                'products': self.products,
                'suppliers': self.suppliers,
                'customers': self.customers,
                'sales_orders': self.sales_orders,
                'sales_order_items': self.sales_order_items,
                'purchase_orders': self.purchase_orders,
                'purchase_order_items': self.purchase_order_items,
                'inventory': self.inventory,
                'product_suppliers': self.product_suppliers,
                'datetime': datetime
            }

            # Execute code
            exec(code, namespace)

            # Get result variable
            if 'result' in namespace:
                return namespace['result']
            else:
                # Try to find the result variable
                for key in reversed(list(namespace.keys())):
                    if key not in ['pd', 'np', 'datetime'] and not key.startswith('_'):
                        value = namespace[key]
                        if isinstance(value, (pd.DataFrame, pd.Series, int, float)):
                            return value
                return None

        except KeyError as e:
            # Column not found - provide helpful error message
            column_name = str(e).replace("'", "")
            error_msg = f"Error executing query: Column not found: '{column_name}'\n\n"
            error_msg += "This usually means the code tried to access a column that doesn't exist.\n"
            error_msg += f"Available columns:\n"
            error_msg += f"- sales_orders: {', '.join(self.sales_orders.columns)}\n"
            error_msg += f"- sales_order_items: {', '.join(self.sales_order_items.columns)}\n"
            error_msg += f"- products: {', '.join(self.products.columns)}\n"
            return error_msg

        except AttributeError as e:
            # Attribute error - often .dt on non-datetime
            return f"Error executing query: {str(e)}\n\nTip: Make sure date columns are properly accessed."

        except Exception as e:
            return f"Error executing query: {str(e)}"

    def query_with_pattern_matching(self, query: str) -> Dict[str, Any]:
        """Simple pattern matching for common queries (fallback when GPT unavailable)"""
        query_lower = query.lower()

        # Sales queries
        if 'sales' in query_lower or 'revenue' in query_lower:
            if 'july' in query_lower or 'jul' in query_lower:
                result = self._get_sales_for_month('2024-07')
                return {
                    'success': True,
                    'explanation': 'Sales data for July 2024',
                    'result': result,
                    'query_type': 'aggregation',
                    'answer_format': 'table'
                }
            elif 'category' in query_lower:
                result = self._get_sales_by_category()
                return {
                    'success': True,
                    'explanation': 'Sales breakdown by product category',
                    'result': result,
                    'query_type': 'aggregation',
                    'answer_format': 'table'
                }

        # Product queries
        elif 'product' in query_lower:
            if 'top' in query_lower:
                result = self._get_top_products()
                return {
                    'success': True,
                    'explanation': 'Top 10 products by revenue',
                    'result': result,
                    'query_type': 'aggregation',
                    'answer_format': 'table'
                }
            elif 'avoid' in query_lower or 'low' in query_lower and 'profit' in query_lower:
                result = self._get_low_performing_products()
                return {
                    'success': True,
                    'explanation': 'Products with low profit and low sales - consider discontinuing',
                    'result': result,
                    'query_type': 'aggregation',
                    'answer_format': 'table'
                }

        # Customer queries
        elif 'customer' in query_lower:
            if 'top' in query_lower:
                result = self._get_top_customers()
                return {
                    'success': True,
                    'explanation': 'Top 10 customers by lifetime value',
                    'result': result,
                    'query_type': 'aggregation',
                    'answer_format': 'table'
                }

        # Inventory queries
        elif 'inventory' in query_lower or 'stock' in query_lower:
            if 'low' in query_lower:
                result = self._get_low_stock_items()
                return {
                    'success': True,
                    'explanation': 'Products with stock below minimum level',
                    'result': result,
                    'query_type': 'filter',
                    'answer_format': 'table'
                }

        return {
            'success': False,
            'error': 'Could not understand query. Please rephrase or use GPT mode.',
            'result': None
        }

    def _get_sales_for_month(self, month_str: str) -> pd.DataFrame:
        """Get sales for specific month"""
        monthly = self.sales_orders.copy()
        monthly['month'] = monthly['so_date'].dt.to_period('M').astype(str)
        result = monthly[monthly['month'] == month_str].agg({
            'so_id': 'count',
            'net_amount': 'sum'
        })
        return pd.DataFrame({'Metric': ['Order Count', 'Total Revenue'],
                           'Value': [result['so_id'], f"₹{result['net_amount']:,.2f}"]})

    def _get_sales_by_category(self) -> pd.DataFrame:
        """Get sales by product category"""
        sales_with_products = self.sales_order_items.merge(
            self.products[['product_id', 'category']],
            on='product_id'
        )
        result = sales_with_products.groupby('category')['line_total'].sum().reset_index()
        result = result.sort_values('line_total', ascending=False)
        result['line_total'] = result['line_total'].apply(lambda x: f"₹{x:,.2f}")
        result.columns = ['Category', 'Total Sales']
        return result

    def _get_top_products(self, n: int = 10) -> pd.DataFrame:
        """Get top N products by revenue"""
        product_sales = self.sales_order_items.merge(
            self.products[['product_id', 'product_name']],
            on='product_id'
        )
        result = product_sales.groupby('product_name')['line_total'].sum().reset_index()
        result = result.sort_values('line_total', ascending=False).head(n)
        result['line_total'] = result['line_total'].apply(lambda x: f"₹{x:,.2f}")
        result.columns = ['Product Name', 'Total Revenue']
        return result

    def _get_low_performing_products(self, n: int = 15) -> pd.DataFrame:
        """Get products with low profit and low sales"""
        product_sales = self.sales_order_items.merge(
            self.products[['product_id', 'product_name', 'category']],
            on='product_id'
        )

        # Aggregate by product
        agg = product_sales.groupby(['product_name', 'category']).agg({
            'profit_amount': 'sum',
            'quantity_ordered': 'sum',
            'line_total': 'sum'
        }).reset_index()

        # Calculate thresholds (bottom 25%)
        profit_threshold = agg['profit_amount'].quantile(0.25)
        sales_threshold = agg['quantity_ordered'].quantile(0.25)

        # Filter low performers
        low_performers = agg[
            (agg['profit_amount'] < profit_threshold) &
            (agg['quantity_ordered'] < sales_threshold)
        ].copy()

        # Calculate combined score
        low_performers['score'] = low_performers['profit_amount'] + low_performers['line_total']
        low_performers = low_performers.sort_values('score').head(n)

        # Format for display
        low_performers['profit_amount'] = low_performers['profit_amount'].apply(lambda x: f"₹{x:,.0f}")
        low_performers['line_total'] = low_performers['line_total'].apply(lambda x: f"₹{x:,.0f}")

        result = low_performers[['product_name', 'category', 'quantity_ordered', 'profit_amount', 'line_total']]
        result.columns = ['Product Name', 'Category', 'Units Sold', 'Total Profit', 'Total Revenue']

        return result

    def _get_top_customers(self, n: int = 10) -> pd.DataFrame:
        """Get top N customers by revenue"""
        customer_sales = self.sales_orders.groupby('customer_id')['net_amount'].sum().reset_index()
        customer_sales = customer_sales.merge(
            self.customers[['customer_id', 'customer_name']],
            on='customer_id'
        )
        result = customer_sales.sort_values('net_amount', ascending=False).head(n)
        result['net_amount'] = result['net_amount'].apply(lambda x: f"₹{x:,.2f}")
        result = result[['customer_name', 'net_amount']]
        result.columns = ['Customer Name', 'Total Revenue']
        return result

    def _get_low_stock_items(self) -> pd.DataFrame:
        """Get products with low stock"""
        inventory_with_products = self.inventory.merge(
            self.products[['product_id', 'product_name', 'min_stock_level']],
            on='product_id'
        )
        product_stock = inventory_with_products.groupby(['product_id', 'product_name', 'min_stock_level']).agg({
            'quantity_available': 'sum'
        }).reset_index()
        low_stock = product_stock[product_stock['quantity_available'] < product_stock['min_stock_level']]
        low_stock = low_stock.sort_values('quantity_available')
        low_stock = low_stock[['product_name', 'quantity_available', 'min_stock_level']]
        low_stock.columns = ['Product Name', 'Current Stock', 'Min Stock Level']
        return low_stock


# Example usage
if __name__ == "__main__":
    # Test without API key
    converter = NLToSQLConverter()

    print("Testing pattern matching queries:")
    print("=" * 70)

    queries = [
        "What were the total sales in July?",
        "Show me sales by category",
        "What are the top 10 products?",
        "Which items have low stock?",
        "Tell me products which has to be avoided due to less profit and sales"
    ]

    for query in queries:
        print(f"\nQuery: {query}")
        result = converter.query_with_pattern_matching(query)
        if result['success']:
            print("Result:")
            if isinstance(result['result'], pd.DataFrame):
                print(result['result'].to_string(index=False))
        else:
            print(f"Error: {result['error']}")
        print("-" * 70)