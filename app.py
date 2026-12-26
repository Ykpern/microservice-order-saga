class Inventory:

    def __init__(self, stock=3):
        self.stock = stock

    def reserve(self, n):
        if n < 1 or self.stock < n:
            return False
        self.stock -= n
        return True

    def release(self, n):
        self.stock += n

class Payment:

    def __init__(self, approve=True):
        self.approve = approve

    def authorize(self, total):
        return self.approve and total >= 0

def order(inventory, payment, n, total):
    if not inventory.reserve(n):
        return ['inventory_rejected']
    if not payment.authorize(total):
        inventory.release(n)
        return ['reserved', 'payment_rejected', 'released']
    return ['reserved', 'authorized', 'confirmed']
if __name__ == '__main__':
    print(order(Inventory(), Payment(False), 2, 100))
