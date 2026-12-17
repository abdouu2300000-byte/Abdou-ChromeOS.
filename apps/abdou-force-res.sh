#!/usr/bin/env bash
# Force 1280x1024 on boot (works even under nomodeset / VESA / old Intel GPUs)
OUT="$(xrandr --query 2>/dev/null | awk '/ connected/{print $1; exit}')"
[ -z "$OUT" ] && exit 0

if xrandr --query | grep -q "1280x1024"; then
  xrandr --output "$OUT" --mode 1280x1024 2>/dev/null || xrandr -s 1280x1024 2>/dev/null || true
else
  # Inject standard 1280x1024@60Hz Modeline if EDID/VESA didn't list it
  xrandr --newmode "1280x1024_60.00" 109.00 1280 1368 1496 1712 1024 1027 1034 1063 -hsync +vsync 2>/dev/null || true
  xrandr --addmode "$OUT" "1280x1024_60.00" 2>/dev/null || true
  xrandr --output "$OUT" --mode "1280x1024_60.00" 2>/dev/null || true
fi
