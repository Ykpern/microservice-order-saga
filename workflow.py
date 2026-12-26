"""Replay multiple orders with simulated payment failures and track inventory compensation, confirmed order value and saga transition counts."""
from app import Inventory, Payment, order
from collections import Counter

def run(data):
    inventory = Inventory(data['stock'])
    trace = []
    for req in data['orders']:
        states = order(inventory, Payment(req['approve']), req['quantity'], req['total'])
        trace.append({'id': req['id'], 'states': states, 'remaining_stock': inventory.stock, 'confirmed_value': req['total'] if states[-1] == 'confirmed' else 0})
    return {'orders': trace, 'final_stock': inventory.stock, 'steps': dict(Counter((s for r in trace for s in r['states']))), 'confirmed_total': sum((r['confirmed_value'] for r in trace))}
