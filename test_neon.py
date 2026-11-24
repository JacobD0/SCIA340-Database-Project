
from database import database_connection
import psycopg2

try:
    with database_connection() as conn:
        with conn.cursor() as cur:

            # Test database connection
            cur.execute("""
                SELECT current_database(), current_user
            """)

            database, user = cur.fetchone()

            print("\n===== NEON CONNECTION TEST =====")
            print("Connection successful!")
            print("Database:", database)
            print("Database user:", user)

            # Check number of stored accounts
            cur.execute("SELECT COUNT(*) FROM public.users")
            user_count = cur.fetchone()[0]

            print("\n===== DATABASE STORAGE =====")
            print("Registered accounts:", user_count)

            # Check database write privileges
            cur.execute("""
                SELECT
                    has_table_privilege(
                        current_user, 'public.users', 'INSERT'
                    ),
                    has_table_privilege(
                        current_user, 'public.profiles', 'INSERT'
                    )
            """)

            users_insert, profiles_insert = cur.fetchone()

            print("\n===== WRITE PERMISSIONS =====")
            print("Can insert users:", users_insert)
            print("Can insert profiles:", profiles_insert)

            # Look for a specific test account
            email = input(
                "\nEnter fictional test account email: "
            ).strip().lower()

            cur.execute("""
                SELECT user_id, account_type, account_status
                FROM public.users
                WHERE LOWER(email) = %s
            """, (email,))

            result = cur.fetchone()

            if result:
                print("\nAccount found in Neon!")
                print("User ID:", result[0])
                print("Account type:", result[1])
                print("Account status:", result[2])
            else:
                print("\nAccount NOT found in Neon.")

except psycopg2.Error as error:
    print("\nDatabase test failed.")
    print("Error type:", type(error).__name__)
    print("SQLSTATE:", error.pgcode)

except RuntimeError as error:
    print("\nConfiguration error:", error)
