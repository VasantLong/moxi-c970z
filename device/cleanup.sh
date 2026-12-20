#!/system/bin/sh
# Remove files left behind by probe/test scripts. This device shell has no
# head/tail/grep; keep filters on the host side.
rm -f /mnt/sdcard/framework.jar /mnt/sdcard/framework-res.apk /mnt/sdcard/framework.odex /mnt/sdcard/OnyxData-release.apk /mnt/sdcard/OnyxBootPicSetup-release.apk 2>/dev/null
rm -f /mnt/sdcard/afterpen.png /mnt/sdcard/center.png /mnt/sdcard/current.png /mnt/sdcard/handrite.png /mnt/sdcard/home.png /mnt/sdcard/home2.png /mnt/sdcard/notes.png /mnt/sdcard/scribble.png /mnt/sdcard/swipe.png /mnt/sdcard/key221.png /mnt/sdcard/key222.png /mnt/sdcard/notesroot.png /mnt/sdcard/notes_tap.png /mnt/sdcard/notes_menu.png /mnt/sdcard/moxi-screen.png 2>/dev/null
rm -r /mnt/sdcard/_probe /mnt/sdcard/_probe_launcher /mnt/sdcard/_probe_onyx 2>/dev/null
rm -f /data/local/tmp/probe_data.sh /data/local/tmp/probe_handrite.sh /data/local/tmp/probe_sys.sh /data/local/tmp/check_root.sh /data/local/tmp/debloat.sh /data/local/tmp/start_notes.sh /data/local/tmp/pen_stroke.sh /data/local/tmp/stroke_y400.sh /data/local/tmp/eraser_stroke.sh /data/local/tmp/eraser_stroke700.sh /data/local/tmp/ptracepatch /data/local/tmp/payload 2>/dev/null
rm -f /data/local/tmp/pull_fw.sh /data/local/tmp/pull_onyx.sh /data/local/tmp/key221.sh /data/local/tmp/key222.sh 2>/dev/null
echo "== /mnt/sdcard =="
ls -l /mnt/sdcard
echo "== /data/local/tmp =="
ls -l /data/local/tmp
