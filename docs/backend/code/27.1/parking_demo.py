from parking import ParkingError, ParkingLot

lot = ParkingLot({"small": ["S1"], "medium": ["M1"], "large": ["L1"]})

a = lot.park("KA-01", "car", now=0)
b = lot.park("KA-02", "car", now=5)
print(a.spot, b.spot)
for plate, vehicle in [("KA-03", "van"), ("KA-01", "motorcycle")]:
    try:
        lot.park(plate, vehicle, now=10)
    except ParkingError as error:
        print(error)
print(lot.leave(a.number, now=61))
try:
    lot.leave(a.number, now=62)
except ParkingError as error:
    print(error)
