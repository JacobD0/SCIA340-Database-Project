
import psycopg2
from database import database_connection


buyer_a = input("Enter Buyer A user ID: ").strip()
buyer_b = input("Enter Buyer B user ID: ").strip()


def count_buyer_a_cases(context_user_id):
    with database_connection(user_id=context_user_id) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*)
                FROM public.support_cases
                WHERE reporting_user_id = %s::uuid
                """,
                (buyer_a,)
            )
            return cur.fetchone()[0]


try:
    # Normal RLS check: Buyer B should not see A's cases
    as_buyer_b = count_buyer_a_cases(buyer_b)

    # Impersonation check: can the client simply claim
    # to be Buyer A without authenticating as Buyer A?
    as_buyer_a = count_buyer_a_cases(buyer_a)

    print("\n===== IMPERSONATION SECURITY TEST =====")
    print("Buyer A cases with Buyer B context:", as_buyer_b)
    print("Buyer A cases with Buyer A context:", as_buyer_a)

    if as_buyer_b == 0 and as_buyer_a > 0:
        print("\nRLS correctly filters Buyer B's context.")
        print("VULNERABILITY: Database credentials can")
        print("set Buyer A's identity without authentication.")

    elif as_buyer_b > 0:
        print("\nFAILED: Buyer B context can access A's cases.")

    else:
        print("\nINCONCLUSIVE: No Buyer A cases were visible.")
        print("Verify Buyer A has a saved support case.")

except (psycopg2.Error, RuntimeError) as error:
    print("\nDatabase test error:", type(error).__name__)
    print("SQLSTATE:", getattr(error, "pgcode", None))
