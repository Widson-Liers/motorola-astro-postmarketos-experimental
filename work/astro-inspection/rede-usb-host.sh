set -eu
umask 077
runtime=$(mktemp -d)
trap 'rm -f "$runtime/link"; rmdir "$runtime" 2>/dev/null || true' EXIT
resolver=$(awk '/^nameserver /{print $2;exit}' /etc/resolv.conf)
passt -4 -1 -s "$runtime/link" -a 10.73.0.2 -n 24 -g 10.73.0.1 --no-map-gw --dns-forward 10.73.0.3 --dns-host "$resolver" -t none -u none
socat TCP4-LISTEN:39732,bind=127.0.0.1,reuseaddr UNIX-CONNECT:"$runtime/link"
