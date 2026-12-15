#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Abdou ChromeOS — Ultra-Light ChromeOS-Style OS (1GB RAM • Dual-Boot Ready)
# Rock-Solid Core: Linux Kernel + dbus-x11 + gvfs + XFCE Shelf + Chromium Apps
# ==============================================================================

ARCH="${1:-amd64}"
OS_NAME="Abdou-OS"
WORK_DIR="$(pwd)/abdou_build_${ARCH}"
ISO_OUT="$(pwd)/${OS_NAME}-${ARCH}.iso"

if [[ $EUID -ne 0 ]]; then
  echo "Error: Please run as root (sudo ./build-abdou-os.sh amd64)"
  exit 1
fi

echo "[1/6] Installing host build dependencies..."
apt-get update
apt-get install -y debootstrap squashfs-tools xorriso isolinux syslinux-common \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools

echo "[2/6] Bootstrapping minimal kernel base ($ARCH)..."
rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR"/{chroot,image/{live,isolinux,boot/grub}}
debootstrap --arch="$ARCH" --variant=minbase bookworm "$WORK_DIR/chroot" http://deb.debian.org/debian/

echo "[3/6] Mounting virtual filesystems..."
mount --bind /dev "$WORK_DIR/chroot/dev"
mount --bind /proc "$WORK_DIR/chroot/proc"
mount --bind /sys "$WORK_DIR/chroot/sys"
cleanup() {
  umount -lf "$WORK_DIR/chroot/dev" || true
  umount -lf "$WORK_DIR/chroot/proc" || true
  umount -lf "$WORK_DIR/chroot/sys" || true
}
trap cleanup EXIT

echo "[4/6] Installing Kernel, dbus-x11, Wi-Fi/BT, ChromeOS Shelf, Chromium & Wine..."
cat << 'CHROOT_EOF' > "$WORK_DIR/chroot/tmp/setup_chroot.sh"
#!/usr/bin/env bash
set -e
export DEBIAN_FRONTEND=noninteractive

cat << 'APT_EOF' > /etc/apt/sources.list
deb http://deb.debian.org/debian bookworm main contrib non-free non-free-firmware
deb http://deb.debian.org/debian-security bookworm-security main contrib non-free non-free-firmware
deb http://deb.debian.org/debian bookworm-updates main contrib non-free non-free-firmware
APT_EOF

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  dpkg --add-architecture i386
fi

apt-get update
if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  apt-get install -y linux-image-amd64
else
  apt-get install -y linux-image-686-pae
fi

apt-get install -y --no-install-recommends \
  live-boot sudo systemd-sysv dbus-x11 \
  network-manager network-manager-gnome blueman rfkill wireless-tools \
  firmware-linux-free firmware-iwlwifi firmware-realtek firmware-atheros locales \
  xorg xserver-xorg-video-all xserver-xorg-video-intel \
  pulseaudio pavucontrol alsa-utils \
  gvfs gvfs-backends gvfs-fuse mtp-tools udisks2 ntfs-3g dosfstools \
  xfce4 xfce4-whiskermenu-plugin xfce4-power-manager xfce4-pulseaudio-plugin xfce4-xkb-plugin \
  xfce4-notifyd lightdm lightdm-gtk-greeter \
  chromium thunar thunar-volman xfce4-terminal xfce4-screenshooter file-roller p7zip-full unzip \
  calamares calamares-settings-debian \
  vlc mousepad galculator ristretto simplescreenrecorder guvcview v4l-utils gparted fonts-noto-core \
  python3 python3-gi python3-psutil gir1.2-gtk-3.0 \
  zram-tools tlp plymouth libnotify-bin espeak-ng mpg123 python3-pip neofetch curl ca-certificates

if [[ "$(dpkg --print-architecture)" == "amd64" ]]; then
  apt-get install -y --no-install-recommends wine wine32 wine64 || apt-get install -y wine || true
else
  apt-get install -y --no-install-recommends wine || true
fi

# English, Arabic & French locales
sed -i 's/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen
sed -i 's/^# *ar_DZ.UTF-8/ar_DZ.UTF-8/' /etc/locale.gen
sed -i 's/^# *ar_EG.UTF-8/ar_EG.UTF-8/' /etc/locale.gen
sed -i 's/^# *fr_FR.UTF-8/fr_FR.UTF-8/' /etc/locale.gen
locale-gen
update-locale LANG=en_US.UTF-8

cat << 'KB_EOF' > /etc/default/keyboard
XKBMODEL="pc105"
XKBLAYOUT="us,ara,fr"
XKBVARIANT=""
XKBOPTIONS="grp:alt_shift_toggle"
KB_EOF

