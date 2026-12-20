#!/system/bin/sh
mkdir /mnt/sdcard/_probe 2>/dev/null
cat /data/data/com.cy.chineseonline/databases/books.db > /mnt/sdcard/_probe/launcher_books.db
cat /data/data/com.cy.chineseonline/databases/chineseonline.db > /mnt/sdcard/_probe/launcher_chineseonline.db
cat /data/data/com.cy.chineseonline/databases/smartreader.db > /mnt/sdcard/_probe/launcher_smartreader.db
cat /data/data/com.cy.chineseonline/shared_prefs/chinese.xml > /mnt/sdcard/_probe/launcher_chinese.xml
chmod 666 /mnt/sdcard/_probe/*
ls -l /mnt/sdcard/_probe
