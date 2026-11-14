
"""Security audit events for the marketplace demo."""

from datetime import datetime, timezone


def record_event(store, actor, action, target):
    store.audit_events.append({
        "id": len(store.audit_events) + 1,
        "time": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),
        "actor": actor,
        "action": action,
        "target": target,
    })


def audit_menu(account, store):
    if account["role"] not in ("admin", "auditor"):
        print("Access denied.")
        return

    print("\n===== SECURITY AUDIT EVENTS =====")

    if not store.audit_events:
        print("No audit events recorded.")
        return

    for event in store.audit_events:
        print("--------------------------------")
        print(f"Event: {event['id']}")
        print(f"Time: {event['time']}")
        print(f"Actor: {event['actor']}")
        print(f"Action: {event['action']}")
        print(f"Target: {event['target']}")