# Max RAM & Power optimization
echo -e "ALGO=lz4\nPERCENT=60" > /etc/default/zramswap
echo "abdou-chromeos" > /etc/hostname
echo "vm.swappiness=10" >> /etc/sysctl.conf
systemctl enable tlp || true
systemctl enable NetworkManager || true
for svc in cups avahi-daemon; do
  systemctl disable "$svc" 2>/dev/null || true
done

# 100% Abdou ChromeOS Branding
cat << 'OSREL_EOF' > /etc/os-release
PRETTY_NAME="Abdou ChromeOS 1.0"
NAME="Abdou ChromeOS"
VERSION_ID="1.0"
VERSION="1.0 (Ultra-Light)"
ID=abdouchromeos
HOME_URL="https://github.com/abdouu2300000-byte/Abdou-os-final"
OSREL_EOF
echo "Abdou ChromeOS 1.0 \n \l" > /etc/issue
echo "Welcome to Abdou ChromeOS 1.0!" > /etc/motd
mkdir -p /etc/default
echo 'GRUB_DISTRIBUTOR="Abdou ChromeOS"' >> /etc/default/grub

useradd -m -s /bin/bash -G sudo,netdev,bluetooth,plugdev,video abdou || true
echo "abdou:abdou" | chpasswd
mkdir -p /etc/sudoers.d
echo "abdou ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/abdou

mkdir -p /etc/lightdm
cat << 'LDM_EOF' > /etc/lightdm/lightdm.conf
[Seat:*]
autologin-user=abdou
autologin-user-timeout=0
user-session=xfce
LDM_EOF

cat << 'GREET_EOF' > /etc/lightdm/lightdm-gtk-greeter.conf
[greeter]
background=/usr/share/backgrounds/abdou-os.jpg
theme-name=Adwaita-dark
cursor-theme-name=Adwaita
GREET_EOF

pip3 install --break-system-packages edge-tts || true

