# Firefox-haiway

Firefox on Wayland for [Vitruvian (V\OS)](https://github.com/VitruvianOS/Vitruvian), drawn by HaiWay, Vitruvian's
Wayland window server. Packages for the new, stateless V\OS 0.7 (installed as bundles with `vos-bundle`).

Two packages:

- **`haiway`**: the HaiWay window server (`/usr/lib/haiway/haiway-server`). Each program gets a copy of its own, so it
  shows in the Deskbar and dock under its own name. Built from
  [`dlls/winewayland.drv/haiku/wayland-server`](https://github.com/ablyssx74/wine/tree/vitruvian/dlls/winewayland.drv/haiku/wayland-server)
  of the `vitruvian` branch of ablyssx74/wine.
- **`firefox-haiway`**: the `firefox-haiway` command and a **Firefox-haiway** application (it can be the preferred
  application for web pages in FileTypes).

Firefox itself is not in the package. The first time it starts, `firefox-haiway` downloads Mozilla's own Firefox
(about 90 MB), checks it against Mozilla's published SHA-512 and unpacks it into the user's data folder
(`~/config/data/firefox-haiway` on V\OS), and runs it from there. A window says so while it downloads; it closes by
itself, and its **Cancel** button stops the download. If the download fails (no network, say), a window says why and
offers **Try again**.

## Install

With [Ablyss Package Manager](https://github.com/ablyssx74/Ablyss_Package_Manager) (0.2.11 and newer list it), or by hand
from the release:

```sh
sudo vos-bundle install haiway_*.deb
sudo vos-bundle install firefox-haiway_*.deb
```

## Use

```
firefox-haiway [address or file ...]   open a page (in the Firefox that is open already, if there is one)
firefox-haiway --update                download the newest Firefox
firefox-haiway --version               which Firefox is installed
```

Environment: `FIREFOX_HAIWAY_LANG` (Firefox's language for the download, default `en-US`), `FIREFOX_HAIWAY_DIR`
(where Firefox is kept), `HAIWAY_SERVER` (another haiway-server, to try a build). Delete the data folder to remove the
downloaded Firefox.

Defaults it sets: the desktop draws the window frame (`MOZ_GTK_TITLEBAR_DECORATION=system`) and smooth scrolling is
off (`general.smoothScroll`; change it in Firefox's settings). It starts Firefox with `GDK_BACKEND=wayland`.

## Build

On a V\OS with the development files (`vos-dev`): put the built `haiway-server` somewhere and run

```sh
HAIWAY_SERVER=/path/to/haiway-server sh package.sh
```

which writes both `.deb` files to `build/`.

## Notes

- The Firefox-haiway application gets its icon and file types from a setup recipe that `vos-bundle` applies after the
  files are in (`/usr/share/vos/bundle-recipes/firefox-haiway`, part of the package).
- Not tried on Haiku.

## License

The launcher, the script and the packaging are under the MIT license ([LICENSE](LICENSE)). HaiWay is
[X547's wayland-server](https://github.com/X547/wayland-server), also MIT ([haiway-LICENSE.md](haiway-LICENSE.md)).
Firefox is not part of the package; its name and logo are Mozilla's trademarks.
