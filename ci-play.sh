#!/usr/bin/env bash
# Plays the story on a real server from its console and checks what the log says.
set -e
mkdir -p run && echo eula=true > run/eula.txt
printf 'online-mode=false\nlevel-type=minecraft\\:flat\npause-when-empty-seconds=-1\n' > run/server.properties
mkfifo in
timeout 900 ./gradlew runServer --no-daemon --no-configuration-cache < in > server.log 2>&1 &
exec 3> in
say() { echo "$1" >&3; sleep "${2:-2}"; }
for i in $(seq 120); do grep -q 'Done (' server.log && break; sleep 5; done
say 'forceload add -48 -64 48 56' 5
say 'village start' 3
say 'village status'
for n in 1 2 3; do say 'time set 13000' 3; say 'village status'; say 'time set 1000' 3; done
killer=$(grep -o 'killer=[A-Za-z]*' server.log | head -1 | cut -d= -f2)
for n in Tom Martha George Rose Henry Agnes; do
  # accuse someone innocent who is still alive
  if [ "$n" != "$killer" ] && ! grep -q "$n died" server.log; then say "village accuse $n" 2; break; fi
done
say 'save-all flush' 5
say 'stop' 1
exec 3>&-
wait
# and the story must still be there after a restart
rm in && mkfifo in
timeout 600 ./gradlew runServer --no-daemon --no-configuration-cache < in > server2.log 2>&1 &
exec 3> in
for i in $(seq 120); do grep -q 'Done (' server2.log && break; sleep 5; done
say 'village status'
say "village accuse $killer" 3
say 'stop' 1
exec 3>&-
wait
grep -h 'extravillager' server.log server2.log || true
check() { grep -qE "$1" "$2" && echo "PASS $3" || { echo "FAIL $3"; exit 1; }; }
check 'story started' server.log 'story starts with six residents'
check 'night 3 falls' server.log 'three nights counted'
check 'page 3 left' server.log 'three pages left'
check ' died' server.log 'someone dies on night three'
check 'wrong accusation' server.log 'wrong accusation is punished'
check 'status day=4 night=3' server2.log 'story survives a restart'
check "solved: $killer" server2.log 'right accusation solves the case'
! grep -hE 'ReportedException|Encountered an unexpected exception|This crash report' server.log server2.log
