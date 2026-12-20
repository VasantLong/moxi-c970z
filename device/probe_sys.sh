#!/system/bin/sh
echo "== props =="
getprop ro.bootloader
getprop ro.boot.mode
getprop ro.hardware
getprop ro.board.platform
getprop ro.build.fingerprint
getprop ro.secure
getprop ro.debuggable
echo "== mounts =="
cat /proc/mounts
echo "== cmdline =="
cat /proc/cmdline
echo "== partitions =="
cat /proc/partitions
echo "== by-name =="
ls -l /dev/block/platform
ls -l /dev/block/platform/*/by-name 2>/dev/null
ls -l /dev/block/platform/*/*/by-name 2>/dev/null
echo "== recovery/fastboot =="
ls -l /system/bin/recovery /sbin/recovery /system/bin/fastboot /system/bin/reboot 2>/dev/null
ls -l /cache/recovery 2>/dev/null
