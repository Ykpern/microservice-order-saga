"""Explicit saga transition journal and compensation invariants."""

def analyze(data):
    stock=data["stock"]; journal=[]; reserved=0; revenue=0
    for order in data["orders"]:
        quantity=order["quantity"]
        if quantity<=0: raise ValueError("Invalid quantity")
        steps=["received"]
        if stock<quantity: steps.append("rejected")
        else:
            stock-=quantity
            steps.append("reserved")
            if order["approve"]:
                steps.extend(["paid","committed"]); revenue+=order["total"]; reserved+=quantity
            else:
                steps.extend(["payment_declined","compensated"]); stock+=quantity
        journal.append({"id":order["id"],"steps":steps,"available_stock":stock})
    return {"journal":journal,"revenue":revenue,"stock":stock,"inventory_invariant":stock+reserved==data["stock"]}
