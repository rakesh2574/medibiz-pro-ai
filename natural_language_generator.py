"""
Natural Language Response Generator
====================================
Converts query results into executive-friendly natural language explanations
using GPT-3.5 and knowledge graph context.

Author: AI Architecture Team
Phase: 2C - Natural Language Enhancement
"""

import pandas as pd
from typing import Any, Dict, Optional
from openai import OpenAI


class NaturalLanguageGenerator:
    """Generates natural language explanations for query results"""

    def __init__(self, api_key: Optional[str] = None):
        self.client = None
        if api_key:
            try:
                self.client = OpenAI(api_key=api_key)
            except:
                pass

    def generate_response(self,
                          query: str,
                          result: Any,
                          python_code: str,
                          explanation: str,
                          kg_context: Optional[Dict] = None) -> Optional[str]:
        """
        Convert query results to natural language explanation

        Args:
            query: Original user question
            result: Query result (DataFrame, number, or string)
            python_code: Python code that generated the result
            explanation: Technical explanation from GPT
            kg_context: Context from knowledge graph

        Returns:
            Natural language explanation or None if generation fails
        """

        if not self.client:
            return None

        # Prepare result summary
        result_summary = self._prepare_result_summary(result)

        # Prepare knowledge graph context
        kg_info = self._prepare_kg_context(kg_context) if kg_context else ""

        # Create prompt for natural language generation
        messages = [
            {
                "role": "system",
                "content": """You are an expert business analyst explaining data insights to executives.

Your task is to convert query results into clear, actionable insights.

Guidelines:
1. Start with the main finding (answer the question directly)
2. Provide 2-3 key insights using bullet points
3. Add context and patterns when relevant
4. Use specific numbers and percentages
5. Make it actionable with implications or recommendations
6. Keep it concise (3-5 sentences + bullets)

Formatting:
- Use emojis sparingly: 💡 (insights), 📈 (trends), ⚠️ (warnings), 🏆 (achievements)
- Use **bold** for key numbers
- Use bullet points (•) for lists
- Professional but conversational tone

Example structure:
[Main finding with key number]

Key insights:
• [Insight 1 with specific data]
• [Insight 2 with context]
• [Insight 3 with comparison]

[Optional: Pattern or recommendation]
"""
            },
            {
                "role": "user",
                "content": f"""Question: {query}

Technical explanation: {explanation}

Result:
{result_summary}

{kg_info}

Generate a natural language explanation of this result."""
            }
        ]

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                temperature=0.7,
                max_tokens=400
            )

            return response.choices[0].message.content

        except Exception as e:
            print(f"Error generating natural language: {str(e)}")
            return None

    def _prepare_result_summary(self, result: Any) -> str:
        """Prepare a summary of the result for GPT"""

        if isinstance(result, pd.DataFrame):
            summary = f"Data table with {len(result)} rows:\n\n"

            # Add column information
            summary += f"Columns: {', '.join(result.columns)}\n\n"

            # Add sample data (first 5 rows)
            if len(result) > 0:
                summary += "Sample data:\n"
                summary += result.head(5).to_string(index=False)

                # Add summary statistics for numeric columns
                numeric_cols = result.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    summary += "\n\nSummary statistics:\n"
                    for col in numeric_cols:
                        if result[col].notna().sum() > 0:
                            summary += f"- {col}: Total={result[col].sum():,.0f}, "
                            summary += f"Avg={result[col].mean():,.0f}, "
                            summary += f"Max={result[col].max():,.0f}\n"

            return summary

        elif isinstance(result, (int, float)):
            return f"Single numeric value: {result:,.2f}"

        else:
            return str(result)

    def _prepare_kg_context(self, kg_context: Dict) -> str:
        """Format knowledge graph context for GPT"""

        if not kg_context:
            return ""

        context_str = "\nAdditional business context:\n"

        if 'top_products' in kg_context:
            context_str += f"- Top products: {', '.join(kg_context['top_products'][:3])}\n"

        if 'top_customers' in kg_context:
            context_str += f"- Top customers: {', '.join(kg_context['top_customers'][:3])}\n"

        if 'category_breakdown' in kg_context:
            context_str += f"- Category breakdown available\n"

        if 'trend' in kg_context:
            context_str += f"- Trend: {kg_context['trend']}\n"

        if 'comparison' in kg_context:
            context_str += f"- Comparison: {kg_context['comparison']}\n"

        return context_str

    def generate_chart_suggestion(self, result: Any, query_type: str) -> Optional[str]:
        """Suggest appropriate chart type for the result"""

        if not isinstance(result, pd.DataFrame) or len(result) == 0:
            return None

        # Suggest chart based on data characteristics
        if query_type == 'aggregation':
            if len(result) <= 10:
                return 'bar'
            elif len(result) <= 30:
                return 'horizontal_bar'
            else:
                return 'line'
        elif query_type == 'trend':
            return 'line'
        elif query_type == 'comparison':
            return 'bar'

        return 'table'


# Helper functions for knowledge graph integration
def get_kg_context_for_result(result: Any, query: str, data: Dict) -> Dict:
    """
    Extract relevant context from knowledge graph based on query result

    Args:
        result: Query result
        query: Original query
        data: All business data

    Returns:
        Dictionary with relevant context
    """

    context = {}
    query_lower = query.lower()

    # If query mentions months/time period
    if 'month' in query_lower or 'when' in query_lower:
        context['trend'] = 'Temporal analysis'

        # Try to extract month from result
        if isinstance(result, pd.DataFrame) and 'Month' in result.columns:
            month_value = result.iloc[0]['Month'] if len(result) > 0 else None
            if month_value:
                context['time_period'] = month_value

    # If query mentions products
    if 'product' in query_lower:
        # Get top 3 products overall
        product_sales = data['sales_order_items'].merge(
            data['products'][['product_id', 'product_name']],
            on='product_id'
        )
        top_products = product_sales.groupby('product_name')['line_total'].sum().nlargest(3)
        context['top_products'] = top_products.index.tolist()

    # If query mentions customers
    if 'customer' in query_lower:
        # Get top 3 customers overall
        customer_sales = data['sales_orders'].merge(
            data['customers'][['customer_id', 'customer_name']],
            on='customer_id'
        )
        top_customers = customer_sales.groupby('customer_name')['net_amount'].sum().nlargest(3)
        context['top_customers'] = top_customers.index.tolist()

    # If query mentions categories
    if 'category' in query_lower or 'categories' in query_lower:
        categories = data['products']['category'].unique().tolist()
        context['categories'] = categories[:5]

    # Add comparison context if multiple values
    if isinstance(result, pd.DataFrame) and len(result) > 1:
        # Check if there are numeric columns for comparison
        numeric_cols = result.select_dtypes(include=['number']).columns
        if len(numeric_cols) > 0:
            col = numeric_cols[0]
            max_val = result[col].max()
            min_val = result[col].min()
            if max_val > min_val:
                pct_diff = ((max_val - min_val) / min_val * 100) if min_val > 0 else 0
                context['comparison'] = f"{pct_diff:.1f}% difference between highest and lowest"

    return context


def format_result_with_nl(result_data: Dict, nl_response: Optional[str]) -> str:
    """
    Format the result display with natural language first

    Args:
        result_data: Query result data
        nl_response: Natural language explanation

    Returns:
        Formatted markdown string
    """

    output = ""

    # Show natural language explanation first
    if nl_response:
        output += f"{nl_response}\n\n"
    else:
        # Fallback to technical explanation
        if result_data.get('explanation'):
            output += f"💡 {result_data['explanation']}\n\n"

    return output