"""
Supply Chain Knowledge Graph — Blast Radius Analysis Page
=========================================================
Interactive D3.js-powered knowledge graph visualization embedded in Streamlit.
Shows supply chain relationships, blast radius analysis, and risk spectrum.
"""

import streamlit as st
import pandas as pd
import json
import streamlit.components.v1 as components


def prepare_graph_data(data):
    """Build the knowledge graph JSON from DataFrames for D3.js visualization."""

    nodes = []
    links = []
    ps = data['product_suppliers']
    soi = data['sales_order_items']
    so = data['sales_orders']

    # --- PRE-COMPUTE: product-level revenue & profit ---
    prod_financials = soi.groupby('product_id').agg(
        total_revenue=('line_total', 'sum'),
        total_profit=('profit_amount', 'sum'),
        total_qty_sold=('quantity_ordered', 'sum'),
        num_orders=('so_id', 'nunique')
    ).reset_index()
    prod_fin_map = {r['product_id']: r for _, r in prod_financials.iterrows()}

    # --- PRE-COMPUTE: inventory value per product ---
    inv = data['inventory']
    inv_value = inv.copy()
    inv_value['value'] = inv_value['quantity_available'] * inv_value['unit_cost_price']
    prod_inv_value = inv_value.groupby('product_id').agg(
        inv_value=('value', 'sum'),
        inv_qty=('quantity_available', 'sum')
    ).reset_index()
    prod_inv_map = {r['product_id']: r for _, r in prod_inv_value.iterrows()}

    # --- PRE-COMPUTE: total company revenue (for dependency %) ---
    total_company_revenue = float(so['net_amount'].sum())

    # --- PRE-COMPUTE: customer-product revenue map ---
    soi_with_cust = soi.merge(so[['so_id', 'customer_id']], on='so_id')
    cust_prod_rev = soi_with_cust.groupby(['customer_id', 'product_id']).agg(
        revenue=('line_total', 'sum'), profit=('profit_amount', 'sum')
    ).reset_index()

    # --- SUPPLIERS ---
    for _, s in data['suppliers'].iterrows():
        sid = s['supplier_id']
        sup_links = ps[ps['supplier_id'] == sid]
        total_val = sup_links['unit_price'].sum() if 'unit_price' in sup_links.columns else 0
        primary_only = sup_links[sup_links['is_primary_supplier'] == True]
        crit = 0
        for _, pl in primary_only.iterrows():
            other_primary = ps[(ps['product_id'] == pl['product_id']) &
                               (ps['is_primary_supplier'] == True) &
                               (ps['supplier_id'] != sid)]
            if len(other_primary) == 0:
                crit += 1

        # Revenue at risk: total sales revenue of all products this supplier provides
        supplied_pids = sup_links['product_id'].tolist()
        revenue_at_risk = sum(
            float(prod_fin_map[pid]['total_revenue'])
            for pid in supplied_pids if pid in prod_fin_map
        )
        profit_at_risk = sum(
            float(prod_fin_map[pid]['total_profit'])
            for pid in supplied_pids if pid in prod_fin_map
        )
        inventory_at_risk = sum(
            float(prod_inv_map[pid]['inv_value'])
            for pid in supplied_pids if pid in prod_inv_map
        )
        # Unique customers buying these products
        affected_custs = soi_with_cust[
            soi_with_cust['product_id'].isin(supplied_pids)
        ]['customer_id'].nunique()
        # Avg alt-supplier lead time (recovery estimate)
        alt_leads = []
        for pid in supplied_pids:
            alts = ps[(ps['product_id'] == pid) & (ps['supplier_id'] != sid)]
            if len(alts) > 0:
                alt_leads.append(int(alts['lead_time_days'].min()))
        avg_recovery_days = round(sum(alt_leads) / len(alt_leads), 1) if alt_leads else 0
        products_no_alt = len(supplied_pids) - len(alt_leads)

        nodes.append({
            'id': sid, 'name': s['supplier_name'], 'type': 'supplier',
            'city': s['city'], 'state': s['state'],
            'rating': float(s['rating']), 'lead_time_days': int(s['lead_time_days']),
            'total_products_supplied': int(len(sup_links)),
            'total_value': round(float(total_val), 2),
            'criticality_score': float(crit),
            'revenue_at_risk': round(revenue_at_risk, 2),
            'profit_at_risk': round(profit_at_risk, 2),
            'inventory_at_risk': round(inventory_at_risk, 2),
            'customers_affected': int(affected_custs),
            'avg_recovery_days': avg_recovery_days,
            'products_no_alternative': int(products_no_alt),
            'revenue_pct_of_total': round((revenue_at_risk / total_company_revenue) * 100, 2) if total_company_revenue > 0 else 0
        })

    # --- PRODUCTS ---
    for _, p in data['products'].iterrows():
        pid = p['product_id']
        sup_count = len(ps[ps['product_id'] == pid])
        primary_count = len(ps[(ps['product_id'] == pid) & (ps['is_primary_supplier'] == True)])
        p_inv = inv[inv['product_id'] == pid]
        total_inv = int(p_inv['quantity_available'].sum()) if len(p_inv) > 0 else 0
        min_stock = int(p['min_stock_level']) if pd.notna(p.get('min_stock_level')) else 0
        max_stock = int(p['max_stock_level']) if pd.notna(p.get('max_stock_level')) else 100
        if min_stock > 0 and total_inv < min_stock:
            inv_status = 'low'
        elif max_stock > 0 and total_inv > max_stock * 0.8:
            inv_status = 'high'
        else:
            inv_status = 'ok'

        fin = prod_fin_map.get(pid, {})
        prod_rev = float(fin.get('total_revenue', 0)) if isinstance(fin, dict) else float(fin['total_revenue']) if pid in prod_fin_map else 0
        prod_profit = float(fin.get('total_profit', 0)) if isinstance(fin, dict) else 0
        prod_qty_sold = float(fin.get('total_qty_sold', 0)) if isinstance(fin, dict) else 0

        inv_val_data = prod_inv_map.get(pid, {})
        prod_inv_val = float(inv_val_data.get('inv_value', 0)) if isinstance(inv_val_data, dict) else float(inv_val_data['inv_value']) if pid in prod_inv_map else 0

        # Stockout estimate: current inventory / (avg monthly sales) in days
        months_of_data = 10  # Jan-Oct 2024
        daily_demand = prod_qty_sold / (months_of_data * 30) if prod_qty_sold > 0 else 0
        days_of_stock = round(total_inv / daily_demand, 1) if daily_demand > 0 else 999

        # Supply concentration risk (0-100): 100 = max risk)
        supply_conc = round(100 / sup_count, 1) if sup_count > 0 else 100

        # Unique customers for this product
        prod_custs = soi_with_cust[soi_with_cust['product_id'] == pid]['customer_id'].nunique()

        nodes.append({
            'id': pid, 'name': p['product_name'], 'type': 'product',
            'category': p['category'], 'sub_category': p['sub_category'],
            'manufacturer': p['manufacturer'],
            'supplier_count': sup_count, 'has_single_supplier': primary_count <= 1,
            'total_inventory': total_inv, 'inventory_status': inv_status,
            'revenue': round(prod_rev, 2),
            'profit': round(prod_profit, 2),
            'inventory_value': round(prod_inv_val, 2),
            'days_of_stock': days_of_stock,
            'supply_concentration': supply_conc,
            'customer_count': int(prod_custs),
            'daily_demand': round(daily_demand, 2)
        })

    # --- CUSTOMERS ---
    for _, c in data['customers'].iterrows():
        cid = c['customer_id']
        cust_orders = so[so['customer_id'] == cid]
        cust_spend = float(cust_orders['net_amount'].sum())
        # Products purchased by this customer
        cust_prods = soi_with_cust[soi_with_cust['customer_id'] == cid]['product_id'].unique()
        # How many of those products have single-supplier risk
        cust_at_risk_prods = 0
        for cpid in cust_prods:
            pc = len(ps[(ps['product_id'] == cpid) & (ps['is_primary_supplier'] == True)])
            if pc <= 1:
                cust_at_risk_prods += 1
        # Unique suppliers serving this customer's products
        cust_suppliers = ps[ps['product_id'].isin(cust_prods)]['supplier_id'].nunique()
        # Revenue dependency
        rev_dep = round((cust_spend / total_company_revenue) * 100, 2) if total_company_revenue > 0 else 0

        nodes.append({
            'id': cid, 'name': c['customer_name'], 'type': 'customer',
            'customer_type': c['customer_type'], 'city': c['city'],
            'customer_category': c.get('customer_category', 'C'),
            'credit_limit': float(c['credit_limit']) if pd.notna(c.get('credit_limit')) else 0,
            'total_orders': int(len(cust_orders)),
            'total_spend': round(cust_spend, 2),
            'products_purchased': int(len(cust_prods)),
            'at_risk_products': int(cust_at_risk_prods),
            'unique_suppliers': int(cust_suppliers),
            'revenue_dependency_pct': rev_dep
        })

    # --- CATEGORIES ---
    for cat in data['products']['category'].unique():
        nodes.append({'id': cat, 'name': cat, 'type': 'category'})

    # --- WAREHOUSES ---
    for wh in data['inventory']['warehouse_location'].unique():
        nodes.append({'id': wh, 'name': wh, 'type': 'warehouse'})

    # --- LINKS: SUPPLIES ---
    for _, r in ps.iterrows():
        links.append({
            'source': r['supplier_id'], 'target': r['product_id'],
            'relationship': 'SUPPLIES',
            'is_primary': bool(r['is_primary_supplier']),
            'unit_price': float(r['unit_price']),
            'lead_time_days': int(r['lead_time_days'])
        })

    # --- LINKS: BELONGS_TO ---
    for _, p in data['products'].iterrows():
        links.append({
            'source': p['product_id'], 'target': p['category'],
            'relationship': 'BELONGS_TO'
        })

    # --- LINKS: PURCHASED (aggregated) ---
    soi = data['sales_order_items'].merge(data['sales_orders'][['so_id', 'customer_id']], on='so_id')
    cust_prod = soi.groupby(['customer_id', 'product_id']).agg(
        total_quantity=('quantity_ordered', 'sum'),
        total_amount=('line_total', 'sum'),
        order_count=('so_id', 'nunique')
    ).reset_index()
    cust_prod = cust_prod[cust_prod['order_count'] >= 2]
    for _, r in cust_prod.iterrows():
        links.append({
            'source': r['customer_id'], 'target': r['product_id'],
            'relationship': 'PURCHASED',
            'total_quantity': int(r['total_quantity']),
            'total_amount': round(float(r['total_amount']), 2),
            'order_count': int(r['order_count'])
        })

    # --- LINKS: STORED_IN ---
    inv_agg = data['inventory'].groupby(['product_id', 'warehouse_location']).agg(
        total_quantity=('quantity_available', 'sum')
    ).reset_index()
    for _, r in inv_agg.iterrows():
        links.append({
            'source': r['product_id'], 'target': r['warehouse_location'],
            'relationship': 'STORED_IN',
            'total_quantity': int(r['total_quantity'])
        })

    return {
        'nodes': nodes, 'links': links,
        'metadata': {
            'total_suppliers': len(data['suppliers']),
            'total_products': len(data['products']),
            'total_customers': len(data['customers']),
            'categories': list(data['products']['category'].unique()),
            'warehouses': list(data['inventory']['warehouse_location'].unique()),
            'total_revenue': round(total_company_revenue, 2),
            'total_profit': round(float(soi['profit_amount'].sum()), 2),
            'total_inventory_value': round(float(inv_value['value'].sum()), 2)
        }
    }


