from parking import ALLOWED, ParkingError, ParkingLot

WITH_CHARGERS = {**ALLOWED, "electric car": ("charger", "medium", "large")}

lot = ParkingLot({"medium": ["M1"], "charger": ["E1"]},
                 allowed=WITH_CHARGERS)
print(lot.park("EV-1", "electric car", 0).spot)
print(lot.park("KA-01", "car", 0).spot)
try:
    lot.park("KA-02", "car", 0)
except ParkingError as error:
    print(error)
