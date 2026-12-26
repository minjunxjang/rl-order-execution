cd /root/code
for c in PUMP NEAR XRP WLD ZEC; do l=$(echo $c | tr A-Z a-z)
if [ -f /root/x/out/${c}_26.npz ]; then continue; fi
if [ ! -f /root/x/feat/${c}_31.npz ]; then python3 -W ignore buildx.py $c > /root/x/build_$c.log 2>&1; tail -1 /root/x/build_$c.log
python3 -W ignore validx.py $c 9,16,24 400 > /root/x/valid_$c.log 2>&1; tail -1 /root/x/valid_$c.log; fi
rm -f /root/x/z/${l}_orders_202607.tar
for w in "11 15" "16 20" "21 25" "26 30"; do for t in 1 2 3; do [ -f /root/x/out/${c}_${w%% *}.npz ] || timeout 900 python3 -W ignore rollx.py $c $w 2>&1 | tail -1; done; done
rm -f /root/x/feat/${c}_*.npz
done
echo ALLX