def build_kg_html(graph_json_str):
    """Return the full standalone HTML string for the knowledge graph visualization."""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
:root{{
  --bg:#0a0e1a;--surface:#111827;--surface2:#1a2234;--border:#2a3454;
  --text:#e2e8f0;--text2:#94a3b8;--accent:#6366f1;--accent2:#818cf8;
  --red:#ef4444;--orange:#f97316;--yellow:#eab308;--green:#22c55e;
  --cyan:#06b6d4;--pink:#ec4899;--purple:#a855f7;
  --supplier:#6366f1;--product:#06b6d4;--customer:#22c55e;
  --category:#f97316;--warehouse:#a855f7;
}}
html,body{{height:100%;overflow:hidden;font-family:'Segoe UI',system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text)}}

.top-controls{{height:44px;background:var(--surface);border-bottom:1px solid var(--border);display:flex;align-items:center;padding:0 16px;gap:12px}}
.search-box{{display:flex;align-items:center;background:var(--surface2);border:1px solid var(--border);border-radius:8px;padding:0 10px;height:32px;width:220px}}
.search-box input{{background:none;border:none;color:var(--text);font-size:12px;width:100%;outline:none}}
.search-box svg{{color:var(--text2);flex-shrink:0;margin-right:6px}}
.chip{{padding:3px 10px;border-radius:14px;font-size:10px;font-weight:600;cursor:pointer;border:1.5px solid;transition:all .2s;text-transform:uppercase;letter-spacing:.4px;user-select:none;white-space:nowrap}}
.chip.active{{color:#fff}}
.chip[data-type="supplier"]{{border-color:var(--supplier);color:var(--supplier)}}.chip[data-type="supplier"].active{{background:var(--supplier)}}
.chip[data-type="product"]{{border-color:var(--product);color:var(--product)}}.chip[data-type="product"].active{{background:var(--product)}}
.chip[data-type="customer"]{{border-color:var(--customer);color:var(--customer)}}.chip[data-type="customer"].active{{background:var(--customer)}}
.chip[data-type="category"]{{border-color:var(--category);color:var(--category)}}.chip[data-type="category"].active{{background:var(--category)}}
.chip[data-type="warehouse"]{{border-color:var(--warehouse);color:var(--warehouse)}}.chip[data-type="warehouse"].active{{background:var(--warehouse)}}
.view-btn{{padding:4px 12px;border-radius:6px;font-size:11px;font-weight:500;cursor:pointer;background:var(--surface2);color:var(--text2);border:1px solid var(--border);transition:all .2s}}
.view-btn.active{{background:var(--accent);color:#fff;border-color:var(--accent)}}
.sep{{width:1px;height:24px;background:var(--border)}}

.main-area{{display:flex;height:calc(100vh - 44px);position:relative}}
.graph-wrap{{flex:1;position:relative;overflow:hidden}}
.graph-wrap svg{{width:100%;height:100%}}

/* SIDE PANEL */
.side-panel{{width:360px;background:var(--surface);border-left:1px solid var(--border);overflow-y:auto;transform:translateX(100%);position:absolute;right:0;top:0;bottom:0;z-index:50;transition:transform .3s}}
.side-panel.open{{transform:translateX(0)}}
.panel-header{{padding:16px;border-bottom:1px solid var(--border);position:sticky;top:0;background:var(--surface);z-index:10}}
.panel-close{{position:absolute;top:12px;right:12px;width:28px;height:28px;border-radius:6px;background:var(--surface2);border:1px solid var(--border);color:var(--text2);cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:16px}}
.panel-close:hover{{background:var(--border);color:var(--text)}}
.panel-type{{font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;margin-bottom:4px;padding:2px 7px;border-radius:4px;display:inline-block}}
.panel-type.supplier{{background:rgba(99,102,241,.15);color:var(--supplier)}}
.panel-type.product{{background:rgba(6,182,212,.15);color:var(--product)}}
.panel-type.customer{{background:rgba(34,197,94,.15);color:var(--customer)}}
.panel-type.category{{background:rgba(249,115,22,.15);color:var(--category)}}
.panel-type.warehouse{{background:rgba(168,85,247,.15);color:var(--warehouse)}}
.panel-name{{font-size:17px;font-weight:700;margin-top:6px;line-height:1.3}}
.panel-sub{{font-size:12px;color:var(--text2);margin-top:3px}}
.panel-content{{padding:12px 16px}}
.panel-section{{margin-bottom:16px}}
.panel-section h3{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.8px;color:var(--text2);margin-bottom:8px}}
.metric-grid{{display:grid;grid-template-columns:1fr 1fr;gap:6px}}
.metric-card{{background:var(--surface2);border-radius:7px;padding:10px;border:1px solid var(--border)}}
.metric-card .val{{font-size:18px;font-weight:700}}
.metric-card .label{{font-size:10px;color:var(--text2);margin-top:2px}}
.metric-card.critical .val{{color:var(--red)}}
.metric-card.warning .val{{color:var(--orange)}}
.metric-card.good .val{{color:var(--green)}}

.blast-section{{background:linear-gradient(135deg,rgba(239,68,68,.08),rgba(249,115,22,.08));border:1px solid rgba(239,68,68,.2);border-radius:8px;padding:12px;margin-bottom:12px}}
.blast-title{{font-size:13px;font-weight:700;color:var(--red);display:flex;align-items:center;gap:6px;margin-bottom:10px}}
.blast-title svg{{width:16px;height:16px}}
.blast-ring{{display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(239,68,68,.1)}}
.blast-ring:last-child{{border:none}}
.ring-indicator{{width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#fff;flex-shrink:0}}
.ring-1{{background:var(--red)}}.ring-2{{background:var(--orange)}}.ring-3{{background:var(--yellow);color:#000}}
.blast-ring .ring-text{{flex:1}}.blast-ring .ring-text .ring-label{{font-size:12px;font-weight:600}}
.blast-ring .ring-text .ring-detail{{font-size:10px;color:var(--text2);margin-top:1px}}
.blast-ring .ring-count{{font-size:16px;font-weight:700}}

.spectrum-bar{{height:5px;border-radius:3px;background:linear-gradient(90deg,var(--green),var(--yellow),var(--orange),var(--red));margin:6px 0 3px;position:relative}}
.spectrum-marker{{width:10px;height:10px;border-radius:50%;border:2px solid #fff;position:absolute;top:-3px;transform:translateX(-50%);box-shadow:0 2px 4px rgba(0,0,0,.3)}}
.spectrum-labels{{display:flex;justify-content:space-between;font-size:9px;color:var(--text2)}}

.rel-list{{max-height:240px;overflow-y:auto}}
.rel-item{{display:flex;align-items:center;gap:8px;padding:6px;border-radius:5px;cursor:pointer;transition:background .15s}}
.rel-item:hover{{background:var(--surface2)}}
.rel-dot{{width:7px;height:7px;border-radius:50%;flex-shrink:0}}
.rel-info{{flex:1;min-width:0}}.rel-info .rel-name{{font-size:12px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.rel-info .rel-meta{{font-size:10px;color:var(--text2)}}
.rel-badge{{padding:2px 6px;border-radius:8px;font-size:9px;font-weight:600;flex-shrink:0}}
.rel-badge.primary{{background:rgba(34,197,94,.15);color:var(--green)}}
.rel-badge.secondary{{background:rgba(148,163,184,.1);color:var(--text2)}}

/* TOOLTIP */
.tooltip{{position:absolute;background:var(--surface);border:1px solid var(--border);border-radius:7px;padding:8px 12px;font-size:11px;pointer-events:none;opacity:0;transition:opacity .15s;z-index:200;max-width:240px;box-shadow:0 8px 32px rgba(0,0,0,.4)}}
.tooltip .tt-name{{font-weight:600;margin-bottom:3px}}.tooltip .tt-type{{font-size:9px;text-transform:uppercase;letter-spacing:1px;margin-bottom:4px}}
.tooltip .tt-meta{{color:var(--text2);font-size:10px;line-height:1.5}}

/* MODE OVERLAY */
.mode-overlay{{position:absolute;top:8px;left:50%;transform:translateX(-50%);background:rgba(239,68,68,.12);border:1px solid rgba(239,68,68,.3);border-radius:8px;padding:6px 16px;font-size:12px;font-weight:600;color:var(--red);display:none;z-index:60;backdrop-filter:blur(8px);white-space:nowrap}}
.mode-overlay.active{{display:flex;align-items:center;gap:6px}}
.mode-overlay .dismiss{{cursor:pointer;opacity:.6;margin-left:6px}}.mode-overlay .dismiss:hover{{opacity:1}}

.legend{{position:absolute;bottom:12px;left:12px;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:10px 14px;font-size:10px}}
.legend-title{{font-weight:700;margin-bottom:6px;color:var(--text2);text-transform:uppercase;letter-spacing:.8px;font-size:9px}}
.legend-item{{display:flex;align-items:center;gap:6px;padding:2px 0}}
.legend-dot{{width:8px;height:8px;border-radius:50%}}
.legend-line{{width:16px;height:2px;border-radius:1px}}

.bottom-stats{{position:absolute;bottom:12px;right:12px;display:flex;gap:16px}}
.stat{{font-size:10px;color:var(--text2);background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:4px 10px}}
.stat b{{color:var(--text);font-size:11px}}

.node-group{{cursor:pointer}}.node-group:hover .node-circle{{filter:brightness(1.3)}}
.node-label{{font-size:8px;fill:var(--text2);text-anchor:middle;pointer-events:none;font-weight:500}}

.instructions{{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);text-align:center;color:var(--text2);pointer-events:none;transition:opacity .5s}}
.instructions.hidden{{opacity:0}}
.instructions h2{{font-size:20px;font-weight:300;color:var(--text);margin-bottom:6px}}
.instructions p{{font-size:12px;line-height:1.7}}
.instructions kbd{{background:var(--surface2);border:1px solid var(--border);border-radius:3px;padding:1px 6px;font-size:11px;font-family:inherit}}

/* RISK SCORECARD */
.risk-card{{background:linear-gradient(135deg,var(--surface2),rgba(99,102,241,.06));border:1px solid var(--border);border-radius:10px;padding:14px;margin-bottom:12px}}
.risk-header{{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px}}
.risk-header .risk-label{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.8px;color:var(--text2)}}
.risk-grade{{width:36px;height:36px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:800;color:#fff}}
.risk-grade.grade-a{{background:var(--green)}}.risk-grade.grade-b{{background:#84cc16}}.risk-grade.grade-c{{background:var(--yellow);color:#000}}
.risk-grade.grade-d{{background:var(--orange)}}.risk-grade.grade-e{{background:var(--red)}}
.risk-row{{display:flex;align-items:center;justify-content:space-between;padding:5px 0;border-bottom:1px solid rgba(255,255,255,.04)}}
.risk-row:last-child{{border:none}}
.risk-row .rr-label{{font-size:11px;color:var(--text2)}}
.risk-row .rr-value{{font-size:13px;font-weight:700}}
.risk-row .rr-value.red{{color:var(--red)}}.risk-row .rr-value.orange{{color:var(--orange)}}.risk-row .rr-value.yellow{{color:var(--yellow);}}
.risk-row .rr-value.green{{color:var(--green)}}
.gauge-wrap{{position:relative;height:54px;margin:6px 0}}
.gauge-bg{{width:100%;height:8px;background:var(--surface);border-radius:4px;overflow:hidden;position:absolute;top:22px}}
.gauge-fill{{height:100%;border-radius:4px;transition:width .6s ease}}
.gauge-labels{{display:flex;justify-content:space-between;font-size:9px;color:var(--text2);position:absolute;bottom:0;width:100%}}
.gauge-val{{position:absolute;top:0;font-size:20px;font-weight:800;transition:left .6s ease}}
.impact-summary{{background:rgba(239,68,68,.06);border:1px solid rgba(239,68,68,.15);border-radius:8px;padding:10px 12px;margin-top:8px}}
.impact-summary .is-title{{font-size:11px;font-weight:700;color:var(--red);margin-bottom:6px}}
.impact-summary .is-row{{display:flex;justify-content:space-between;padding:3px 0;font-size:11px}}
.impact-summary .is-row .is-val{{font-weight:700;color:var(--text)}}

@keyframes fadeIn{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:translateY(0)}}}}
.panel-content .panel-section{{animation:fadeIn .3s ease forwards;opacity:0}}
.panel-content .panel-section:nth-child(1){{animation-delay:.05s}}
.panel-content .panel-section:nth-child(2){{animation-delay:.1s}}
.panel-content .panel-section:nth-child(3){{animation-delay:.15s}}
.panel-content .panel-section:nth-child(4){{animation-delay:.2s}}
::-webkit-scrollbar{{width:5px}}::-webkit-scrollbar-track{{background:transparent}}::-webkit-scrollbar-thumb{{background:var(--border);border-radius:3px}}
</style>
</head>
<body>
<div class="top-controls">
  <div class="search-box">
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
    <input id="searchInput" type="text" placeholder="Search nodes...">
  </div>
  <div class="sep"></div>
  <div class="chip active" data-type="supplier" onclick="toggleFilter(this)">Suppliers</div>
  <div class="chip active" data-type="product" onclick="toggleFilter(this)">Products</div>
  <div class="chip active" data-type="customer" onclick="toggleFilter(this)">Customers</div>
  <div class="chip active" data-type="category" onclick="toggleFilter(this)">Categories</div>
  <div class="chip active" data-type="warehouse" onclick="toggleFilter(this)">Warehouses</div>
  <div class="sep"></div>
  <button class="view-btn active" data-view="full" onclick="setView(this)">Full Graph</button>
  <button class="view-btn" data-view="suppliers" onclick="setView(this)">Supplier Focus</button>
  <button class="view-btn" data-view="blast" onclick="setView(this)">Blast Mode</button>
</div>
<div class="main-area">
  <div class="graph-wrap" id="graphContainer">
    <svg id="graphSvg"></svg>
    <div class="instructions" id="instructions">
      <h2>Supply Chain Knowledge Graph</h2>
      <p>Click any node to explore connections &amp; blast radius<br>
      <kbd>Scroll</kbd> zoom &middot; <kbd>Drag</kbd> pan &middot; <kbd>Click</kbd> analyze</p>
    </div>
    <div class="tooltip" id="tooltip"></div>
    <div class="mode-overlay" id="modeOverlay">
      <span id="modeText">Blast Radius Active</span>
      <span class="dismiss" onclick="clearBlast()">&#10005;</span>
    </div>
    <div class="legend">
      <div class="legend-title">Node Types</div>
      <div class="legend-item"><div class="legend-dot" style="background:var(--supplier)"></div> Supplier</div>
      <div class="legend-item"><div class="legend-dot" style="background:var(--product)"></div> Product</div>
      <div class="legend-item"><div class="legend-dot" style="background:var(--customer)"></div> Customer</div>
      <div class="legend-item"><div class="legend-dot" style="background:var(--category)"></div> Category</div>
      <div class="legend-item"><div class="legend-dot" style="background:var(--warehouse)"></div> Warehouse</div>
      <div style="margin-top:6px" class="legend-title">Links</div>
      <div class="legend-item"><div class="legend-line" style="background:var(--supplier)"></div> Supplies</div>
      <div class="legend-item"><div class="legend-line" style="background:var(--customer)"></div> Purchased</div>
      <div class="legend-item"><div class="legend-line" style="background:var(--category)"></div> Belongs To</div>
      <div class="legend-item"><div class="legend-line" style="background:var(--warehouse)"></div> Stored In</div>
      <div class="legend-item"><div class="legend-line" style="background:var(--red);height:3px"></div> Primary</div>
    </div>
    <div class="bottom-stats">
      <div class="stat"><b id="sN">0</b> Nodes</div>
      <div class="stat"><b id="sL">0</b> Links</div>
      <div class="stat">Zoom <b id="sZ">100%</b></div>
    </div>
  </div>
  <div class="side-panel" id="sidePanel">
    <div class="panel-header">
      <button class="panel-close" onclick="closePanel()">&#10005;</button>
      <div class="panel-type" id="panelType"></div>
      <div class="panel-name" id="panelName"></div>
      <div class="panel-sub" id="panelSub"></div>
    </div>
    <div class="panel-content" id="panelContent"></div>
  </div>
</div>

<script>
let graphData=null,simulation,svg,g,linkG,nodeG,blastG;
let activeFilters=new Set(['supplier','product','customer','category','warehouse']);
let selectedNode=null,blastActive=false;
const NC={{supplier:'#6366f1',product:'#06b6d4',customer:'#22c55e',category:'#f97316',warehouse:'#a855f7'}};
const NS={{supplier:14,product:6,customer:8,category:18,warehouse:12}};
const LC={{SUPPLIES:'#6366f1',PURCHASED:'#22c55e',BELONGS_TO:'#f97316',STORED_IN:'#a855f7'}};

function fmt(n){{if(!n)return'0';if(n>=1e7)return(n/1e7).toFixed(1)+'Cr';if(n>=1e5)return(n/1e5).toFixed(1)+'L';if(n>=1e3)return(n/1e3).toFixed(1)+'K';return n.toFixed(0)}}

function init(data){{
  graphData=data;
  graphData.adjOut={{}};graphData.adjIn={{}};
  graphData.nodes.forEach(n=>{{graphData.adjOut[n.id]=[];graphData.adjIn[n.id]=[];}});
  graphData.links.forEach(l=>{{
    const s=typeof l.source==='object'?l.source.id:l.source;
    const t=typeof l.target==='object'?l.target.id:l.target;
    if(graphData.adjOut[s])graphData.adjOut[s].push(l);
    if(graphData.adjIn[t])graphData.adjIn[t].push(l);
  }});
  setupGraph();
  document.getElementById('sN').textContent=data.nodes.length;
  document.getElementById('sL').textContent=data.links.length;
}}

function setupGraph(){{
  const c=document.getElementById('graphContainer');
  const W=c.clientWidth,H=c.clientHeight;
  svg=d3.select('#graphSvg').attr('width',W).attr('height',H);
  svg.selectAll('*').remove();
  const defs=svg.append('defs');
  const glow=defs.append('filter').attr('id','glow').attr('x','-50%').attr('y','-50%').attr('width','200%').attr('height','200%');
  glow.append('feGaussianBlur').attr('stdDeviation','3').attr('result','blur');
  glow.append('feMerge').selectAll('feMergeNode').data(['blur','SourceGraphic']).enter().append('feMergeNode').attr('in',d=>d);

  g=svg.append('g');
  blastG=g.append('g');
  linkG=g.append('g');
  nodeG=g.append('g');

  svg.call(d3.zoom().scaleExtent([.08,6]).on('zoom',e=>{{
    g.attr('transform',e.transform);
    document.getElementById('sZ').textContent=Math.round(e.transform.k*100)+'%';
  }}));

  simulation=d3.forceSimulation(graphData.nodes)
    .force('link',d3.forceLink(graphData.links).id(d=>d.id)
      .distance(d=>{{const r=d.relationship;if(r==='BELONGS_TO')return 60;if(r==='STORED_IN')return 80;if(r==='SUPPLIES')return d.is_primary?50:70;return 90;}})
      .strength(d=>{{if(d.relationship==='BELONGS_TO')return .3;if(d.relationship==='SUPPLIES'&&d.is_primary)return .2;return .08;}}))
    .force('charge',d3.forceManyBody().strength(d=>{{if(d.type==='category')return -300;if(d.type==='warehouse')return -200;if(d.type==='supplier')return -150;return -40;}}))
    .force('center',d3.forceCenter(W/2,H/2))
    .force('collision',d3.forceCollide().radius(d=>NS[d.type]+4))
    .force('x',d3.forceX(W/2).strength(.03))
    .force('y',d3.forceY(H/2).strength(.03))
    .alphaDecay(.02);

  const links=linkG.selectAll('line').data(graphData.links).enter().append('line')
    .attr('stroke',d=>LC[d.relationship]||'#334')
    .attr('stroke-width',d=>{{if(d.relationship==='SUPPLIES'&&d.is_primary)return 2;if(d.relationship==='PURCHASED')return Math.min(1+(d.order_count||0)*.2,3);return .8;}})
    .attr('stroke-opacity',d=>{{if(d.relationship==='SUPPLIES'&&d.is_primary)return .6;if(d.relationship==='BELONGS_TO')return .3;return .15;}})
    .attr('stroke-dasharray',d=>d.relationship==='SUPPLIES'&&!d.is_primary?'3,3':null);

  const nodes=nodeG.selectAll('g').data(graphData.nodes).enter().append('g').attr('class','node-group')
    .call(d3.drag().on('start',(e,d)=>{{if(!e.active)simulation.alphaTarget(.1).restart();d.fx=d.x;d.fy=d.y;}}).on('drag',(e,d)=>{{d.fx=e.x;d.fy=e.y;}}).on('end',(e,d)=>{{if(!e.active)simulation.alphaTarget(0);d.fx=null;d.fy=null;}}));

  nodes.append('circle').attr('class','node-circle')
    .attr('r',d=>NS[d.type]).attr('fill',d=>NC[d.type])
    .attr('stroke',d=>d3.color(NC[d.type]).brighter(.5))
    .attr('stroke-width',d=>d.type==='category'||d.type==='warehouse'?2:1).attr('opacity',.85);

  const catIcons={{'Surgical Instruments':'S','Diagnostic Equipment':'D','Laboratory Equipment':'L','Consumables':'C','Pharmaceuticals':'Rx','Medical Devices':'MD','Hospital Furniture':'HF','PPE':'PP'}};
  nodes.filter(d=>d.type==='category').append('text').attr('text-anchor','middle').attr('dy','3px').attr('font-size','8px').attr('fill','#fff').attr('pointer-events','none').attr('font-weight','700').text(d=>catIcons[d.name]||'?');
  nodes.filter(d=>d.type==='warehouse').append('text').attr('text-anchor','middle').attr('dy','3px').attr('font-size','7px').attr('fill','#fff').attr('pointer-events','none').attr('font-weight','700').text('WH');
  nodes.filter(d=>['supplier','category','warehouse'].includes(d.type)).append('text').attr('class','node-label').attr('dy',d=>NS[d.type]+10).text(d=>d.type==='supplier'?d.name.split(' ').slice(0,2).join(' '):d.name);

  nodes.filter(d=>d.type==='supplier'&&d.criticality_score>=8).append('circle')
    .attr('r',d=>NS[d.type]+4).attr('fill','none').attr('stroke','#ef4444').attr('stroke-width',2).attr('stroke-dasharray','4,2').attr('opacity',.7);

  nodes.on('mouseover',showTooltip).on('mousemove',moveTooltip).on('mouseout',hideTooltip)
    .on('click',(e,d)=>{{e.stopPropagation();selectNode(d);}});
  svg.on('click',()=>{{clearBlast();closePanel();}});

  simulation.on('tick',()=>{{
    links.attr('x1',d=>d.source.x).attr('y1',d=>d.source.y).attr('x2',d=>d.target.x).attr('y2',d=>d.target.y);
    nodes.attr('transform',d=>`translate(${{d.x}},${{d.y}})`);
  }});
  setTimeout(()=>document.getElementById('instructions').classList.add('hidden'),3000);
}}

function showTooltip(e,d){{
  const t=document.getElementById('tooltip');
  let m='';
  if(d.type==='supplier')m=`City: ${{d.city}}<br>Rating: ${{d.rating}}/5<br>Products: ${{d.total_products_supplied}}<br>Lead: ${{d.lead_time_days}}d`;
  else if(d.type==='product')m=`${{d.category}}<br>${{d.manufacturer}}<br>Suppliers: ${{d.supplier_count}}<br>Stock: ${{d.total_inventory||0}}`;
  else if(d.type==='customer')m=`${{d.customer_type}}<br>Orders: ${{d.total_orders}}<br>Spend: ₹${{fmt(d.total_spend)}}`;
  else if(d.type==='category')m=graphData.nodes.filter(n=>n.type==='product'&&n.category===d.name).length+' products';
  else m='Warehouse';
  t.innerHTML=`<div class="tt-type" style="color:${{NC[d.type]}}">${{d.type}}</div><div class="tt-name">${{d.name}}</div><div class="tt-meta">${{m}}</div>`;
  t.style.opacity=1;moveTooltip(e);
}}
function moveTooltip(e){{const t=document.getElementById('tooltip');const r=document.getElementById('graphContainer').getBoundingClientRect();t.style.left=(e.clientX-r.left+12)+'px';t.style.top=(e.clientY-r.top-10)+'px';}}
function hideTooltip(){{document.getElementById('tooltip').style.opacity=0;}}

function selectNode(d){{
  selectedNode=d;
  document.getElementById('instructions').classList.add('hidden');
  const blast=computeBlastRadius(d);
  visualizeBlast(d,blast);
  updatePanel(d,blast);
}}

function computeBlastRadius(node){{
  const result={{ring1:[],ring2:[],ring3:[],totalAffected:0,allAffectedIds:new Set([node.id])}};
  const visited=result.allAffectedIds;
  if(node.type==='supplier'){{
    graphData.links.filter(l=>{{const s=typeof l.source==='object'?l.source.id:l.source;return s===node.id&&l.relationship==='SUPPLIES';}}).forEach(l=>{{
      const t=typeof l.target==='object'?l.target.id:l.target;
      const p=graphData.nodes.find(n=>n.id===t);
      if(p){{result.ring1.push({{node:p,isPrimary:l.is_primary,price:l.unit_price}});visited.add(t);}}
    }});
    result.ring1.forEach(({{node:prod}})=>{{
      graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;return t===prod.id&&l.relationship==='PURCHASED';}}).forEach(l=>{{
        const s=typeof l.source==='object'?l.source.id:l.source;
        if(!visited.has(s)){{const c=graphData.nodes.find(n=>n.id===s);if(c){{result.ring2.push({{node:c,via:prod,amount:l.total_amount}});visited.add(s);}}}}
      }});
    }});
    result.ring1.forEach(({{node:prod}})=>{{
      graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;const s=typeof l.source==='object'?l.source.id:l.source;return t===prod.id&&l.relationship==='SUPPLIES'&&s!==node.id;}}).forEach(l=>{{
        const s=typeof l.source==='object'?l.source.id:l.source;
        if(!visited.has(s)){{const sup=graphData.nodes.find(n=>n.id===s);if(sup){{result.ring3.push({{node:sup,forProduct:prod,price:l.unit_price,isPrimary:l.is_primary}});visited.add(s);}}}}
      }});
    }});
  }} else if(node.type==='product'){{
    graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;return t===node.id&&l.relationship==='SUPPLIES';}}).forEach(l=>{{
      const s=typeof l.source==='object'?l.source.id:l.source;
      const sup=graphData.nodes.find(n=>n.id===s);
      if(sup){{result.ring1.push({{node:sup,isPrimary:l.is_primary,price:l.unit_price}});visited.add(s);}}
    }});
    graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;return t===node.id&&l.relationship==='PURCHASED';}}).forEach(l=>{{
      const s=typeof l.source==='object'?l.source.id:l.source;
      if(!visited.has(s)){{const c=graphData.nodes.find(n=>n.id===s);if(c){{result.ring1.push({{node:c,amount:l.total_amount,orders:l.order_count}});visited.add(s);}}}}
    }});
    result.ring1.filter(r=>r.node.type==='supplier').forEach(({{node:sup}})=>{{
      graphData.links.filter(l=>{{const s=typeof l.source==='object'?l.source.id:l.source;const t=typeof l.target==='object'?l.target.id:l.target;return s===sup.id&&l.relationship==='SUPPLIES'&&t!==node.id;}}).slice(0,10).forEach(l=>{{
        const t=typeof l.target==='object'?l.target.id:l.target;
        if(!visited.has(t)){{const p=graphData.nodes.find(n=>n.id===t);if(p){{result.ring2.push({{node:p,via:sup}});visited.add(t);}}}}
      }});
    }});
  }} else if(node.type==='customer'){{
    graphData.links.filter(l=>{{const s=typeof l.source==='object'?l.source.id:l.source;return s===node.id&&l.relationship==='PURCHASED';}}).forEach(l=>{{
      const t=typeof l.target==='object'?l.target.id:l.target;
      const p=graphData.nodes.find(n=>n.id===t);
      if(p){{result.ring1.push({{node:p,amount:l.total_amount,orders:l.order_count}});visited.add(t);}}
    }});
    result.ring1.forEach(({{node:prod}})=>{{
      graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;return t===prod.id&&l.relationship==='SUPPLIES';}}).forEach(l=>{{
        const s=typeof l.source==='object'?l.source.id:l.source;
        if(!visited.has(s)){{const sup=graphData.nodes.find(n=>n.id===s);if(sup){{result.ring2.push({{node:sup,via:prod,isPrimary:l.is_primary}});visited.add(s);}}}}
      }});
    }});
  }}
  result.totalAffected=visited.size-1;
  return result;
}}

