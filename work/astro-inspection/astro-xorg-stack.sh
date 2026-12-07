#!/bin/sh
kit=/run/astro-stack
result="$kit/result"
if [ -d /run/astro-record ]; then
    result=/run/astro-record/gdb.txt
    echo 'GDB starting' >> /run/astro-record/status.txt
    sync
fi
echo '<3>astro-stack: starting Xorg under GDB' > /dev/kmsg
"$kit/lib/ld-musl-aarch64.so.1" --library-path "$kit/lib" "$kit/gdb" --data-directory="$kit/share" -nx -nh -batch \
    -iex 'set auto-load off' -iex 'set debuginfod enabled off' \
    -iex 'set debug-file-directory /run/astro-stack/debug' \
    -ex 'set startup-with-shell off' -ex 'set disable-randomization off' \
    -ex 'handle SIGPIPE nostop noprint pass' -ex 'handle SIGUSR1 nostop noprint pass' \
    -ex 'handle SIGSEGV stop print nopass' -ex run -ex 'bt 16' \
    -ex 'info symbol $pc' -ex 'info line *$pc' \
    --args /usr/libexec/Xorg "$@" > "$result" 2>&1
rc=$?
if [ -d /run/astro-record ]; then
    [ ! -f /run/astro-xorg.log ] || cp /run/astro-xorg.log /run/astro-record/xorg.txt
    echo "GDB finished ($rc)" >> /run/astro-record/status.txt
    sync
fi
grep -E 'received signal|Breakpoint [0-9]+,|^#[0-9]+|^Line |^No line|^No symbol|ptrace|not permitted|Error|error|Cannot|not found' "$result" |
    head -28 | cut -c1-360 | while IFS= read -r line; do
        echo "<3>astro-stack: $line" > /dev/kmsg
    done
echo "<3>astro-stack: GDB finished ($rc)" > /dev/kmsg
exit "$rc"
