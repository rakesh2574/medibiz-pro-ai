"""
Knowledge Graph Builder for Medical Instruments Business
=========================================================
Builds a comprehensive knowledge graph connecting all business entities
for advanced Graph RAG-powered querying.

Author: AI Architecture Team
Phase: 2B - AI Assistant with Graph RAG
"""

import pandas as pd
import numpy as np
import networkx as nx
import json
from datetime import datetime
from typing import Dict, List, Tuple, Any
import pickle


class BusinessKnowledgeGraph:
    """Builds and manages knowledge graph for the medical instruments business"""

    def __init__(self, data_dir: str = "./synthetic_data"):
        self.data_dir = data_dir
        self.graph = nx.MultiDiGraph()
        self.entity_metadata = {}
        self.relationship_types = set()

        # Load all data
        self.load_data()

    def load_data(self):
        """Load all business data"""
        print("Loading business data...")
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

        print("✓ Data loaded successfully")

    def build_graph(self):
        """Build complete knowledge graph with all relationships"""
        print("\nBuilding knowledge graph...")

        # Add all entities
        self._add_product_nodes()
        self._add_customer_nodes()
        self._add_supplier_nodes()
        self._add_order_nodes()

        # Add all relationships
        self._add_product_supplier_edges()
        self._add_purchase_order_edges()
        self._add_sales_order_edges()
        self._add_inventory_edges()
        self._add_derived_relationships()

        print(f"\n✓ Knowledge graph built successfully")
        print(f"  Nodes: {self.graph.number_of_nodes():,}")
        print(f"  Edges: {self.graph.number_of_edges():,}")
        print(f"  Relationship types: {len(self.relationship_types)}")

    def _add_product_nodes(self):
        """Add product nodes with attributes"""
        for _, product in self.products.iterrows():
            node_id = f"PRODUCT_{product['product_id']}"

            self.graph.add_node(
                node_id,
                type='product',
                product_id=product['product_id'],
                name=product['product_name'],
                category=product['category'],
                sub_category=product['sub_category'],
                manufacturer=product['manufacturer'],
                hsn_code=product['hsn_code'],
                uom=product['unit_of_measurement'],
                min_stock=product['min_stock_level'],
                max_stock=product['max_stock_level'],
                is_active=product['is_active'],
                license_required=product['regulatory_license_required']
            )

            self.entity_metadata[node_id] = {
                'type': 'product',
                'name': product['product_name'],
                'category': product['category']
            }

        print(f"  ✓ Added {len(self.products)} product nodes")

    def _add_customer_nodes(self):
        """Add customer nodes with attributes"""
        for _, customer in self.customers.iterrows():
            node_id = f"CUSTOMER_{customer['customer_id']}"

            self.graph.add_node(
                node_id,
                type='customer',
                customer_id=customer['customer_id'],
                name=customer['customer_name'],
                customer_type=customer['customer_type'],
                category=customer['customer_category'],
                city=customer['city'],
                state=customer['state'],
                credit_limit=customer['credit_limit'],
                payment_terms=customer['payment_terms'],
                is_active=customer['is_active']
            )

            self.entity_metadata[node_id] = {
                'type': 'customer',
                'name': customer['customer_name'],
                'customer_type': customer['customer_type']
            }

        print(f"  ✓ Added {len(self.customers)} customer nodes")

    def _add_supplier_nodes(self):
        """Add supplier nodes with attributes"""
        for _, supplier in self.suppliers.iterrows():
            node_id = f"SUPPLIER_{supplier['supplier_id']}"

            self.graph.add_node(
                node_id,
                type='supplier',
                supplier_id=supplier['supplier_id'],
                name=supplier['supplier_name'],
                city=supplier['city'],
                state=supplier['state'],
                payment_terms=supplier['payment_terms'],
                lead_time_days=supplier['lead_time_days'],
                rating=supplier['rating'],
                is_active=supplier['is_active']
            )

            self.entity_metadata[node_id] = {
                'type': 'supplier',
                'name': supplier['supplier_name'],
                'rating': supplier['rating']
            }

        print(f"  ✓ Added {len(self.suppliers)} supplier nodes")

    def _add_order_nodes(self):
        """Add purchase and sales order nodes"""
        # Add purchase orders
        for _, po in self.purchase_orders.iterrows():
            node_id = f"PO_{po['po_id']}"

            self.graph.add_node(
                node_id,
                type='purchase_order',
                po_id=po['po_id'],
                po_date=po['po_date'].strftime('%Y-%m-%d'),
                status=po['po_status'],
                total_amount=po['net_amount'],
                payment_status=po['payment_status']
            )

        # Add sales orders
        for _, so in self.sales_orders.iterrows():
            node_id = f"SO_{so['so_id']}"

            self.graph.add_node(
                node_id,
                type='sales_order',
                so_id=so['so_id'],
                so_date=so['so_date'].strftime('%Y-%m-%d'),
                status=so['so_status'],
                total_amount=so['net_amount'],
                payment_status=so['payment_status']
            )

        print(f"  ✓ Added {len(self.purchase_orders)} PO and {len(self.sales_orders)} SO nodes")

    def _add_product_supplier_edges(self):
        """Add product-supplier relationships"""
        for _, ps in self.product_suppliers.iterrows():
            self.graph.add_edge(
                f"SUPPLIER_{ps['supplier_id']}",
                f"PRODUCT_{ps['product_id']}",
                relationship='SUPPLIES',
                is_primary=ps['is_primary_supplier'],
                unit_price=ps['unit_price'],
                lead_time_days=ps['lead_time_days']
            )
            self.relationship_types.add('SUPPLIES')

        print(f"  ✓ Added {len(self.product_suppliers)} supplier-product relationships")

    def _add_purchase_order_edges(self):
        """Add purchase order relationships"""
        # PO to Supplier
        for _, po in self.purchase_orders.iterrows():
            self.graph.add_edge(
                f"SUPPLIER_{po['supplier_id']}",
                f"PO_{po['po_id']}",
                relationship='RECEIVED_PO',
                amount=po['net_amount'],
                date=po['po_date'].strftime('%Y-%m-%d')
            )
            self.relationship_types.add('RECEIVED_PO')

        # PO Items to Products
        for _, item in self.purchase_order_items.iterrows():
            self.graph.add_edge(
                f"PO_{item['po_id']}",
                f"PRODUCT_{item['product_id']}",
                relationship='CONTAINS_ITEM',
                quantity=item['quantity_ordered'],
                unit_price=item['unit_price'],
                total=item['line_total']
            )
            self.relationship_types.add('CONTAINS_ITEM')

        print(f"  ✓ Added {len(self.purchase_orders) + len(self.purchase_order_items)} PO relationships")

    def _add_sales_order_edges(self):
        """Add sales order relationships"""
        # SO to Customer
        for _, so in self.sales_orders.iterrows():
            self.graph.add_edge(
                f"CUSTOMER_{so['customer_id']}",
                f"SO_{so['so_id']}",
                relationship='PLACED_ORDER',
                amount=so['net_amount'],
                date=so['so_date'].strftime('%Y-%m-%d')
            )
            self.relationship_types.add('PLACED_ORDER')

        # SO Items to Products
        for _, item in self.sales_order_items.iterrows():
            self.graph.add_edge(
                f"SO_{item['so_id']}",
                f"PRODUCT_{item['product_id']}",
                relationship='ORDERED_ITEM',
                quantity=item['quantity_ordered'],
                unit_price=item['unit_selling_price'],
                profit=item['profit_amount'],
                total=item['line_total']
            )
            self.relationship_types.add('ORDERED_ITEM')

        print(f"  ✓ Added {len(self.sales_orders) + len(self.sales_order_items)} SO relationships")

    def _add_inventory_edges(self):
        """Add inventory relationships"""
        for _, inv in self.inventory.iterrows():
            self.graph.add_edge(
                f"PRODUCT_{inv['product_id']}",
                f"INV_{inv['inventory_id']}",
                relationship='HAS_INVENTORY',
                quantity=inv['quantity_available'],
                batch=inv['batch_number'],
                location=inv['warehouse_location']
            )
            self.relationship_types.add('HAS_INVENTORY')

        print(f"  ✓ Added {len(self.inventory)} inventory relationships")

    def _add_derived_relationships(self):
        """Add derived relationships based on patterns"""
        print("  → Computing derived relationships...")

        # Customer purchase patterns
        customer_products = self.sales_order_items.merge(
            self.sales_orders[['so_id', 'customer_id']],
            on='so_id'
        )

        cust_prod_agg = customer_products.groupby(['customer_id', 'product_id']).agg({
            'quantity_ordered': 'sum',
            'profit_amount': 'sum',
            'so_id': 'count'
        }).reset_index()
        cust_prod_agg.columns = ['customer_id', 'product_id', 'total_qty', 'total_profit', 'order_count']

        for _, row in cust_prod_agg.iterrows():
            self.graph.add_edge(
                f"CUSTOMER_{row['customer_id']}",
                f"PRODUCT_{row['product_id']}",
                relationship='FREQUENTLY_BUYS',
                total_quantity=row['total_qty'],
                total_profit=row['total_profit'],
                order_count=row['order_count']
            )

        self.relationship_types.add('FREQUENTLY_BUYS')
        print(f"    ✓ Added {len(cust_prod_agg)} customer purchase pattern relationships")

        # Category preferences
        category_purchases = customer_products.merge(
            self.products[['product_id', 'category']],
            on='product_id'
        )

        cat_agg = category_purchases.groupby(['customer_id', 'category'])['line_total'].sum().reset_index()

        for _, row in cat_agg.iterrows():
            if row['line_total'] > 100000:  # Significant purchases
                self.graph.add_edge(
                    f"CUSTOMER_{row['customer_id']}",
                    row['category'],
                    relationship='PREFERS_CATEGORY',
                    total_spent=row['line_total']
                )

        self.relationship_types.add('PREFERS_CATEGORY')
        print(f"    ✓ Added category preference relationships")

        # Supplier product specialization
        supplier_products = self.purchase_order_items.merge(
            self.purchase_orders[['po_id', 'supplier_id']],
            on='po_id'
        ).merge(
            self.products[['product_id', 'category']],
            on='product_id'
        )

        supp_cat = supplier_products.groupby(['supplier_id', 'category'])['line_total'].sum().reset_index()

        for _, row in supp_cat.iterrows():
            self.graph.add_edge(
                f"SUPPLIER_{row['supplier_id']}",
                row['category'],
                relationship='SPECIALIZES_IN',
                total_value=row['line_total']
            )

        self.relationship_types.add('SPECIALIZES_IN')
        print(f"    ✓ Added supplier specialization relationships")

    def get_entity_context(self, entity_id: str, max_depth: int = 2) -> Dict[str, Any]:
        """Get contextual information about an entity"""
        if entity_id not in self.graph:
            return {}

        context = {
            'entity': dict(self.graph.nodes[entity_id]),
            'connections': {
                'incoming': [],
                'outgoing': []
            }
        }

        # Get immediate connections
        for predecessor in self.graph.predecessors(entity_id):
            edge_data = list(self.graph.get_edge_data(predecessor, entity_id).values())[0]
            context['connections']['incoming'].append({
                'from': predecessor,
                'relationship': edge_data.get('relationship'),
                'attributes': edge_data
            })

        for successor in self.graph.successors(entity_id):
            edge_data = list(self.graph.get_edge_data(entity_id, successor).values())[0]
            context['connections']['outgoing'].append({
                'to': successor,
                'relationship': edge_data.get('relationship'),
                'attributes': edge_data
            })

        return context

    def find_paths(self, source: str, target: str, max_length: int = 4) -> List[List[str]]:
        """Find all paths between two entities"""
        try:
            paths = list(nx.all_simple_paths(self.graph, source, target, cutoff=max_length))
            return paths
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            return []

    def get_related_entities(self, entity_id: str, relationship_type: str = None,
                             max_results: int = 10) -> List[Dict[str, Any]]:
        """Get entities related by specific relationship"""
        related = []

        for successor in self.graph.successors(entity_id):
            edge_data = list(self.graph.get_edge_data(entity_id, successor).values())[0]

            if relationship_type is None or edge_data.get('relationship') == relationship_type:
                related.append({
                    'entity_id': successor,
                    'relationship': edge_data.get('relationship'),
                    'attributes': edge_data,
                    'node_data': dict(self.graph.nodes[successor])
                })

        return related[:max_results]

    def save_graph(self, filepath: str = "./knowledge_graph.pkl"):
        """Save knowledge graph to file"""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'graph': self.graph,
                'entity_metadata': self.entity_metadata,
                'relationship_types': self.relationship_types
            }, f)
        print(f"\n✓ Knowledge graph saved to {filepath}")

    @classmethod
    def load_graph(cls, filepath: str = "./knowledge_graph.pkl"):
        """Load knowledge graph from file"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)

        kg = cls.__new__(cls)
        kg.graph = data['graph']
        kg.entity_metadata = data['entity_metadata']
        kg.relationship_types = data['relationship_types']

        return kg

    def get_graph_statistics(self) -> Dict[str, Any]:
        """Get statistics about the knowledge graph"""
        node_types = {}
        for node, data in self.graph.nodes(data=True):
            node_type = data.get('type', 'unknown')
            node_types[node_type] = node_types.get(node_type, 0) + 1

        return {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'node_types': node_types,
            'relationship_types': list(self.relationship_types),
            'density': nx.density(self.graph),
            'is_connected': nx.is_weakly_connected(self.graph)
        }


def main():
    """Build and save knowledge graph"""
    print("=" * 70)
    print("Building Medical Instruments Business Knowledge Graph")
    print("=" * 70)
    print()

    # Initialize and build
    kg = BusinessKnowledgeGraph()
    kg.build_graph()

    # Get statistics
    stats = kg.get_graph_statistics()
    print("\n" + "=" * 70)
    print("Knowledge Graph Statistics")
    print("=" * 70)
    print(f"Total Nodes: {stats['total_nodes']:,}")
    print(f"Total Edges: {stats['total_edges']:,}")
    print(f"Graph Density: {stats['density']:.4f}")
    print(f"Connected: {stats['is_connected']}")
    print("\nNode Types:")
    for node_type, count in stats['node_types'].items():
        print(f"  {node_type}: {count:,}")
    print("\nRelationship Types:")
    for rel_type in stats['relationship_types']:
        print(f"  • {rel_type}")

    # Save graph
    kg.save_graph()

    print("\n" + "=" * 70)
    print("✅ Knowledge Graph Build Complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()