#!/usr/bin/env bash
# 12/09 night: wait for the PRO 4500 lane on 150 (TAb/TBdec/TCdec on dancetrack0041/0094), copy its outputs and logs
# into this results dir (md5 checked), then put its lane log at lane_fill2_pro.log so that chain_fill2.sh continues.
set -u
RR=/mnt/SSD4TB/aburatani/2025_03_aburatani_sam2_dt150/results/m2_tiny_20261209_fill
R=/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/results/m2_tiny_20261209_fill
echo "$(date '+%m-%d %H:%M:%S') waiting for 150"
until ssh 150 "grep -q '^done lane' $RR/lane_fill2_pro.log"; do sleep 120; done
for C in TAb TBdec TCdec; do
  O=${C}_fill_pro4500; mkdir -p $R/$O/sam2_tiny
  scp -q "150:$RR/$O/sam2_tiny/*" $R/$O/sam2_tiny/ || { echo "scp $O failed"; exit 1; }
  L=$(cd $R/$O/sam2_tiny && md5sum * | sort -k2); Rm=$(ssh 150 "cd $RR/$O/sam2_tiny && md5sum * | sort -k2")
  [ "$L" = "$Rm" ] || { echo "md5 differ $O"; exit 1; }
  scp -q "150:$RR/log_${O}_*.txt" $R/ || { echo "scp logs $O failed"; exit 1; }
  echo "$(date '+%m-%d %H:%M:%S') $O: $(echo "$L" | wc -l) files, md5 match"
done
scp -q 150:$RR/lane_fill2_pro.log $R/pro150/lane_fill2_pro_150.log
cp $R/pro150/lane_fill2_pro_150.log $R/lane_fill2_pro.log
echo "$(date '+%m-%d %H:%M:%S') done"
