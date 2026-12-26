from saga_services import Inventory, Payment, order
i = Inventory(3)
assert order(i, Payment(False), 2, 10)[-1] == 'released' and i.stock == 3
assert order(i, Payment(), 2, 10)[-1] == 'confirmed' and i.stock == 1
print('Saga tests passed')
