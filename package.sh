#!/bin/sh
# Builds firefox-haiway_<version>_amd64.deb and haiway_<version>_amd64.deb into ./build (run on the V).
# Needs: g++, rc, xres (Haiku tools of the V), pkg-config vos, and the haiway-server binary (HAIWAY_SERVER=path).
set -e
cd "$(dirname "$0")"
ver=${VERSION:-1.0.0-4}
hver=${HAIWAY_VERSION:-1.0.1+git0a623a5-2}
vos=$(dpkg-query -W -f='${Version}' vos)
mkdir -p build
[ -n "${HAIWAY_SERVER:-}" ] && [ -x "$HAIWAY_SERVER" ] || { echo "set HAIWAY_SERVER=path of haiway-server" >&2; exit 1; }

rc -o build/launcher.rsrc launcher.rdef
g++ -O2 -w $(pkg-config --cflags vos) launcher.cpp -o build/Firefox-haiway $(pkg-config --libs vos) -lbe -lroot
xres -o build/Firefox-haiway build/launcher.rsrc
strip build/Firefox-haiway 2>/dev/null || true
xres -o build/Firefox-haiway build/launcher.rsrc

# --- haiway
root=$(mktemp -d); trap 'rm -rf "$root"' EXIT; chmod 755 "$root"
mkdir -p "$root/DEBIAN" "$root/usr/lib/haiway"
install -m 755 "$HAIWAY_SERVER" "$root/usr/lib/haiway/haiway-server"
# HaiWay is X547's, under the MIT license: its notice goes with every copy
install -Dm644 haiway-LICENSE.md "$root/usr/share/doc/haiway/copyright"
cat > "$root/DEBIAN/postinst" <<'END'
#!/bin/sh
# a .deb carries no file attributes: the icon comes back from the resources
resattr -O -o /usr/lib/haiway/haiway-server /usr/lib/haiway/haiway-server 2>/dev/null || true
END
chmod 755 "$root/DEBIAN/postinst"
cat > "$root/DEBIAN/control" <<EOC
Package: haiway
Version: $hver
Architecture: amd64
Maintainer: ablyssx74 <noreply@users.noreply.github.com>
Depends: vos (>= 0.7.0+git250), vos (<< 0.8~), libwayland-server0, libegl1, libgles2, libgbm1, libpng16-16t64
Section: x11
Priority: optional
Description: HaiWay, a Wayland window server for Vitruvian
 Lets Wayland programs draw their windows on the Vitruvian desktop. Each program is started with a HaiWay of its
 own (a copy of /usr/lib/haiway/haiway-server), so it shows in the Deskbar under its own name.
EOC
dpkg-deb --root-owner-group --build "$root" "build/haiway_${hver}_amd64.deb"
rm -rf "$root"

# --- firefox-haiway
root=$(mktemp -d); trap 'rm -rf "$root"' EXIT; chmod 755 "$root"
mkdir -p "$root/DEBIAN" "$root/usr/bin" "$root/usr/share/firefox-haiway" "$root/system/apps" \
	"$root/system/data/deskbar/menu/Applications" "$root/usr/share/vos/bundle-recipes"
# vos-bundle applies this setup recipe (data, not code) after the files are in: a .deb carries no file attributes
# and the icon, signature and file types of the application come back from its resources
cat > "$root/usr/share/vos/bundle-recipes/firefox-haiway" <<'END'
# The icon, the signature and the types (web pages and links) of the Firefox-haiway application, from its resources.
resattr /system/apps/Firefox-haiway
mimeset /system/apps/Firefox-haiway
END
chmod 644 "$root/usr/share/vos/bundle-recipes/firefox-haiway"
install -m 755 firefox-haiway "$root/usr/bin/firefox-haiway"
install -Dm644 LICENSE "$root/usr/share/doc/firefox-haiway/copyright"
install -m 644 firefox.hvif "$root/usr/share/firefox-haiway/firefox.hvif"
install -m 755 build/Firefox-haiway "$root/system/apps/Firefox-haiway"
ln -s ../../../../apps/Firefox-haiway "$root/system/data/deskbar/menu/Applications/Firefox-haiway"
cat > "$root/DEBIAN/postinst" <<'END'
#!/bin/sh
resattr -O -o /system/apps/Firefox-haiway /system/apps/Firefox-haiway 2>/dev/null || true
mimeset -f /system/apps/Firefox-haiway 2>/dev/null || true
END
chmod 755 "$root/DEBIAN/postinst"
cat > "$root/DEBIAN/control" <<EOC
Package: firefox-haiway
Version: $ver
Architecture: amd64
Maintainer: ablyssx74 <noreply@users.noreply.github.com>
Depends: vos (>= 0.7.0+git250), vos (<< 0.8~), haiway, curl, xz-utils, ca-certificates, pipewire-pulse
Section: web
Priority: optional
Description: Firefox on Wayland for Vitruvian, drawn by HaiWay
 Downloads Mozilla's own Firefox the first time it is started (about 90 MB, checked against Mozilla's SHA-512)
 and runs it from the user's data folder with a HaiWay window server of its own. "firefox-haiway --update"
 fetches the newest one. Firefox itself is not part of this package.
EOC
dpkg-deb --root-owner-group --build "$root" "build/firefox-haiway_${ver}_amd64.deb"
ls -la build/*.deb