apt-get clean
rm -rf /var/lib/apt/lists/*
CHROOT_EOF

chmod +x "$WORK_DIR/chroot/tmp/setup_chroot.sh"
chroot "$WORK_DIR/chroot" /tmp/setup_chroot.sh
rm -f "$WORK_DIR/chroot/tmp/setup_chroot.sh"

echo "[5/6] Configuring ChromeOS Shelf, Web Apps, Files & Abdou AI..."
mkdir -p "$WORK_DIR/chroot/usr/share/backgrounds" "$WORK_DIR/chroot/usr/share/abdou-os"
cp assets/abdou-wallpaper.jpg "$WORK_DIR/chroot/usr/share/backgrounds/abdou-os.jpg"
cp assets/abdou-chime.wav "$WORK_DIR/chroot/usr/share/abdou-os/chime.wav"
cp apps/abdou-ai.py "$WORK_DIR/chroot/usr/local/bin/abdou-ai"
cp apps/abdou-optimizer.py "$WORK_DIR/chroot/usr/local/bin/abdou-optimizer"
cp apps/abdou-control-center.py "$WORK_DIR/chroot/usr/local/bin/abdou-control-center"
chmod +x "$WORK_DIR/chroot/usr/local/bin/"abdou-*

# Custom Abdou ChromeOS ASCII Logo for Terminal
cat << 'LOGO_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/logo.txt"
${c1}           AAA
${c1}          AAAAA
${c1}         AAAAAAA
${c1}        AAA   AAA
${c1}       AAA     AAA
${c1}      AAAAAAAAAAAAA
${c1}     AAAAAAAAAAAAAAA
${c1}    AAA           AAA
${c1}   AAA             AAA
${c7}  Abdou ChromeOS 1.0
LOGO_EOF

# ChromeOS-Style Start Page
cat << 'HTML_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/start.html"
<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Abdou ChromeOS</title>
<style>
  body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#09090b;color:#fff;font-family:sans-serif}
  .logo{width:76px;height:76px;border-radius:50%;background:linear-gradient(135deg,#dc2626,#111);border:3px solid #ef4444;display:flex;align-items:center;justify-content:center;font-size:38px;font-weight:900;margin-bottom:14px}
  input{width:380px;padding:13px 20px;border-radius:999px;border:1px solid #dc2626;background:#18181b;color:#fff;font-size:15px;outline:none}
  .grid{display:flex;gap:12px;margin-top:22px;flex-wrap:wrap;justify-content:center;max-width:520px}
  a{padding:10px 18px;border-radius:12px;background:#18181b;border:1px solid #27272a;color:#fff;text-decoration:none;font-size:13px;font-weight:bold}
  a:hover{border-color:#dc2626;background:#dc2626}
</style></head>
<body>
  <div class="logo">A</div>
  <h2>Abdou ChromeOS</h2>
  <form action="https://www.google.com/search" method="get">
    <input type="text" name="q" placeholder="Search Google or type a URL..." autofocus />
  </form>
  <div class="grid">
    <a href="https://youtube.com">YouTube</a>
    <a href="https://mail.google.com">Gmail</a>
    <a href="https://drive.google.com">Google Drive</a>
    <a href="https://docs.google.com">Google Docs</a>
    <a href="https://translate.google.com">Translate</a>
    <a href="https://facebook.com">Facebook</a>
    <a href="https://github.com">GitHub</a>
  </div>
</body></html>
HTML_EOF

mkdir -p "$WORK_DIR/chroot/usr/share/applications"
cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-chrome.desktop"
[Desktop Entry]
Name=Chrome (Abdou Browser)
Exec=chromium --no-first-run --enable-low-end-device-mode --process-per-site file:///usr/share/abdou-os/start.html
Icon=web-browser
Type=Application
Categories=Network;WebBrowser;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-youtube.desktop"
[Desktop Entry]
Name=YouTube App
Exec=chromium --app=https://youtube.com --enable-low-end-device-mode
Icon=multimedia-video-player
Type=Application
Categories=Network;AudioVideo;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-gmail.desktop"
[Desktop Entry]
Name=Gmail App
Exec=chromium --app=https://mail.google.com --enable-low-end-device-mode
Icon=mail-unread
Type=Application
Categories=Network;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-files.desktop"
[Desktop Entry]
Name=Files (All Disks C/D/F)
Exec=thunar computer:///
Icon=system-file-manager
Type=Application
Categories=System;FileManager;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-ai.desktop"
[Desktop Entry]
Name=Abdou AI Companion
Exec=abdou-ai
Icon=system-search
Type=Application
Categories=System;Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop"
[Desktop Entry]
Name=RAM Optimizer
Exec=abdou-optimizer
Icon=utilities-system-monitor
Type=Application
Categories=System;
DESK_EOF


cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-drive.desktop"
[Desktop Entry]
Name=Google Drive
Exec=chromium --app=https://drive.google.com --enable-low-end-device-mode
Icon=folder-remote
Type=Application
Categories=Network;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-docs.desktop"
[Desktop Entry]
Name=Google Docs
Exec=chromium --app=https://docs.google.com --enable-low-end-device-mode
Icon=x-office-document
Type=Application
Categories=Office;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-keep.desktop"
[Desktop Entry]
Name=Google Keep (Notes)
Exec=chromium --app=https://keep.google.com --enable-low-end-device-mode
Icon=accessories-text-editor
Type=Application
Categories=Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-calendar.desktop"
[Desktop Entry]
Name=Google Calendar
Exec=chromium --app=https://calendar.google.com --enable-low-end-device-mode
Icon=x-office-calendar
Type=Application
Categories=Office;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-settings.desktop"
[Desktop Entry]
Name=ChromeOS Settings
Exec=abdou-control-center
Icon=preferences-system
Type=Application
Categories=Settings;System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-camera.desktop"
[Desktop Entry]
Name=Camera
Exec=guvcview
Icon=camera-web
Type=Application
Categories=AudioVideo;Video;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-wine.desktop"
[Desktop Entry]
Name=Windows App (.exe)
Exec=wine %f
MimeType=application/x-ms-dos-executable;application/vnd.microsoft.portable-executable;application/x-msi;
NoDisplay=true
Type=Application
DESK_EOF

USER_HOME="$WORK_DIR/chroot/home/abdou"
mkdir -p "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml" \
         "$USER_HOME/.config/xfce4/panel" \
         "$USER_HOME/.config/autostart" \
         "$USER_HOME/Desktop"

# Wallpaper
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-desktop" version="1.0">
  <property name="backdrop" type="empty">
    <property name="screen0" type="empty">
      <property name="monitor0" type="empty">
        <property name="workspace0" type="empty">
          <property name="last-image" type="string" value="/usr/share/backgrounds/abdou-os.jpg"/>
          <property name="image-style" type="int" value="5"/>
        </property>
      </property>
    </property>
  </property>
</channel>
XML_EOF

# Window buttons (Minimize, Maximize, Close on right)
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="button_layout" type="string" value="O|HMC"/>
    <property name="use_compositing" type="bool" value="false"/>
  </property>
</channel>
XML_EOF

# Dark theme
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0">
  <property name="Net" type="empty">
    <property name="ThemeName" type="string" value="Adwaita-dark"/>
  </property>
</channel>
XML_EOF

# Single ChromeOS-Style Bottom Shelf (Launcher + Tasklist + Lang + Wi-Fi/BT + Volume + Power + Clock + Sleep/Restart/Off)
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="configver" type="int" value="2"/>
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=8;x=0;y=0"/>
      <property name="length" type="uint" value="100"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="size" type="uint" value="44"/>
      <property name="background-style" type="uint" value="1"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="5"/>
        <value type="int" value="10"/>
        <value type="int" value="1"/>
        <value type="int" value="2"/>
        <value type="int" value="9"/>
        <value type="int" value="3"/>
        <value type="int" value="6"/>
        <value type="int" value="7"/>
        <value type="int" value="4"/>
        <value type="int" value="8"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-5" type="string" value="whiskermenu"/>
    <property name="plugin-10" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="abdou-chrome.desktop"/>
      </property>
    </property>
    <property name="plugin-1" type="string" value="tasklist"/>
    <property name="plugin-2" type="string" value="separator"><property name="expand" type="bool" value="true"/></property>
    <property name="plugin-9" type="string" value="xkb"/>
    <property name="plugin-3" type="string" value="systray"/>
    <property name="plugin-6" type="string" value="pulseaudio"/>
    <property name="plugin-7" type="string" value="power-manager-plugin"/>
    <property name="plugin-4" type="string" value="clock"><property name="digital-format" type="string" value="%H:%M  %d/%m"/></property>
    <property name="plugin-8" type="string" value="actions"/>
  </property>
</channel>
XML_EOF

cat << 'WHISK_EOF' > "$USER_HOME/.config/xfce4/panel/whiskermenu-5.rc"
button-icon=web-browser
favorites=abdou-chrome.desktop,abdou-files.desktop,abdou-ai.desktop,abdou-youtube.desktop,abdou-gmail.desktop,abdou-drive.desktop,abdou-docs.desktop,abdou-keep.desktop,abdou-calendar.desktop,abdou-camera.desktop,abdou-settings.desktop,abdou-optimizer.desktop,galculator.desktop,ristretto.desktop,xfce4-terminal.desktop
WHISK_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-init.desktop"
[Desktop Entry]
Type=Application
Name=Abdou ChromeOS Init
Exec=sh -c "xset led 3 & nm-applet & blueman-applet & sleep 2 && pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ 80% && aplay -q /usr/share/abdou-os/chime.wav"
X-GNOME-Autostart-enabled=true
AUTO_EOF

# Desktop icons for quick access
cp "$WORK_DIR/chroot/usr/share/applications/abdou-chrome.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-youtube.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-files.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-ai.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop" "$USER_HOME/Desktop/"
cat << 'CAL_EOF' > "$USER_HOME/Desktop/install-abdou-chromeos.desktop"
[Desktop Entry]
Name=Install Abdou ChromeOS to Hard Disk
Exec=sudo -E calamares
Icon=drive-harddisk
Type=Application
Categories=System;
CAL_EOF
chmod +x "$USER_HOME/Desktop/"*.desktop

cat << 'BASH_EOF' >> "$USER_HOME/.bashrc"
alias neofetch='neofetch --ascii /usr/share/abdou-os/logo.txt --ascii_colors 1 7 --disable packages'
neofetch
alias clean='sudo sh -c "sync; echo 3 > /proc/sys/vm/drop_caches" && rm -rf /tmp/* ~/.cache/thumbnails/* && echo RAM Cleaned!'
BASH_EOF

cat << 'MIME_EOF' > "$USER_HOME/.config/mimeapps.list"
[Default Applications]
application/x-ms-dos-executable=abdou-wine.desktop
application/vnd.microsoft.portable-executable=abdou-wine.desktop
application/x-msi=abdou-wine.desktop
MIME_EOF

chroot "$WORK_DIR/chroot" update-desktop-database /usr/share/applications || true
chroot "$WORK_DIR/chroot" chown -R abdou:abdou /home/abdou

echo "[6/6] Building SquashFS and Bootable ISO ($ISO_OUT)..."
cp "$WORK_DIR/chroot"/boot/vmlinuz-* "$WORK_DIR/image/live/vmlinuz"
cp "$WORK_DIR/chroot"/boot/initrd.img-* "$WORK_DIR/image/live/initrd"

umount -lf "$WORK_DIR/chroot/dev" "$WORK_DIR/chroot/proc" "$WORK_DIR/chroot/sys" || true
rm -rf "$WORK_DIR/chroot/tmp/"* "$WORK_DIR/chroot/run/"*
mkdir -p "$WORK_DIR/chroot/"{dev,proc,sys,tmp,run}
mksquashfs "$WORK_DIR/chroot" "$WORK_DIR/image/live/filesystem.squashfs" -comp xz -e boot

cat << 'GRUB_EOF' > "$WORK_DIR/image/boot/grub/grub.cfg"
set timeout=1
set default=0
menuentry "Abdou ChromeOS 1.0 (64-bit • Ultra-Light)" {
    linux /live/vmlinuz boot=live components
    initrd /live/initrd
}
GRUB_EOF

grub-mkrescue -o "$ISO_OUT" "$WORK_DIR/image"
echo "SUCCESS! Bootable ISO created at: $ISO_OUT"
