import time


def charge_card():
    time.sleep(0.1)                  # waiting for the card network


def render_ticket():
    total = 0
    for i in range(2_000_000):       # computing: barcodes, layout
        total += i * i
    return total
