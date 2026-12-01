#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")" && pwd)
config=/etc/changeguard/pilot.env
runtime=/run/changeguard
secret_file=$runtime/secrets.env

# The operator installs this nonsecret file as root mode 0600.
source "$config"
export AWS_REGION AWS_DEFAULT_REGION="$AWS_REGION"
compose=(docker compose -p changeguard-hosted -f "$root/compose.yml" --env-file "$config" --env-file "$secret_file")

publish() {
    aws cloudwatch put-metric-data --namespace "$METRIC_NAMESPACE" --metric-data "$1" >/dev/null
}

load_secrets() {
    install -d -m 0700 "$runtime"
    aws ssm get-parameter --name "$SECRET_PARAMETER" --with-decryption \
        --query Parameter.Value --output text | python3 "$root/host_ops.py" secrets "$secret_file"
}

verify_images() {
    for image in "$BACKEND_IMAGE" "$FRONTEND_IMAGE" "$POSTGRES_IMAGE" "$REDIS_IMAGE" "$CADDY_IMAGE"; do
        if [[ ! $image =~ @sha256:[0-9a-f]{64}$ ]]; then
            echo 'Release images require SHA-256 digests' >&2
            exit 1
        fi
    done
}

provider_probe() {
    local value=0
    if timeout 240 "${compose[@]}" exec -T api python scripts/staging_pilot_ops.py embedding >/dev/null 2>&1 \
        && timeout 240 "${compose[@]}" exec -T api python scripts/staging_pilot_ops.py llm >/dev/null 2>&1; then
        value=1
    fi
    publish "[{\"MetricName\":\"ProviderReady\",\"Value\":$value}]"
    [[ $value == 1 ]]
}

restore_verify() (
    set -e
    local prefix=$1 folder=$2 clone status
    [[ $prefix =~ ^postgresql/[0-9]{8}T[0-9]{6}Z$ ]]
    (cd "$folder"
        aws s3 cp "s3://$BACKUP_BUCKET/$prefix/pilot.dump" pilot.dump --only-show-errors
        aws s3 cp "s3://$BACKUP_BUCKET/$prefix/pilot.dump.sha256" pilot.dump.sha256 --only-show-errors
        # A fixed path keeps the checksum manifest from addressing operator files.
        [[ $(cat pilot.dump.sha256) =~ ^[a-f0-9]{64}[[:space:]]{2}pilot\.dump$ ]]
        sha256sum --check --status pilot.dump.sha256
    )
    clone=$(docker run -d --rm --network none \
        -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=verification "$POSTGRES_IMAGE")
    trap 'docker rm -f "$clone" >/dev/null 2>&1 || true' EXIT
    for _ in {1..45}; do
        # TCP inside the offline container confirms the final server replaced the bootstrap server.
        if docker exec "$clone" pg_isready -h 127.0.0.1 -U postgres -d verification >/dev/null; then
            break
        fi
        sleep 2
    done
    docker exec -i "$clone" pg_restore --exit-on-error --no-owner --no-privileges \
        -U postgres -d verification <"$folder/pilot.dump" >/dev/null 2>&1
    status=$(docker exec "$clone" psql -XAt -v ON_ERROR_STOP=1 -U postgres -d verification -c \
        "SELECT version_num || ':' || (SELECT extname FROM pg_extension WHERE extname='vector') FROM alembic_version WHERE to_regclass('public.pilot_feedback') IS NOT NULL AND to_regclass('public.pilot_invitations') IS NOT NULL;")
    [[ $status == '0019_customer_pilot:vector' ]]
    echo 'Downloaded backup checksum and isolated PostgreSQL restore passed'
)

backup_command() (
    set -e
    local folder prefix
    install -d -m 0700 "$runtime"
    exec 9>"$runtime/backup.lock"
    flock -n 9
    folder=$(mktemp -d /var/tmp/cg-pilot-backup.XXXXXXXX)
    trap 'rm -rf -- "$folder"' EXIT
    if [[ $1 == verify ]]; then
        restore_verify "$2" "$folder"
        exit
    fi
    prefix="postgresql/$(date -u +'%Y%m%dT%H%M%SZ')"
    "${compose[@]}" exec -T postgres pg_dump -U changeguard_owner --format=custom \
        --serializable-deferrable changeguard >"$folder/pilot.dump"
    (cd "$folder"; sha256sum pilot.dump >pilot.dump.sha256)
    for item in pilot.dump pilot.dump.sha256; do
        aws s3 cp "$folder/$item" "s3://$BACKUP_BUCKET/$prefix/$item" --only-show-errors
    done
    restore_verify "$prefix" "$folder"
    publish '[{"MetricName":"BackupVerified","Value":1}]'
    echo "Verified backup $prefix"
)

case "${1:-}" in
    secrets) load_secrets ;;
    pull)
        verify_images
        for image in "$BACKEND_IMAGE" "$FRONTEND_IMAGE" "$POSTGRES_IMAGE" "$REDIS_IMAGE" "$CADDY_IMAGE"; do
            docker pull "$image"
        done
        ;;
    up)
        verify_images
        "${compose[@]}" config --quiet
        "${compose[@]}" up --detach --no-build --pull never --wait --wait-timeout 240
        ;;
    stop)
        "${compose[@]}" stop edge beat
        "${compose[@]}" stop api worker frontend
        ;;
    maintenance)
        "${compose[@]}" stop edge beat
        ;;
    monitor)
        publish "$(python3 "$root/host_ops.py" monitor "${compose[@]}")"
        ;;
    provider) provider_probe ;;
    backup) backup_command backup ;;
    verify) backup_command verify "${2:?Provide a postgresql/<UTC timestamp> backup key}" ;;
    compose)
        shift
        exec "${compose[@]}" "$@"
        ;;
    *) echo 'Use secrets, pull, up, stop, maintenance, monitor, provider, backup, verify or compose' >&2; exit 2 ;;
esac
