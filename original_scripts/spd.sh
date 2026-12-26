U=https://zenodo.org/api/records/18184441/files/sol_orders_202512.tar.xz/content
S=$(curl -sI -m 30 $U | tr -d '\r' | awk 'tolower($1)=="content-length:"{print $2}'); echo size $S
t0=$(date +%s.%N); for i in 0 1 2 3; do a=$((i*1500000000+100000000)); curl -s -m 60 -o /tmp/p$i -r $a-$((a+29999999)) -w "%{http_code} %{size_download} %{speed_download}\n" $U & done; wait; t1=$(date +%s.%N); echo elapsed $(echo "$t1-$t0"|bc)
curl -s -m 60 -r -4000000 $U -o /tmp/tail.bin; python3 - <<'P'
b=open('/tmp/tail.bin','rb').read();import struct
f=b[-12:];print(f[-2:],'backward size',(struct.unpack('<I',f[4:8])[0]+1)*4)
P
