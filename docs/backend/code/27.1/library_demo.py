from datetime import date, timedelta

from library import Library, Refused

day = date(2026, 1, 1)
library = Library({"H1": "Hamlet"})

library.borrow("H1", "asha", day)
library.reserve("Hamlet", "ben")
late = day + timedelta(days=17)
print(library.give_back("H1", late))
try:
    library.borrow("H1", "chen", late)
except Refused as error:
    print(error)
print(library.borrow("H1", "ben", late).due)
library.give_back("H1", late)
try:
    library.give_back("H1", late)       # scanned twice at the desk
except Refused as error:
    print(error)
