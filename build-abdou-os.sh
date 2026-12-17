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
  openbox feh wmctrl x11-utils xfce4 xfce4-whiskermenu-plugin xfce4-power-manager xfce4-pulseaudio-plugin xfce4-xkb-plugin \
  xfce4-notifyd lightdm lightdm-gtk-greeter \
  chromium thunar thunar-volman xfce4-terminal xfce4-screenshooter xfce4-clipman scrot xdotool flatpak file-roller p7zip-full unzip \
  rsync os-prober grub-pc \
  vlc mpv ffmpeg mousepad galculator ristretto simplescreenrecorder guvcview v4l-utils gparted fonts-noto-core papirus-icon-theme arc-theme \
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
XKBLAYOUT="us,ara"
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
user-session=openbox
display-setup-script=/usr/local/bin/abdou-force-res
LDM_EOF

cat << 'GREET_EOF' > /etc/lightdm/lightdm-gtk-greeter.conf
[greeter]
background=/usr/share/backgrounds/abdou-os.jpg
theme-name=Adwaita-dark
cursor-theme-name=Adwaita
GREET_EOF

pip3 install --break-system-packages edge-tts SpeechRecognition yt-dlp || true

# Modern ChromeOS-style rounded icons (Tela-circle-blue-dark)
mkdir -p /tmp/tela_icons
if curl -sL https://github.com/vinceliuice/Tela-circle-icon-theme/archive/refs/heads/master.tar.gz | tar -xz -C /tmp/tela_icons; then
  bash /tmp/tela_icons/Tela-circle-icon-theme-master/install.sh blue || true
fi
rm -rf /tmp/tela_icons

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
cp assets/abdou-logo.png "$WORK_DIR/chroot/usr/share/abdou-os/logo.png"
cp apps/abdou-ai.py "$WORK_DIR/chroot/usr/local/bin/abdou-ai"
cp apps/abdou-optimizer.py "$WORK_DIR/chroot/usr/local/bin/abdou-optimizer"
cp apps/abdou-control-center.py "$WORK_DIR/chroot/usr/local/bin/abdou-control-center"
cp apps/abdou-quick-shade.py "$WORK_DIR/chroot/usr/local/bin/abdou-quick-shade"
cp apps/abdou-store.py "$WORK_DIR/chroot/usr/local/bin/abdou-store"
cp apps/abdou-welcome.py "$WORK_DIR/chroot/usr/local/bin/abdou-welcome"
cp apps/abdou-youtube.py "$WORK_DIR/chroot/usr/local/bin/abdou-youtube"
cp apps/abdou-notes.py "$WORK_DIR/chroot/usr/local/bin/abdou-notes"
cp apps/abdou-search.py "$WORK_DIR/chroot/usr/local/bin/abdou-search"
cp apps/abdou-clock.py "$WORK_DIR/chroot/usr/local/bin/abdou-clock"
cp apps/abdou-boot-splash.py "$WORK_DIR/chroot/usr/local/bin/abdou-boot-splash"
cp apps/abdou-installer.py "$WORK_DIR/chroot/usr/local/bin/abdou-installer"
cp apps/abdou-force-res.sh "$WORK_DIR/chroot/usr/local/bin/abdou-force-res"
cp apps/abdou-shell.py "$WORK_DIR/chroot/usr/local/bin/abdou-shell"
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

