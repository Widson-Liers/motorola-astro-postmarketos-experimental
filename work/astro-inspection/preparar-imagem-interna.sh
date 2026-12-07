set -euo pipefail
out=$(realpath outputs/instalacao-astro)
test -s "$out/sessao-apps.tar.gz"
test -s "$out/sessao-xfce-config.tar.gz"
work=$(mktemp -d /home/USER/nura/interna-astro.XXXXXX)
root=$work/root
mkdir "$root"
tar -xzpf "$out/sessao-apps.tar.gz" -C "$root" --numeric-owner
mkdir -p "$root"/{dev,proc,sys,run,mnt,media,home,tmp} "$root/tmp/portrait-home" "$root/opt/astro"
chmod 1777 "$root/tmp"
tar -xzpf "$out/sessao-xfce-config.tar.gz" -C "$root/tmp/portrait-home" --numeric-owner
install -m755 "$out/portrait-display" "$root/opt/astro/portrait-display"
install -m644 work/astro-inspection/xfce-partes/audio-order.txt "$root/opt/astro/audio-order.txt"
for f in usr/bin/mpv usr/bin/aplay usr/lib/firefox/firefox usr/bin/galculator retomar.sh; do test -s "$root/$f"; done
img=$out/postmarketos-astro.ext4
test ! -e "$img"
truncate -s 4G "$img.part"
mkfs.ext4 -q -F -m 0 -L pmos-astro -O '^orphan_file,^metadata_csum_seed,^64bit' -d "$root" "$img.part"
e2fsck -fn "$img.part"
mv "$img.part" "$img"
(cd "$out"; sha256sum postmarketos-astro.ext4 > imagem.sha256; cat imagem.sha256)
