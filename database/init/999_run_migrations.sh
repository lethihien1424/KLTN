# #!/bin/sh
# set -e

# echo "===== START MIGRATIONS ====="

# for file in /migrations/*.sql; do
#     [ -f "$file" ] || continue

#     echo "Running migration: $file"

#     psql -v ON_ERROR_STOP=1 \
#         --username "$POSTGRES_USER" \
#         --dbname "$POSTGRES_DB" \
#         -f "$file"
# done

# echo "===== MIGRATIONS COMPLETED ====="