#!/system/bin/sh
for p in   com.onyx.android.production.test   com.onyx.test   com.onyx.android.onyxotaservice   com.android.exchange   com.android.music   com.android.musicfx   com.android.gallery   com.android.soundrecorder   com.android.providers.calendar   com.android.providers.drm   com.android.vpndialogs   com.android.backupconfirm   com.android.sharedstoragebackup   com.android.htmlviewer   com.android.quicksearchbox   com.google.android.location
do
  echo "disable: $p"
  pm disable "$p"
done
echo "=== disabled list ==="
pm list packages -d