function computeRiskScore(node,blast){{
  const M=graphData.metadata;
  const r={{grade:'',score:0,revenueAtRisk:0,profitAtRisk:0,inventoryAtRisk:0,
    recoveryDays:0,dependencyPct:0,noAltCount:0,custImpact:0,stockoutDays:0,
    details:[]}};

  if(node.type==='supplier'){{
    r.revenueAtRisk=node.revenue_at_risk||0;
    r.profitAtRisk=node.profit_at_risk||0;
    r.inventoryAtRisk=node.inventory_at_risk||0;
    r.recoveryDays=node.avg_recovery_days||0;
    r.noAltCount=node.products_no_alternative||0;
    r.custImpact=node.customers_affected||0;
    r.dependencyPct=node.revenue_pct_of_total||0;
    // Score: weighted composite 0-100
    const w1=Math.min(r.dependencyPct*3,30); // revenue weight (max 30)
    const w2=Math.min((r.noAltCount/node.total_products_supplied)*40,25); // no-alt weight (max 25)
    const w3=Math.min((1/Math.max(node.rating,1))*25,20); // low-rating risk (max 20)
    const w4=Math.min((node.lead_time_days/30)*15,15); // lead time risk (max 15)
    const w5=Math.min((r.custImpact/M.total_customers)*10,10); // customer breadth (max 10)
    r.score=Math.round(Math.min(w1+w2+w3+w4+w5,100));
    r.details=[
      {{label:'Revenue Exposure',val:'₹'+fmt(r.revenueAtRisk),pct:r.dependencyPct}},
      {{label:'Profit at Risk',val:'₹'+fmt(r.profitAtRisk),pct:M.total_profit>0?(r.profitAtRisk/M.total_profit*100):0}},
      {{label:'Inventory Value Exposed',val:'₹'+fmt(r.inventoryAtRisk),pct:M.total_inventory_value>0?(r.inventoryAtRisk/M.total_inventory_value*100):0}},
      {{label:'Products w/o Backup',val:r.noAltCount+' / '+node.total_products_supplied,pct:(r.noAltCount/Math.max(node.total_products_supplied,1))*100}},
      {{label:'Customers Impacted',val:r.custImpact+' / '+M.total_customers,pct:(r.custImpact/M.total_customers)*100}},
      {{label:'Est. Recovery Time',val:r.recoveryDays>0?r.recoveryDays+'d avg':'No alternatives',pct:Math.min(r.recoveryDays/30*100,100)}}
    ];
  }}
  else if(node.type==='product'){{
    r.revenueAtRisk=node.revenue||0;
    r.profitAtRisk=node.profit||0;
    r.inventoryAtRisk=node.inventory_value||0;
    r.stockoutDays=node.days_of_stock||0;
    r.custImpact=node.customer_count||0;
    r.dependencyPct=M.total_revenue>0?(r.revenueAtRisk/M.total_revenue*100):0;
    const w1=Math.min(node.supply_concentration*.4,40);
    const w2=node.has_single_supplier?25:0;
    const w3=node.inventory_status==='low'?20:(node.inventory_status==='ok'?5:0);
    const w4=Math.min(r.dependencyPct*2,15);
    r.score=Math.round(Math.min(w1+w2+w3+w4,100));
    r.details=[
      {{label:'Product Revenue',val:'₹'+fmt(r.revenueAtRisk),pct:r.dependencyPct}},
      {{label:'Product Profit',val:'₹'+fmt(r.profitAtRisk),pct:M.total_profit>0?(r.profitAtRisk/M.total_profit*100):0}},
      {{label:'Days of Stock Left',val:r.stockoutDays>=999?'Adequate':Math.round(r.stockoutDays)+'d',pct:r.stockoutDays>=999?5:Math.min((1-r.stockoutDays/90)*100,100)}},
      {{label:'Supply Concentration',val:node.supply_concentration+'%',pct:node.supply_concentration}},
      {{label:'Customers Served',val:String(r.custImpact),pct:(r.custImpact/M.total_customers)*100}},
      {{label:'Inventory Value',val:'₹'+fmt(r.inventoryAtRisk),pct:M.total_inventory_value>0?(r.inventoryAtRisk/M.total_inventory_value*100):0}}
    ];
  }}
  else if(node.type==='customer'){{
    r.revenueAtRisk=node.total_spend||0;
    r.dependencyPct=node.revenue_dependency_pct||0;
    r.custImpact=node.at_risk_products||0;
    const w1=Math.min(r.dependencyPct*5,35);
    const w2=Math.min((node.at_risk_products/Math.max(node.products_purchased,1))*30,30);
    const w3=Math.min((1/Math.max(node.unique_suppliers,1))*20,20);
    const w4=node.customer_category==='A'?15:(node.customer_category==='B'?8:3);
    r.score=Math.round(Math.min(w1+w2+w3+w4,100));
    r.details=[
      {{label:'Customer Revenue',val:'₹'+fmt(r.revenueAtRisk),pct:r.dependencyPct}},
      {{label:'Revenue Dependency',val:r.dependencyPct.toFixed(1)+'%',pct:r.dependencyPct*5}},
      {{label:'At-Risk Products',val:node.at_risk_products+' / '+node.products_purchased,pct:(node.at_risk_products/Math.max(node.products_purchased,1))*100}},
      {{label:'Supplier Diversity',val:node.unique_suppliers+' suppliers',pct:Math.min(node.unique_suppliers*10,100)}},
      {{label:'Credit Limit',val:'₹'+fmt(node.credit_limit),pct:0}},
      {{label:'Category',val:node.customer_category,pct:node.customer_category==='A'?90:(node.customer_category==='B'?50:20)}}
    ];
  }}
  // Grade assignment
  if(r.score>=75)r.grade='E';
  else if(r.score>=55)r.grade='D';
  else if(r.score>=35)r.grade='C';
  else if(r.score>=15)r.grade='B';
  else r.grade='A';
  return r;
}}

