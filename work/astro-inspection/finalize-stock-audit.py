"""Summarize the completed read-only comparison without authorizing a relock."""
import ast
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
signed=json.loads((OUT/'signed-partition-verification.json').read_text())
oem=json.loads((OUT/'oem-firmware-comparison.json').read_text())
files=json.loads((OUT/'firmware-file-comparison.json').read_text())
critical=json.loads((OUT/'partition-comparison.json').read_text())
summary={'audit_run':(OUT/'audit-run.txt').read_text().strip(),
         'storage_readonly_confirmed':critical['readonly_confirmed'],
         'no_storage_mounts_confirmed':critical['no_storage_mounts_confirmed'],
         'android_slots':{},'firmware_slot_b':{},
         'lock_performed':False,'flash_performed':False,'erase_performed':False,
         'return_to_android':'requested; USB confirmation pending',
         'scope_limitations':['Does not certify OEM permission to relock or application integrity verdicts',
                              'Does not compare per-device calibration/provisioning or userdata',
                              'Older slot A bootloader payloads differ from newer package; not certified against an older OEM package',
                              'AVB FEC repair redundancy not independently verified; data and hash trees verified']}
for slot,item in signed['slots'].items():
    assert item['signature_valid'] and item['manufacturer_key_matches'] and item['flags']==0
    assert item['all_descriptors_verified'] and all(p['verified'] for p in item['partitions'].values())
    properties={}
    for key,value in item['properties'].items():
        decoded=ast.literal_eval(value) if value.startswith("b'") or value.startswith('b"') else value
        properties[key]=decoded.decode(errors='replace') if isinstance(decoded,bytes) else decoded
    summary['android_slots'][slot]={'signature_trusted':True,'all_six_partitions_verified':True,
        'fingerprint':properties.get('com.android.build.boot.fingerprint'),
        'patch':properties.get('com.android.build.boot.security_patch'),'rollback_index':item['rollback_index']}
for label,item in oem['partitions'].items():
    if not label.endswith('_b'):continue
    if item['matches_original']:
        summary['firmware_slot_b'][label]='original payload bytes match'
    else:
        assert label in files and files[label]['all_files_match_original']
        summary['firmware_slot_b'][label]='all firmware files match; raw filesystem metadata differs'
summary['conclusion']='Current slot B Android verified original; slot A Android is an older valid OEM-signed version. No Linux/custom boot found in verified Android boot partitions.'
(OUT/'conclusao.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
