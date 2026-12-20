#!/system/bin/sh
dev=/dev/input/event2
sendevent $dev 3 0 700
sendevent $dev 3 1 200
sendevent $dev 3 24 400
sendevent $dev 1 320 1
sendevent $dev 1 330 1
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 250
sendevent $dev 3 24 600
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 300
sendevent $dev 3 24 600
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 350
sendevent $dev 3 24 600
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 400
sendevent $dev 3 24 600
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 450
sendevent $dev 3 24 600
sendevent $dev 0 0 0
sleep 0.2
sendevent $dev 3 1 500
sendevent $dev 3 24 400
sendevent $dev 0 0 0
sleep 0.1
sendevent $dev 3 24 0
sendevent $dev 1 330 0
sendevent $dev 1 320 0
sendevent $dev 0 0 0
