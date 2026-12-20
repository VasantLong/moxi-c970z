#!/system/bin/sh
echo === id ===
id
echo === status ===
cat /proc/self/status
echo === packages.list ===
ls -l /data/system/packages.list
echo === write /data test ===
touch /data/root_test_from_patch && ls -l /data/root_test_from_patch