function buildRiskHTML(risk,node){{
  const gc={{'A':'grade-a','B':'grade-b','C':'grade-c','D':'grade-d','E':'grade-e'}};
  const gl={{'A':'Low Risk','B':'Moderate','C':'Elevated','D':'High Risk','E':'Critical'}};
  const gclr={{'A':'var(--green)','B':'#84cc16','C':'var(--yellow)','D':'var(--orange)','E':'var(--red)'}};
  let h=`<div class="panel-section"><div class="risk-card">
    <div class="risk-header"><div class="risk-label">Risk Score</div><div class="risk-grade ${{gc[risk.grade]}}">${{risk.grade}}</div></div>
    <div class="gauge-wrap">
      <div class="gauge-val" style="left:${{Math.min(risk.score,95)}}%;color:${{gclr[risk.grade]}}">${{risk.score}}</div>
      <div class="gauge-bg"><div class="gauge-fill" style="width:${{risk.score}}%;background:linear-gradient(90deg,${{gclr[risk.grade]}},transparent)"></div></div>
      <div class="gauge-labels"><span>0 Safe</span><span>25</span><span>50</span><span>75</span><span>100 Critical</span></div>
    </div>
    <p style="font-size:11px;color:var(--text2);margin-top:2px;text-align:center">${{gl[risk.grade]}} — `;
  if(node.type==='supplier')h+=`${{risk.dependencyPct.toFixed(1)}}% of total revenue flows through this supplier`;
  else if(node.type==='product')h+=`${{node.supply_concentration}}% supply concentration risk`;
  else h+=`${{risk.dependencyPct.toFixed(1)}}% revenue dependency`;
  h+=`</p></div></div>`;

  // Financial Impact Summary
  if(risk.revenueAtRisk>0){{
    h+=`<div class="panel-section"><div class="impact-summary">
      <div class="is-title">Projected Impact if Disrupted</div>`;
    risk.details.forEach(d=>{{
      const c=d.pct>66?'red':(d.pct>33?'orange':'green');
      h+=`<div class="is-row"><span class="is-label">${{d.label}}</span><span class="is-val" style="color:var(--${{c}})">${{d.val}}</span></div>`;
    }});
    h+=`</div></div>`;
  }}
  return h;
}}

