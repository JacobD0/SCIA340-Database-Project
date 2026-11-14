
"""Support employees can access only assigned cases."""

from audit import record_event


def support_staff_menu(account, store):
    if (
        account["role"] != "support"
        or not account.get("active", True)
    ):
        print("Access denied.")
        return

    while True:
        print("\n===== SUPPORT EMPLOYEE MENU =====")
        print("1. View My Assigned Cases")
        print("2. Log Out")

        choice = input("Select an option: ").strip()

        if choice == "1":
            view_assigned_cases(account, store)

        elif choice == "2":
            print("Support employee logged out.")
            return

        else:
            print("Invalid selection.")


def view_assigned_cases(account, store):
    if (
        account["role"] != "support"
        or not account.get("active", True)
    ):
        print("Access denied.")
        return

    assigned = [
        case for case in store.support_cases.values()
        if case["assigned_staff_email"] == account["email"]
    ]

    print("\n===== MY ASSIGNED CASES =====")

    if not assigned:
        print("No cases assigned to you.")
        return

    for case in assigned:
        print(
            f"Case #{case['id']} | "
            f"Order #{case['order_id']} | "
            f"{case['status']}"
        )

    value = input(
        "Case ID to investigate (0 to return): "
    ).strip()

    if value == "0":
        return

    try:
        case_id = int(value)

    except ValueError:
        print("Invalid case ID.")
        return

    case = store.support_cases.get(case_id)

    if (
        case is None
        or case["assigned_staff_email"] != account["email"]
    ):
        print("Case not found.")
        return

    record_event(
        store,
        account["email"],
        "CASE_VIEWED",
        f"case:{case_id}"
    )

    print("\n===== ASSIGNED CASE DETAILS =====")
    print(f"Case ID: {case_id}")
    print(f"Reporter: {case['reporter_email']}")
    print(f"Category: {case['category']}")
    print(f"Description: {case['description']}")
    print(f"Status: {case['status']}")

    if case["status"] == "Open":
        confirm = input(
            "Mark as In Progress? (y/n): "
        ).strip().lower()

        if confirm == "y":
            case["status"] = "In Progress"

            record_event(
                store,
                account["email"],
                "CASE_STARTED",
                f"case:{case_id}"
            )

            print("Case moved to In Progress.")

    elif case["status"] == "In Progress":
        confirm = input(
            "Resolve this case? (y/n): "
        ).strip().lower()

        if confirm != "y":
            return

        while True:
            resolution = input(
                "Resolution (1-500 characters): "
            ).strip()

            if (
                1 <= len(resolution) <= 500
                and all(
                    ord(ch) >= 32 and ord(ch) != 127
                    for ch in resolution
                )
            ):
                break

            print("Enter 1-500 printable characters.")

        case["resolution"] = resolution
        case["status"] = "Resolved"

        record_event(
            store,
            account["email"],
            "CASE_RESOLVED",
            f"case:{case_id}"
        )

        print("Case resolved.")
        print("Reporter can view the resolution.")

    else:
        print("This case has already been resolved.")
