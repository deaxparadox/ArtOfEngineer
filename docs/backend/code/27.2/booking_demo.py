from booking import HoldExpired, SeatTaken, Show

show = Show(["A1", "A2", "A3"])
asha = show.hold("asha", ["A1", "A2"], now=0)
try:
    show.hold("ben", ["A2", "A3"], now=10)
except SeatTaken as error:
    print("taken:", error)
print(show.available(now=10))
print(show.available(now=300))
ben = show.hold("ben", ["A2", "A3"], now=301)
try:
    show.confirm(asha, now=302)
except HoldExpired as error:
    print(error)
print(show.confirm(ben, now=302))
