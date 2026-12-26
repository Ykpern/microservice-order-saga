"""Replay multiple orders with simulated payment failures and track inventory compensation, confirmed order value and saga transition counts."""
from saga_services import Inventory, Payment, order
from collections import Counter

def base_run(data):
    inventory = Inventory(data['stock'])
    trace = []
    for req in data['orders']:
        states = order(inventory, Payment(req['approve']), req['quantity'], req['total'])
        trace.append({'id': req['id'], 'states': states, 'remaining_stock': inventory.stock, 'confirmed_value': req['total'] if states[-1] == 'confirmed' else 0})
    return {'orders': trace, 'final_stock': inventory.stock, 'steps': dict(Counter((s for r in trace for s in r['states']))), 'confirmed_total': sum((r['confirmed_value'] for r in trace))}


from compensation_journal import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
