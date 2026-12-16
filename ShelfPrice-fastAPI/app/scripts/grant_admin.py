"""Grant ADMIN to an existing user. Use it to create the first admin.

    python -m app.scripts.grant_admin someone@example.com

Run it from ShelfPrice-fastAPI/ with the same .env as the app. To run it inside the Graft container:
    docker exec shelfprice_graft python -m app.scripts.grant_admin someone@example.com
"""
import sys

from app.config import settings  # noqa: F401  (loads .env)
from app.services.errors import ServiceError
from app.services.permission_service import grant_admin_by_email


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        p = grant_admin_by_email(sys.argv[1])
    except ServiceError as e:
        print(f"error: {e.message}")
        return 1
    print(f"user {p.user_id} now has ADMIN (permission id {p.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
