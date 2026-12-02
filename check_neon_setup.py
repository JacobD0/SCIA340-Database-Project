"""Read-only Neon role, grant, RLS and function inspection for the SCIA 340 project.

Run from the project folder with `python check_neon_setup.py`.
Uses database.py and the local .env; prints no credentials or user records.
"""

import psycopg2
from database import database_connection


def display(title, headers, rows):
    print(f"\n=== {title} ===")
    if not rows:
        print("(none)")
        return
    cleaned = [tuple("-" if value is None else str(value) for value in row) for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in cleaned)) for i, h in enumerate(headers)]
    print("  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in cleaned:
        print("  ".join(val.ljust(widths[i]) for i, val in enumerate(row)))


def fetch(conn, statement):
    with conn.cursor() as cur:
        cur.execute(statement)
        return cur.fetchall()


def main():
    print("Read-only inspection; no database records or permissions will be modified.")
    try:
        with database_connection() as conn:
            display("CURRENT CLI DATABASE IDENTITY",
                ("session_user", "current_user", "superuser", "bypass_rls", "can_create_roles"),
                fetch(conn, """
                    SELECT session_user, current_user,
                           r.rolsuper, r.rolbypassrls, r.rolcreaterole
                    FROM pg_catalog.pg_roles r
                    WHERE r.rolname = current_user
                """))
            display("MARKETPLACE DATABASE ROLES",
                ("role", "login", "inherit", "superuser", "bypass_rls"),
                fetch(conn, """
                    SELECT rolname, rolcanlogin, rolinherit, rolsuper, rolbypassrls
                    FROM pg_catalog.pg_roles
                    WHERE rolname LIKE 'mp_%' OR rolname = current_user
                    ORDER BY rolname
                """))
            display("ROLE MEMBERSHIPS",
                ("member", "granted_role"),
                fetch(conn, """
                    SELECT member.rolname, parent.rolname
                    FROM pg_catalog.pg_auth_members m
                    JOIN pg_catalog.pg_roles member ON member.oid = m.member
                    JOIN pg_catalog.pg_roles parent ON parent.oid = m.roleid
                    WHERE member.rolname LIKE 'mp_%'
                       OR parent.rolname LIKE 'mp_%'
                       OR member.rolname = current_user
                    ORDER BY 1, 2
                """))
            display("TABLE OWNER AND RLS",
                ("table", "owner", "rls_enabled", "rls_forced"),
                fetch(conn, """
                    SELECT c.relname, pg_catalog.pg_get_userbyid(c.relowner),
                           c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_catalog.pg_class c
                    JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public'
                      AND c.relname IN ('users', 'profiles', 'listings', 'orders',
                           'order_items', 'payment_tokens', 'messages', 'reviews',
                           'support_cases', 'account_actions', 'audit_events')
                      AND c.relkind IN ('r', 'p')
                    ORDER BY c.relname
                """))
            display("TABLE PRIVILEGES BY ROLE",
                ("role", "table", "SELECT", "INSERT", "UPDATE", "DELETE"),
                fetch(conn, """
                    SELECT r.rolname, c.relname,
                           has_table_privilege(r.oid, c.oid, 'SELECT'),
                           has_table_privilege(r.oid, c.oid, 'INSERT'),
                           has_table_privilege(r.oid, c.oid, 'UPDATE'),
                           has_table_privilege(r.oid, c.oid, 'DELETE')
                    FROM pg_catalog.pg_roles r
                    CROSS JOIN pg_catalog.pg_class c
                    JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                    WHERE (r.rolname IN ('mp_app', 'mp_admin', 'mp_auditor', 'mp_support')
                           OR r.rolname = current_user)
                      AND n.nspname = 'public'
                      AND c.relname IN ('profiles', 'support_cases',
                           'account_actions', 'audit_events', 'users')
                      AND c.relkind IN ('r', 'p')
                    ORDER BY r.rolname, c.relname
                """))
            display("RELEVANT SQL FUNCTIONS",
                ("function", "arguments", "owner", "security_definer", "CLI_can_execute"),
                fetch(conn, """
                    SELECT p.proname,
                           pg_catalog.pg_get_function_identity_arguments(p.oid),
                           pg_catalog.pg_get_userbyid(p.proowner),
                           p.prosecdef,
                           has_function_privilege(current_user, p.oid, 'EXECUTE')
                    FROM pg_catalog.pg_proc p
                    JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace
                    WHERE n.nspname = 'public'
                      AND (p.proname ILIKE '%account%'
                        OR p.proname ILIKE '%register%'
                        OR p.proname ILIKE '%login%'
                        OR p.proname ILIKE '%checkout%'
                        OR p.proname ILIKE '%fulfill%'
                        OR p.proname ILIKE '%support%'
                        OR p.proname ILIKE '%case%'
                        OR p.proname ILIKE '%admin%'
                        OR p.proname ILIKE '%audit%')
                    ORDER BY p.proname
                """))
            display("SUPPORT / AUDIT RLS POLICIES",
                ("table", "policy", "roles", "command"),
                fetch(conn, """
                    SELECT tablename, policyname, array_to_string(roles, ','), cmd
                    FROM pg_catalog.pg_policies
                    WHERE schemaname = 'public'
                      AND tablename IN ('support_cases', 'account_actions',
                                        'audit_events', 'profiles')
                    ORDER BY tablename, policyname
                """))
            print("\nInspection complete. Results include metadata only, not passwords or records.")
    except (psycopg2.Error, RuntimeError) as error:
        print("\nInspection failed:", type(error).__name__)
        if isinstance(error, psycopg2.Error):
            print("SQLSTATE:", error.pgcode)
        print("Check that database.py connects and your database login can read catalogs.")


if __name__ == '__main__':
    main()
