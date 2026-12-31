from notify import Notifier
from providers import Provider

email, sms = Provider(), Provider(lose_answers=1)
notifier = Notifier({"email": email.send, "sms": sms.send},
                    {"asha": ["email", "sms"]})

notifier.publish("cancel-31dec", "asha", "Show cancelled", now=0)
notifier.publish("cancel-31dec", "asha", "Show cancelled", now=0)
for now in (0, 10, 30):
    notifier.run_due(now)
    print(now, [(d.channel, d.status, d.attempts)
                for d in notifier.deliveries.values()])
print("calls", email.calls, sms.calls,
      "messages", len(email.delivered), len(sms.delivered))
