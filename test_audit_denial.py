
import psycopg2
from database import database_connection

try:
    with database_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT current_user")
                print("Database account:", cur.fetchone()[0])

                cur.execute("""
                    INSERT INTO public.audit_events (
                        actor_id,
                        event_type,
                        target_table,
                        target_id,
                        event_details
                    )
                    VALUES (
                        NULL,
                        'UNAUTHORIZED_TEST',
                        'audit_events',
                        'test',
                        '{}'::jsonb
                    )
                """)

                print("FAILED: Insert was not blocked.")

        except psycopg2.Error as error:
            if error.pgcode == "42501":
                print("PASSED: Permission denied.")
                print("The account cannot insert audit events.")
            else:
                print("INCONCLUSIVE: SQLSTATE:", error.pgcode)
                print("The insert failed for a different reason.")

        finally:
            conn.rollback()

except (psycopg2.Error, RuntimeError) as error:
    print("Connection or test error:", type(error).__name__)