function visualizeBlast(node,blast){{
  blastActive=true;
  const ov=document.getElementById('modeOverlay');ov.classList.add('active');
  document.getElementById('modeText').textContent=`Blast Radius: ${{node.name}} — ${{blast.totalAffected}} affected`;

  nodeG.selectAll('.node-group').transition().duration(400).attr('opacity',d=>blast.allAffectedIds.has(d.id)?1:.08);
  linkG.selectAll('line').transition().duration(400)
    .attr('stroke-opacity',d=>{{const s=typeof d.source==='object'?d.source.id:d.source;const t=typeof d.target==='object'?d.target.id:d.target;return(blast.allAffectedIds.has(s)&&blast.allAffectedIds.has(t))?.7:.02;}})
    .attr('stroke-width',d=>{{const s=typeof d.source==='object'?d.source.id:d.source;const t=typeof d.target==='object'?d.target.id:d.target;if(blast.allAffectedIds.has(s)&&blast.allAffectedIds.has(t))return d.relationship==='SUPPLIES'&&d.is_primary?3:2;return .5;}})
    .attr('stroke',d=>{{const s=typeof d.source==='object'?d.source.id:d.source;const t=typeof d.target==='object'?d.target.id:d.target;if(!blast.allAffectedIds.has(s)||!blast.allAffectedIds.has(t))return'#222';if(s===node.id||t===node.id)return'#ef4444';if(blast.ring1.some(r=>r.node.id===s||r.node.id===t))return'#f97316';return'#eab308';}});

  nodeG.selectAll('.node-circle').transition().duration(400)
    .attr('r',d=>{{if(d.id===node.id)return NS[d.type]*2;if(blast.ring1.some(r=>r.node.id===d.id))return NS[d.type]*1.5;if(blast.ring2.some(r=>r.node.id===d.id))return NS[d.type]*1.3;return NS[d.type];}})
    .attr('stroke-width',d=>{{if(d.id===node.id)return 3;if(blast.ring1.some(r=>r.node.id===d.id))return 2.5;return 1;}})
    .attr('stroke',d=>{{if(d.id===node.id)return'#ef4444';if(blast.ring1.some(r=>r.node.id===d.id))return'#f97316';if(blast.ring2.some(r=>r.node.id===d.id))return'#eab308';if(blast.ring3.some(r=>r.node.id===d.id))return'#22c55e';return d3.color(NC[d.type]).brighter(.5);}});

  blastG.selectAll('*').remove();
  [100,170,240].forEach((r,i)=>{{
    blastG.append('circle').attr('cx',node.x).attr('cy',node.y).attr('r',0)
      .attr('fill','none').attr('stroke',['#ef4444','#f97316','#eab308'][i]).attr('stroke-width',1.5).attr('stroke-dasharray','6,4').attr('opacity',0)
      .transition().duration(700).delay(i*180).attr('r',r).attr('opacity',.3).transition().duration(1800).attr('opacity',.08);
  }});
  for(let i=0;i<3;i++){{
    blastG.append('circle').attr('cx',node.x).attr('cy',node.y).attr('r',NS[node.type])
      .attr('fill','none').attr('stroke','#ef4444').attr('stroke-width',2).attr('opacity',.6)
      .transition().delay(i*500).duration(1200).attr('r',80).attr('opacity',0).remove();
  }}
}}

