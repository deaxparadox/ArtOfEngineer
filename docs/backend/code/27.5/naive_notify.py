sent = []


def email(user, text):
    sent.append(("email", user))


def sms(user, text):
    raise TimeoutError("sms provider did not answer")


def show_cancelled(user):
    text = "Tonight's show is cancelled"
    email(user, text)
    sms(user, text)


if __name__ == "__main__":
    for attempt in (1, 2, 3):          # the caller retries the whole thing
        try:
            show_cancelled("asha")
            break
        except TimeoutError:
            pass
    print(sent)