# ChromeOS-Style Start Page (Modern Material You)
cat << 'HTML_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/start.html"
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head><meta charset="UTF-8"><title>Abdou ChromeOS</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;background:radial-gradient(circle at 20% 20%,#1e293b 0%,#131417 55%,#0d0e11 100%);color:#e8eaed;font-family:system-ui,-apple-system,'Noto Sans',sans-serif}
  .logo{width:68px;height:68px;border-radius:22px;background:linear-gradient(135deg,#8ab4f8,#6366f1);display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:800;color:#131417;margin-bottom:14px;box-shadow:0 12px 30px rgba(138,180,248,0.22)}
  h2{margin:0 0 18px;font-weight:600;letter-spacing:-0.3px;color:#f8fafc}
  form{width:min(480px,90vw)}
  input{width:100%;padding:14px 22px;border-radius:999px;border:1px solid rgba(255,255,255,0.12);background:rgba(30,32,37,0.85);color:#fff;font-size:15px;outline:none;transition:border .2s,box-shadow .2s}
  input:focus{border-color:#8ab4f8;box-shadow:0 0 0 3px rgba(138,180,248,0.18)}
  .grid{display:flex;gap:10px;margin-top:24px;flex-wrap:wrap;justify-content:center;max-width:540px}
  a{padding:10px 18px;border-radius:14px;background:rgba(30,32,37,0.75);border:1px solid rgba(255,255,255,0.08);color:#e8eaed;text-decoration:none;font-size:13px;font-weight:600;transition:all .18s}
  a:hover{background:#8ab4f8;color:#131417;transform:translateY(-2px)}
</style></head>
<body>
  <div class="logo">A</div>
  <h2>Abdou ChromeOS</h2>
  <form action="https://www.google.com/search" method="get">
    <input type="text" name="q" placeholder="ابحث في غوغل أو اكتب رابط موقع..." autofocus />
  </form>
  <div class="grid">
    <a href="https://youtube.com">YouTube</a>
    <a href="https://mail.google.com">Gmail</a>
    <a href="https://drive.google.com">Drive</a>
    <a href="https://docs.google.com">Docs</a>
    <a href="https://translate.google.com">الترجمة</a>
    <a href="https://web.whatsapp.com">WhatsApp</a>
    <a href="https://github.com">GitHub</a>
  </div>
</body></html>
HTML_EOF' > "$WORK_DIR/chroot/usr/share/abdou-os/start.html"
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
Exec=chromium --no-first-run --enable-low-end-device-mode --process-per-site --disk-cache-size=52428800 --enable-features=OverlayScrollbar file:///usr/share/abdou-os/start.html
Icon=web-browser
Type=Application
Categories=Network;WebBrowser;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-youtube.desktop"
[Desktop Entry]
Name=YouTube HD Player (MPV)
Exec=abdou-youtube
Icon=mpv
Type=Application
Categories=Network;AudioVideo;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-youtube-web.desktop"
[Desktop Entry]
Name=YouTube
Exec=chromium --app=https://youtube.com --enable-low-end-device-mode
Icon=youtube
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
Name=J.A.R.V.I.S. (جارفيس)
Exec=abdou-ai
Icon=system-search
Type=Application
Categories=System;Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-optimizer.desktop"
[Desktop Entry]
Name=مدير المهام (Task Manager)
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

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-clock.desktop"
[Desktop Entry]
Name=الساعة والمؤقت (Timer)
Exec=abdou-clock
Icon=preferences-system-time
Type=Application
Categories=Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-search.desktop"
[Desktop Entry]
Name=البحث الشامل (Ctrl+Space)
Exec=abdou-search
Icon=system-search
Type=Application
Categories=Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-notes.desktop"
[Desktop Entry]
Name=Abdou Notes (الملاحظات)
Exec=abdou-notes
Icon=accessories-text-editor
Type=Application
Categories=Utility;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-store.desktop"
[Desktop Entry]
Name=Abdou Store (App Store)
Exec=abdou-store
Icon=system-software-install
Type=Application
Categories=System;
DESK_EOF

cat << 'DESK_EOF' > "$WORK_DIR/chroot/usr/share/applications/abdou-settings.desktop"
[Desktop Entry]
Name=الإعدادات (Settings)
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


mkdir -p "$WORK_DIR/chroot/etc/X11/xorg.conf.d"
cat << 'XORG_EOF' > "$WORK_DIR/chroot/etc/X11/xorg.conf.d/10-monitor.conf"
Section "Monitor"
    Identifier "Monitor0"
    HorizSync 30.0 - 83.0
    VertRefresh 56.0 - 75.0
    Modeline "1280x1024_60.00" 109.00 1280 1368 1496 1712 1024 1027 1034 1063 -hsync +vsync
    Option "PreferredMode" "1280x1024_60.00"
EndSection

Section "Screen"
    Identifier "Default Screen"
    Monitor "Monitor0"
    DefaultDepth 24
    SubSection "Display"
        Depth 24
        Modes "1280x1024_60.00" "1280x1024" "1024x768"
    EndSubSection
EndSection
XORG_EOF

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
  <property name="desktop-icons" type="empty">
    <property name="icon-size" type="uint" value="44"/>
    <property name="file-icons" type="empty">
      <property name="show-home" type="bool" value="false"/>
      <property name="show-filesystem" type="bool" value="false"/>
      <property name="show-removable" type="bool" value="true"/>
      <property name="show-trash" type="bool" value="true"/>
    </property>
  </property>
</channel>
XML_EOF

# Window buttons (Minimize, Maximize, Close on right)
cat << 'XML_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="theme" type="string" value="Arc-Dark"/>
    <property name="button_layout" type="string" value="O|HMC"/>
    <property name="use_compositing" type="bool" value="false"/>
  </property>
</channel>
XML_EOF

ICON_THEME="Papirus-Dark"
if [[ -d "$WORK_DIR/chroot/usr/share/icons/Tela-circle-blue-dark" ]]; then
  ICON_THEME="Tela-circle-blue-dark"
fi

# Dark theme + Modern rounded icons
cat << XML_EOF > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0">
  <property name="Net" type="empty">
    <property name="ThemeName" type="string" value="Arc-Dark"/>
    <property name="IconThemeName" type="string" value="${ICON_THEME}"/>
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
        <value type="int" value="11"/>
        <value type="int" value="10"/>
        <value type="int" value="12"/>
        <value type="int" value="13"/>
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
    <property name="plugin-11" type="string" value="separator"><property name="expand" type="bool" value="true"/><property name="style" type="uint" value="0"/></property>
    <property name="plugin-12" type="string" value="launcher"><property name="items" type="array"><value type="string" value="abdou-files.desktop"/></property></property>
    <property name="plugin-13" type="string" value="launcher"><property name="items" type="array"><value type="string" value="abdou-ai.desktop"/></property></property>
    <property name="plugin-1" type="string" value="tasklist">
      <property name="flat-buttons" type="bool" value="true"/>
      <property name="show-handle" type="bool" value="false"/>
      <property name="grouping" type="uint" value="1"/>
      <property name="middle-click" type="uint" value="1"/>
    </property>
    <property name="plugin-2" type="string" value="separator"><property name="expand" type="bool" value="true"/><property name="style" type="uint" value="0"/></property>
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
view-mode=1
launcher-icon-size=3
category-icon-size=2
hover-switch-category=true
position-search-alternate=true
position-commands-alternate=true
show-command-lockscreen=false
show-command-switchuser=false
show-command-logout=false
show-command-restart=true
show-command-shutdown=true
show-command-suspend=true
favorites=abdou-chrome.desktop,abdou-files.desktop,abdou-ai.desktop,abdou-store.desktop,abdou-notes.desktop,abdou-search.desktop,abdou-clock.desktop,abdou-youtube-web.desktop,abdou-youtube.desktop,abdou-gmail.desktop,abdou-drive.desktop,abdou-docs.desktop,abdou-keep.desktop,abdou-calendar.desktop,abdou-camera.desktop,abdou-settings.desktop,galculator.desktop,ristretto.desktop,vlc.desktop
WHISK_EOF

cat << 'VOL_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/thunar-volman.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="thunar-volman" version="1.0">
  <property name="automount-drives" type="empty"><property name="enabled" type="bool" value="true"/></property>
  <property name="automount-media" type="empty"><property name="enabled" type="bool" value="true"/></property>
  <property name="autobrowse" type="empty"><property name="enabled" type="bool" value="true"/></property>
</channel>
VOL_EOF

cat << 'XSRC_EOF' > "$USER_HOME/.xsessionrc"
[ -f "$HOME/.xprofile" ] && . "$HOME/.xprofile"
XSRC_EOF

cat << 'SPLASH_EOF' > "$USER_HOME/.config/autostart/abdou-boot-splash.desktop"
[Desktop Entry]
Type=Application
Name=Abdou Boot Splash
Exec=abdou-boot-splash
X-GNOME-Autostart-enabled=true
SPLASH_EOF

cat << 'AUTO_EOF' > "$USER_HOME/.config/autostart/abdou-init.desktop"
[Desktop Entry]
Type=Application
Name=Abdou ChromeOS Init
Exec=sh -c "/usr/local/bin/abdou-force-res & xset led 3 & nm-applet & blueman-applet & xfce4-clipman & sleep 2 && pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ 80% && aplay -q /usr/share/abdou-os/chime.wav"
X-GNOME-Autostart-enabled=true
AUTO_EOF

# Bind Windows key (Super_L) to open Start Menu just like Windows/ChromeOS
cat << 'KEY_EOF' > "$USER_HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-keyboard-shortcuts" version="1.0">
  <property name="commands" type="empty">
    <property name="custom" type="empty">
      <property name="Super_L" type="string" value="xfce4-popup-whiskermenu"/>
      <property name="&lt;Primary&gt;space" type="string" value="abdou-search"/>
      <property name="&lt;Primary&gt;&lt;Alt&gt;j" type="string" value="abdou-ai"/>
      <property name="Print" type="string" value="xfce4-screenshooter -r"/>
      <property name="&lt;Primary&gt;&lt;Shift&gt;Escape" type="string" value="abdou-optimizer"/>
      <property name="&lt;Alt&gt;F4" type="string" value="xkill"/>
    </property>
  </property>
</channel>
KEY_EOF

# Hide technical Linux clutter from Start Menu to keep it simple like Windows/ChromeOS
for app in xterm uxterm xfce4-about xfce4-appfinder thunar-settings thunar-bulk-rename xfce-display-settings xfce-ui-settings xfce-keyboard-settings xfce-mouse-settings xfce4-power-manager-settings xfce4-settings-editor xfce-settings-manager xfce-wm-settings xfce-wmtweaks-settings xfce-workspaces-settings xfce4-notifyd-config xfce4-accessibility-settings xfce-backdrop-settings xfce4-mime-settings; do
  f="$WORK_DIR/chroot/usr/share/applications/${app}.desktop"
  if [[ -f "$f" ]]; then
    grep -q "^NoDisplay=" "$f" && sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$f" || echo "NoDisplay=true" >> "$f"
  fi
done

cat << 'WEL_EOF' > "$USER_HOME/.config/autostart/abdou-welcome.desktop"
[Desktop Entry]
Type=Application
Name=Abdou Welcome
Exec=sh -c "sleep 3 && abdou-welcome"
X-GNOME-Autostart-enabled=true
WEL_EOF

cat << 'SHADE_EOF' > "$USER_HOME/.config/autostart/abdou-quick-shade.desktop"
[Desktop Entry]
Type=Application
Name=Abdou Phone Quick Shade
Exec=sh -c "sleep 2 && abdou-quick-shade"
X-GNOME-Autostart-enabled=true
SHADE_EOF

# Desktop icons for quick access
cp "$WORK_DIR/chroot/usr/share/applications/abdou-chrome.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-youtube.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-youtube-web.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-files.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-ai.desktop" "$USER_HOME/Desktop/"
cp "$WORK_DIR/chroot/usr/share/applications/abdou-store.desktop" "$USER_HOME/Desktop/"
cat << 'CAL_EOF' > "$USER_HOME/Desktop/install-abdou-chromeos.desktop"
[Desktop Entry]
Name=تثبيت Abdou ChromeOS (المثبّت الخاص)
Exec=sudo -E abdou-installer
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

mkdir -p "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou-logo"
cp assets/abdou-logo.png "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou-logo/logo.png"
cat << 'PLY_EOF' > "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou-logo/abdou-logo.plymouth"
[Plymouth Theme]
Name=Abdou ChromeOS Logo
Description=Abdou ChromeOS Boot Logo
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/abdou-logo
ScriptFile=/usr/share/plymouth/themes/abdou-logo/abdou-logo.script
PLY_EOF

cat << 'PLYS_EOF' > "$WORK_DIR/chroot/usr/share/plymouth/themes/abdou-logo/abdou-logo.script"
Window.SetBackgroundTopColor(0.074, 0.078, 0.090);
Window.SetBackgroundBottomColor(0.074, 0.078, 0.090);
logo.image = Image("logo.png");
logo.sprite = Sprite(logo.image);
logo.sprite.SetX(Window.GetWidth() / 2 - logo.image.GetWidth() / 2);
logo.sprite.SetY(Window.GetHeight() / 2 - logo.image.GetHeight() / 2);
PLYS_EOF
chroot "$WORK_DIR/chroot" plymouth-set-default-theme -R abdou-logo || true

chroot "$WORK_DIR/chroot" update-desktop-database /usr/share/applications || true

# Custom Abdou ChromeOS Shell (Openbox engine + abdou-shell + Quick Shade)
mkdir -p "$USER_HOME/.config/openbox" "$USER_HOME/.themes/AbdouModern/openbox-3" "$USER_HOME/.config/gtk-3.0"
cat << 'OB_AUTO' > "$USER_HOME/.config/openbox/autostart"
xsetroot -solid "#131417" &
/usr/local/bin/abdou-force-res &
setxkbmap -layout us,ara -option grp:alt_shift_toggle &
feh --bg-fill /usr/share/backgrounds/abdou-os.jpg &
abdou-boot-splash >/tmp/abdou-splash.log 2>&1 &
nm-applet &
blueman-applet &
xfce4-clipman &
(sleep 1 && /usr/local/bin/abdou-shell >/tmp/abdou-shell.log 2>&1) &
(sleep 2 && /usr/local/bin/abdou-quick-shade >/tmp/abdou-shade.log 2>&1) &
(sleep 3 && /usr/local/bin/abdou-welcome >/tmp/abdou-welcome.log 2>&1) &
(sleep 2 && pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ 80% && aplay -q /usr/share/abdou-os/chime.wav) &
OB_AUTO
chmod +x "$USER_HOME/.config/openbox/autostart"

cat << 'OB_THEME' > "$USER_HOME/.themes/AbdouModern/openbox-3/themerc"
window.active.title.bg: flat solid
window.active.title.bg.color: #131417
window.active.label.text.color: #e8eaed
window.active.button.unpressed.image.color: #a8c7fa
window.active.button.hover.bg: flat solid
window.active.button.hover.bg.color: #2d3139
window.active.border.color: #353942
window.inactive.title.bg: flat solid
window.inactive.title.bg.color: #181a1f
window.inactive.label.text.color: #9aa0a6
window.inactive.button.unpressed.image.color: #6b7280
window.inactive.border.color: #22252b
border.width: 1
padding.width: 8
padding.height: 5
window.handle.width: 0
window.client.padding.width: 0
OB_THEME

cat << 'OB_RC' > "$USER_HOME/.config/openbox/rc.xml"
<?xml version="1.0" encoding="UTF-8"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <theme>
    <name>AbdouModern</name>
    <titleLayout>NLIMC</titleLayout>
  </theme>
  <mouse>
    <context name="Root">
      <mousebind button="Right" action="Press"><action name="ShowMenu"><menu>root-menu</menu></action></mousebind>
    </context>
  </mouse>
  <keyboard>
    <keybind key="C-space"><action name="Execute"><command>abdou-search</command></action></keybind>
    <keybind key="C-S-Escape"><action name="Execute"><command>abdou-optimizer</command></action></keybind>
    <keybind key="C-A-j"><action name="Execute"><command>abdou-ai</command></action></keybind>
    <keybind key="W-e"><action name="Execute"><command>thunar computer:///</command></action></keybind>
    <keybind key="W-i"><action name="Execute"><command>abdou-control-center</command></action></keybind>
    <keybind key="W-d"><action name="ToggleShowDesktop"/></keybind>
    <keybind key="W-Left">
      <action name="UnmaximizeFull"/>
      <action name="MoveResizeTo"><x>0</x><y>0</y><width>50%</width><height>94%</height></action>
    </keybind>
    <keybind key="W-Right">
      <action name="UnmaximizeFull"/>
      <action name="MoveResizeTo"><x>-0</x><y>0</y><width>50%</width><height>94%</height></action>
    </keybind>
    <keybind key="W-Up"><action name="MaximizeFull"/></keybind>
    <keybind key="W-Down"><action name="Iconify"/></keybind>
    <keybind key="Print"><action name="Execute"><command>xfce4-screenshooter -r</command></action></keybind>
    <keybind key="A-F4"><action name="Close"/></keybind>
    <keybind key="A-Tab"><action name="NextWindow"/></keybind>
  </keyboard>
</openbox_config>
OB_RC

# 2. Custom Desktop Right-Click Menu (Openbox root-menu)
cat << 'OB_MENU' > "$USER_HOME/.config/openbox/menu.xml"
<?xml version="1.0" encoding="UTF-8"?>
<openbox_menu xmlns="http://openbox.org/3.4/menu">
  <menu id="root-menu" label="Abdou ChromeOS">
    <item label="🌐 Chrome (المتصفح)"><action name="Execute"><command>chromium --no-first-run --enable-low-end-device-mode file:///usr/share/abdou-os/start.html</command></action></item>
    <item label="📁 الملفات (C:/D:/F:)"><action name="Execute"><command>thunar computer:///</command></action></item>
    <item label="🛒 متجر Abdou Store"><action name="Execute"><command>abdou-store</command></action></item>
    <item label="⚡ J.A.R.V.I.S. (جارفيس)"><action name="Execute"><command>abdou-ai</command></action></item>
    <item label="▶ YouTube HD Player"><action name="Execute"><command>abdou-youtube</command></action></item>
    <separator/>
    <item label="📝 الملاحظات السريعة"><action name="Execute"><command>abdou-notes</command></action></item>
    <item label="⏱ الساعة والمؤقت"><action name="Execute"><command>abdou-clock</command></action></item>
    <item label="📷 لقطة شاشة"><action name="Execute"><command>xfce4-screenshooter -r</command></action></item>
    <item label="📊 مدير المهام"><action name="Execute"><command>abdou-optimizer</command></action></item>
    <item label="⚙ الإعدادات"><action name="Execute"><command>abdou-control-center</command></action></item>
    <item label="⌨ الطرفية (Terminal)"><action name="Execute"><command>xfce4-terminal</command></action></item>
    <separator/>
    <item label="💤 سكون"><action name="Execute"><command>systemctl suspend</command></action></item>
    <item label="🔄 إعادة التشغيل"><action name="Execute"><command>systemctl reboot</command></action></item>
    <item label="⏻ إيقاف التشغيل"><action name="Execute"><command>systemctl poweroff</command></action></item>
  </menu>
</openbox_menu>
OB_MENU

cat << 'GTK_INI' > "$USER_HOME/.config/gtk-3.0/settings.ini"
[Settings]
gtk-theme-name=Arc-Dark
gtk-icon-theme-name=Tela-circle-blue-dark
gtk-application-prefer-dark-theme=1
GTK_INI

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