function clearBlast(){{
  blastActive=false;selectedNode=null;
  document.getElementById('modeOverlay').classList.remove('active');
  nodeG.selectAll('.node-group').transition().duration(300).attr('opacity',1);
  nodeG.selectAll('.node-circle').transition().duration(300).attr('r',d=>NS[d.type]).attr('stroke-width',d=>d.type==='category'||d.type==='warehouse'?2:1).attr('stroke',d=>d3.color(NC[d.type]).brighter(.5));
  linkG.selectAll('line').transition().duration(300)
    .attr('stroke',d=>LC[d.relationship]||'#334')
    .attr('stroke-width',d=>{{if(d.relationship==='SUPPLIES'&&d.is_primary)return 2;if(d.relationship==='PURCHASED')return Math.min(1+(d.order_count||0)*.2,3);return .8;}})
    .attr('stroke-opacity',d=>{{if(d.relationship==='SUPPLIES'&&d.is_primary)return .6;if(d.relationship==='BELONGS_TO')return .3;return .15;}});
  blastG.selectAll('*').transition().duration(300).attr('opacity',0).remove();
}}

function updatePanel(node,blast){{
  const panel=document.getElementById('sidePanel');
  document.getElementById('panelType').className='panel-type '+node.type;
  document.getElementById('panelType').textContent=node.type;
  document.getElementById('panelName').textContent=node.name;
  let html='';

  if(node.type==='supplier'){{
    document.getElementById('panelSub').textContent=`${{node.city}}, ${{node.state}} · Rating: ${{node.rating}}/5 · Lead: ${{node.lead_time_days}}d`;
    const pc=blast.ring1.filter(r=>r.isPrimary).length;
    const maxC=Math.max(...graphData.nodes.filter(n=>n.type==='supplier').map(n=>n.criticality_score));
    const critPct=(node.criticality_score/maxC)*100;
    const riskObj=computeRiskScore(node,blast);
    html+=buildRiskHTML(riskObj,node);
    html+=`<div class="panel-section"><div class="blast-section">
      <div class="blast-title"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="m12 8-4 4h8l-4-4z"/><path d="M8 12l4 4 4-4"/></svg> Blast Radius Analysis</div>
      <div class="blast-ring"><div class="ring-indicator ring-1">R1</div><div class="ring-text"><div class="ring-label">Direct Products</div><div class="ring-detail">${{pc}} primary · ${{blast.ring1.length-pc}} secondary</div></div><div class="ring-count">${{blast.ring1.length}}</div></div>
      <div class="blast-ring"><div class="ring-indicator ring-2">R2</div><div class="ring-text"><div class="ring-label">Affected Customers</div><div class="ring-detail">Downstream disruption</div></div><div class="ring-count">${{blast.ring2.length}}</div></div>
      <div class="blast-ring"><div class="ring-indicator ring-3">R3</div><div class="ring-text"><div class="ring-label">Alternate Suppliers</div><div class="ring-detail">Recovery options</div></div><div class="ring-count">${{blast.ring3.length}}</div></div>
    </div></div>`;
    html+=`<div class="panel-section"><h3>Criticality Spectrum</h3>
      <div class="spectrum-bar"><div class="spectrum-marker" style="left:${{critPct}}%;background:${{critPct>66?'#ef4444':critPct>33?'#f97316':'#22c55e'}}"></div></div>
      <div class="spectrum-labels"><span>Low</span><span>Med</span><span>High</span><span>Critical</span></div>
      <p style="font-size:11px;color:var(--text2);margin-top:6px">Score: <b style="color:var(--text)">${{node.criticality_score}}</b> / ${{maxC}}</p>
    </div>`;
    html+=`<div class="panel-section"><h3>Key Metrics</h3><div class="metric-grid">
      <div class="metric-card"><div class="val">${{node.total_products_supplied}}</div><div class="label">Products</div></div>
      <div class="metric-card ${{node.criticality_score>=8?'critical':node.criticality_score>=5?'warning':'good'}}"><div class="val">${{node.criticality_score}}</div><div class="label">Criticality</div></div>
      <div class="metric-card"><div class="val">₹${{fmt(node.total_value)}}</div><div class="label">Total Value</div></div>
      <div class="metric-card"><div class="val">${{node.lead_time_days}}d</div><div class="label">Lead Time</div></div>
    </div></div>`;
    html+=`<div class="panel-section"><h3>Supplied Products (${{blast.ring1.length}})</h3><div class="rel-list">`;
    blast.ring1.sort((a,b)=>(b.isPrimary?1:0)-(a.isPrimary?1:0)).forEach(r=>{{
      html+=`<div class="rel-item" onclick="selectNode(graphData.nodes.find(n=>n.id==='${{r.node.id}}'))"><div class="rel-dot" style="background:var(--product)"></div><div class="rel-info"><div class="rel-name">${{r.node.name}}</div><div class="rel-meta">${{r.node.category}} · ₹${{fmt(r.price)}}</div></div><div class="rel-badge ${{r.isPrimary?'primary':'secondary'}}">${{r.isPrimary?'PRIMARY':'ALT'}}</div></div>`;
    }});
    html+='</div></div>';
    if(blast.ring2.length>0){{
      html+=`<div class="panel-section"><h3>Affected Customers (${{blast.ring2.length}})</h3><div class="rel-list">`;
      blast.ring2.slice(0,15).forEach(r=>{{
        html+=`<div class="rel-item" onclick="selectNode(graphData.nodes.find(n=>n.id==='${{r.node.id}}'))"><div class="rel-dot" style="background:var(--customer)"></div><div class="rel-info"><div class="rel-name">${{r.node.name}}</div><div class="rel-meta">via ${{r.via.name}}</div></div></div>`;
      }});
      html+='</div></div>';
    }}
  }}
  else if(node.type==='product'){{
    document.getElementById('panelSub').textContent=`${{node.category}} > ${{node.sub_category}} · ${{node.manufacturer}}`;
    const is=node.inventory_status||'ok';
    const sups=blast.ring1.filter(r=>r.node.type==='supplier');
    const custs=blast.ring1.filter(r=>r.node.type==='customer');
    const vulnPct=node.has_single_supplier?90:Math.max(10,100-node.supplier_count*30);
    const riskObj=computeRiskScore(node,blast);
    html+=buildRiskHTML(riskObj,node);
    html+=`<div class="panel-section"><h3>Product Metrics</h3><div class="metric-grid">
      <div class="metric-card"><div class="val">${{node.supplier_count}}</div><div class="label">Suppliers</div></div>
      <div class="metric-card ${{is==='low'?'critical':is==='high'?'good':'warning'}}"><div class="val">${{is.toUpperCase()}}</div><div class="label">Inventory</div></div>
      <div class="metric-card"><div class="val">${{node.total_inventory||0}}</div><div class="label">Stock</div></div>
      <div class="metric-card ${{node.has_single_supplier?'critical':'good'}}"><div class="val">${{node.has_single_supplier?'YES':'NO'}}</div><div class="label">Single Supplier</div></div>
    </div></div>`;
    html+=`<div class="panel-section"><h3>Supply Vulnerability</h3>
      <div class="spectrum-bar"><div class="spectrum-marker" style="left:${{vulnPct}}%;background:${{vulnPct>66?'#ef4444':vulnPct>33?'#f97316':'#22c55e'}}"></div></div>
      <div class="spectrum-labels"><span>Resilient</span><span>Moderate</span><span>Vulnerable</span><span>Critical</span></div>
    </div>`;
    html+=`<div class="panel-section"><div class="blast-section">
      <div class="blast-title"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/></svg> Impact Network</div>
      <div class="blast-ring"><div class="ring-indicator ring-1">S</div><div class="ring-text"><div class="ring-label">Suppliers</div></div><div class="ring-count">${{sups.length}}</div></div>
      <div class="blast-ring"><div class="ring-indicator ring-2">C</div><div class="ring-text"><div class="ring-label">Customers</div></div><div class="ring-count">${{custs.length}}</div></div>
      <div class="blast-ring"><div class="ring-indicator ring-3">P</div><div class="ring-text"><div class="ring-label">Sibling Products</div></div><div class="ring-count">${{blast.ring2.length}}</div></div>
    </div></div>`;
    if(sups.length){{
      html+=`<div class="panel-section"><h3>Suppliers (${{sups.length}})</h3><div class="rel-list">`;
      sups.forEach(r=>{{html+=`<div class="rel-item" onclick="selectNode(graphData.nodes.find(n=>n.id==='${{r.node.id}}'))"><div class="rel-dot" style="background:var(--supplier)"></div><div class="rel-info"><div class="rel-name">${{r.node.name}}</div><div class="rel-meta">${{r.node.city}} · ₹${{fmt(r.price)}}</div></div><div class="rel-badge ${{r.isPrimary?'primary':'secondary'}}">${{r.isPrimary?'PRIMARY':'ALT'}}</div></div>`;}});
      html+='</div></div>';
    }}
    if(custs.length){{
      html+=`<div class="panel-section"><h3>Customers (${{custs.length}})</h3><div class="rel-list">`;
      custs.slice(0,12).forEach(r=>{{html+=`<div class="rel-item" onclick="selectNode(graphData.nodes.find(n=>n.id==='${{r.node.id}}'))"><div class="rel-dot" style="background:var(--customer)"></div><div class="rel-info"><div class="rel-name">${{r.node.name}}</div><div class="rel-meta">${{r.orders||0}} orders · ₹${{fmt(r.amount)}}</div></div></div>`;}});
      html+='</div></div>';
    }}
  }}
  else if(node.type==='customer'){{
    document.getElementById('panelSub').textContent=`${{node.customer_type}} · ${{node.city}} · Cat ${{node.customer_category}}`;
    const depPct=Math.min(100,(blast.ring1.length/20)*100);
    const riskObj=computeRiskScore(node,blast);
    html+=buildRiskHTML(riskObj,node);
    html+=`<div class="panel-section"><h3>Customer Metrics</h3><div class="metric-grid">
      <div class="metric-card"><div class="val">${{node.total_orders}}</div><div class="label">Orders</div></div>
      <div class="metric-card"><div class="val">₹${{fmt(node.total_spend)}}</div><div class="label">Spend</div></div>
      <div class="metric-card"><div class="val">₹${{fmt(node.credit_limit)}}</div><div class="label">Credit Limit</div></div>
      <div class="metric-card"><div class="val">${{node.customer_category}}</div><div class="label">Category</div></div>
    </div></div>`;
    html+=`<div class="panel-section"><h3>Supply Chain Dependency</h3>
      <div class="spectrum-bar"><div class="spectrum-marker" style="left:${{depPct}}%;background:${{depPct>66?'#ef4444':depPct>33?'#f97316':'#22c55e'}}"></div></div>
      <div class="spectrum-labels"><span>Low</span><span>Moderate</span><span>High</span><span>Very High</span></div>
      <p style="font-size:11px;color:var(--text2);margin-top:6px"><b style="color:var(--text)">${{blast.ring1.length}}</b> products from <b style="color:var(--text)">${{blast.ring2.length}}</b> suppliers</p>
    </div>`;
    html+=`<div class="panel-section"><div class="blast-section">
      <div class="blast-title"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/></svg> Dependency Network</div>
      <div class="blast-ring"><div class="ring-indicator ring-1">R1</div><div class="ring-text"><div class="ring-label">Products</div></div><div class="ring-count">${{blast.ring1.length}}</div></div>
      <div class="blast-ring"><div class="ring-indicator ring-2">R2</div><div class="ring-text"><div class="ring-label">Suppliers</div></div><div class="ring-count">${{blast.ring2.length}}</div></div>
    </div></div>`;
    if(blast.ring1.length){{
      html+=`<div class="panel-section"><h3>Products (${{blast.ring1.length}})</h3><div class="rel-list">`;
      blast.ring1.sort((a,b)=>(b.amount||0)-(a.amount||0)).slice(0,15).forEach(r=>{{html+=`<div class="rel-item" onclick="selectNode(graphData.nodes.find(n=>n.id==='${{r.node.id}}'))"><div class="rel-dot" style="background:var(--product)"></div><div class="rel-info"><div class="rel-name">${{r.node.name}}</div><div class="rel-meta">${{r.orders||0}} orders · ₹${{fmt(r.amount)}}</div></div></div>`;}});
      html+='</div></div>';
    }}
  }}
  else if(node.type==='category'){{
    const prods=graphData.nodes.filter(n=>n.type==='product'&&n.category===node.name);
    const lo=prods.filter(p=>p.inventory_status==='low').length;
    const ss=prods.filter(p=>p.has_single_supplier).length;
    document.getElementById('panelSub').textContent=prods.length+' products';
    const riskPct=(ss/prods.length)*100;
    html+=`<div class="panel-section"><h3>Category Overview</h3><div class="metric-grid">
      <div class="metric-card"><div class="val">${{prods.length}}</div><div class="label">Products</div></div>
      <div class="metric-card ${{lo>5?'critical':lo>0?'warning':'good'}}"><div class="val">${{lo}}</div><div class="label">Low Stock</div></div>
      <div class="metric-card"><div class="val">${{ss}}</div><div class="label">Single Supplier</div></div>
      <div class="metric-card"><div class="val">${{new Set(prods.map(p=>p.manufacturer)).size}}</div><div class="label">Manufacturers</div></div>
    </div></div>`;
    html+=`<div class="panel-section"><h3>Category Risk Spectrum</h3>
      <div class="spectrum-bar"><div class="spectrum-marker" style="left:${{riskPct}}%;background:${{riskPct>66?'#ef4444':riskPct>33?'#f97316':'#22c55e'}}"></div></div>
      <div class="spectrum-labels"><span>Low</span><span>Moderate</span><span>High</span><span>Critical</span></div>
      <p style="font-size:11px;color:var(--text2);margin-top:6px">${{Math.round(riskPct)}}% single-supplier dependency</p>
    </div>`;
  }}
  else if(node.type==='warehouse'){{
    const stl=graphData.links.filter(l=>{{const t=typeof l.target==='object'?l.target.id:l.target;return t===node.id&&l.relationship==='STORED_IN';}});
    const tq=stl.reduce((s,l)=>s+(l.total_quantity||0),0);
    document.getElementById('panelSub').textContent=stl.length+' products · '+tq+' units';
    html+=`<div class="panel-section"><h3>Warehouse Metrics</h3><div class="metric-grid">
      <div class="metric-card"><div class="val">${{stl.length}}</div><div class="label">Products</div></div>
      <div class="metric-card"><div class="val">${{fmt(tq)}}</div><div class="label">Total Units</div></div>
    </div></div>`;
  }}

  document.getElementById('panelContent').innerHTML=html;
  panel.classList.add('open');
}}
function closePanel(){{document.getElementById('sidePanel').classList.remove('open');}}

