def send_email(to: str, body: str) -> None:
    print(f"[mail to {to}] {body}")


def send_slack(channel: str, body: str) -> None:
    print(f"[slack #{channel}] {body}")


HANDLERS = {"email": send_email, "slack": send_slack}


def notify(kind: str, target: str, body: str) -> None:
    # dynamic dispatch: static analysis cannot see which handler runs
    HANDLERS[kind](target, body)
