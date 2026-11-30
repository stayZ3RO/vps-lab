#!/bin/sh
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
cat > "$tmp/bin/docker" <<'DOCKER'
#!/bin/sh
set -eu
case "$*" in
    'exec umami-db pg_dump -U umami -d umami -Fc') printf 'test dump\n' ;;
    'exec -i umami-db pg_restore --list')
        grep -qx 'test dump' || exit 2
        exit "${RESTORE_STATUS:-0}"
        ;;
    *) exit 2 ;;
esac
DOCKER
# Keep the dump name deterministic across midnight.
cat > "$tmp/bin/date" <<'DATE'
#!/bin/sh
[ "$*" = '-u +%F' ] && echo 2030-01-02
DATE
chmod +x "$tmp/bin/docker" "$tmp/bin/date"
export PATH="$tmp/bin:$PATH"
export UMAMI_BACKUP_DIR="$tmp/backup dir"
mkdir "$UMAMI_BACKUP_DIR"
cd "$UMAMI_BACKUP_DIR"
touch -d '15 days ago' umami-old.dump umami-old.dump.sha256
touch -d '14 days ago' umami-boundary.dump umami-boundary.dump.sha256
touch -d '13 days ago' umami-recent.dump
RESTORE_STATUS=0 sh "$root/configs/umami/backup-umami.sh"

name=umami-2030-01-02.dump
printf 'test dump\n' | cmp - "$name"
sha256sum "$name" | cmp - "$name.sha256"
test ! -e umami-old.dump
test ! -e umami-old.dump.sha256
test ! -e umami-boundary.dump
test ! -e umami-boundary.dump.sha256
test -f umami-recent.dump
rm umami-recent.dump
set -- *
test "$#" -eq 2
# A failed archive check must preserve the previous same-day backup pair.
printf 'previous dump\n' > "$name"
sha256sum "$name" > "$name.sha256"
rc=0
RESTORE_STATUS=1 sh "$root/configs/umami/backup-umami.sh" || rc=$?
test "$rc" -eq 1
printf 'previous dump\n' | cmp - "$name"
sha256sum "$name" | cmp - "$name.sha256"
test ! -e "$name.tmp"
test ! -e "$name.sha256.tmp"
echo ok