// SEARCH
document.getElementById('searchInput').addEventListener('input',function(e){{
  const q=e.target.value.toLowerCase().trim();
  if(!q){{nodeG.selectAll('.node-group').transition().duration(200).attr('opacity',1);linkG.selectAll('line').transition().duration(200).attr('stroke-opacity',d=>{{if(d.relationship==='SUPPLIES'&&d.is_primary)return .6;if(d.relationship==='BELONGS_TO')return .3;return .15;}});return;}}
  const m=new Set();
  graphData.nodes.forEach(n=>{{if(n.name.toLowerCase().includes(q)||n.id.toLowerCase().includes(q)||(n.city||'').toLowerCase().includes(q)||(n.category||'').toLowerCase().includes(q)||(n.manufacturer||'').toLowerCase().includes(q))m.add(n.id);}});
  nodeG.selectAll('.node-group').transition().duration(200).attr('opacity',d=>m.has(d.id)?1:.05);
  linkG.selectAll('line').transition().duration(200).attr('stroke-opacity',.02);
}});

function toggleFilter(chip){{
  const t=chip.dataset.type;chip.classList.toggle('active');
  if(chip.classList.contains('active'))activeFilters.add(t);else activeFilters.delete(t);
  applyFilters();
}}
function applyFilters(){{
  nodeG.selectAll('.node-group').transition().duration(300).attr('opacity',d=>activeFilters.has(d.type)?1:.03);
  linkG.selectAll('line').transition().duration(300).attr('stroke-opacity',d=>{{
    const sn=typeof d.source==='object'?d.source:graphData.nodes.find(n=>n.id===d.source);
    const tn=typeof d.target==='object'?d.target:graphData.nodes.find(n=>n.id===d.target);
    if(!activeFilters.has(sn.type)||!activeFilters.has(tn.type))return .01;
    if(d.relationship==='SUPPLIES'&&d.is_primary)return .6;if(d.relationship==='BELONGS_TO')return .3;return .15;
  }});
}}
function setView(btn){{
  document.querySelectorAll('.view-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');clearBlast();closePanel();
  const v=btn.dataset.view;
  if(v==='suppliers'){{
    activeFilters.clear();activeFilters.add('supplier');activeFilters.add('category');
    document.querySelectorAll('.chip').forEach(c=>c.classList.toggle('active',activeFilters.has(c.dataset.type)));applyFilters();
  }} else if(v==='blast'){{
    activeFilters.clear();['supplier','product','customer','category','warehouse'].forEach(t=>activeFilters.add(t));
    document.querySelectorAll('.chip').forEach(c=>c.classList.add('active'));applyFilters();
    document.getElementById('modeOverlay').classList.add('active');
    document.getElementById('modeText').textContent='Click any node to analyze blast radius';
  }} else {{
    activeFilters.clear();['supplier','product','customer','category','warehouse'].forEach(t=>activeFilters.add(t));
    document.querySelectorAll('.chip').forEach(c=>c.classList.add('active'));applyFilters();
  }}
}}

// INIT WITH DATA
const embeddedData = {graph_json_str};
init(embeddedData);
</script>
</body>
</html>'''


def show_knowledge_graph_page(data):
    """Display the Supply Chain Knowledge Graph page inside Streamlit."""
    st.markdown("## 🔗 Supply Chain Knowledge Graph")
    st.markdown("*Interactive blast radius analysis — click any node to see its impact across the supply chain*")
    st.markdown("---")

    # KPI row
    col1, col2, col3, col4, col5 = st.columns(5)
    ps = data['product_suppliers']
    with col1:
        st.metric("Suppliers", f"{len(data['suppliers'])}")
    with col2:
        st.metric("Products", f"{len(data['products'])}")
    with col3:
        st.metric("Customers", f"{len(data['customers'])}")
    with col4:
        st.metric("Supply Links", f"{len(ps)}")
    with col5:
        # Count single-supplier products
        primary_counts = ps[ps['is_primary_supplier'] == True].groupby('product_id').size()
        single_supplier = (primary_counts <= 1).sum()
        st.metric("At-Risk Products", f"{single_supplier}", delta="single supplier", delta_color="inverse")

    st.markdown("---")

    # Build graph data
    with st.spinner("Building knowledge graph..."):
        graph_data = prepare_graph_data(data)
        graph_json = json.dumps(graph_data, separators=(',', ':'))

    # Render the interactive D3.js visualization
    html_content = build_kg_html(graph_json)
    components.html(html_content, height=750, scrolling=False)

    # Info expander below the graph
    with st.expander("ℹ️ How to use the Knowledge Graph"):
        st.markdown("""
        **Navigation:**
        - **Scroll** to zoom in/out
        - **Drag** the background to pan
        - **Drag** a node to reposition it
        - **Click** any node to analyze its blast radius

        **Blast Radius Analysis:**
        - **Ring 1 (Red):** Direct connections — products supplied, customers served
        - **Ring 2 (Orange):** Secondary impact — downstream customers, dependent suppliers
        - **Ring 3 (Yellow):** Recovery paths — alternate suppliers, mitigation options

        **Spectrum Indicators** in the side panel show:
        - **Criticality Spectrum:** How critical a supplier is (sole-source dependencies)
        - **Supply Vulnerability:** How at-risk a product is from supplier disruption
        - **Dependency Spectrum:** How heavily a customer depends on the chain

        **View Modes:**
        - **Full Graph:** See all entities and relationships
        - **Supplier Focus:** Focus on suppliers and categories only
        - **Blast Mode:** Dedicated disruption analysis mode
        """)
