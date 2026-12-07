"""Prepare and check a minimal NCM fix without changing the kernel tree/image."""
import difflib
import hashlib
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
tree = Path('/home/USER/nura/kernel-astro')
relative = 'drivers/usb/gadget/function/f_ncm.c'
original = (tree / relative).read_text()
reset_old = '\tncm->is_crc = false;\n\tncm->port.cdc_filter = DEFAULT_FILTER;'
assert original.count(reset_old) == 1
patched = original.replace(reset_old, '\tncm->is_crc = false;\n\tncm->ndp_sign = ncm->parser_opts->ndp_sign;\n\tncm->port.cdc_filter = DEFAULT_FILTER;', 1)
format_start = patched.index('\t\t| USB_CDC_SET_NTB_FORMAT:')
format_end = patched.index('\t\tvalue = 0;', format_start)
patched = patched[:format_end] + '\t\tncm->ndp_sign = ncm->parser_opts->ndp_sign |\n\t\t\t(ncm->is_crc ? NCM_NDP_HDR_CRC : 0);\n' + patched[format_end:]
out = root / 'outputs/instalacao-astro/ncm-signature-fix'
out.mkdir(parents=True, exist_ok=True)
patch = out / 'ncm-default-signature.patch'
patch.write_text(''.join(difflib.unified_diff(original.splitlines(True), patched.splitlines(True), fromfile='a/'+relative, tofile='b/'+relative)))
(out / 'f_ncm.original.c').write_text(original)
(out / 'f_ncm.patched.c').write_text(patched)
(out / 'original.sha256').write_text(hashlib.sha256(original.encode()).hexdigest()+'\n')
subprocess.run(['git', '-C', str(tree), 'apply', '--check', str(patch)], check=True)
prefix = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#define DEFAULT_FILTER 0x0f
#define NTB_DEFAULT_IN_SIZE 16384
#define NCM_NDP_HDR_CRC 0x01000000
#define le32_to_cpu(x) (x)
#define DBG(...) ((void)0)
struct opts { uint32_t ndp_sign; };
static const struct opts ndp16_opts = {0x304D434E}, ndp32_opts = {0x306D636E};
static struct { uint32_t dwNtbOutMaxSize; } ntb_parameters = {16384};
struct f_ncm { const struct opts *parser_opts; bool is_crc; uint32_t ndp_sign; int ctrl_id;
 struct { int cdc_filter, header_len, fixed_out_len, fixed_in_len; } port; };
'''
def functions(text):
    reset = re.search(r'static inline void ncm_reset_values\(.*?\n\}', text, re.S).group(0)
    start = text.index('\t\t| USB_CDC_SET_NTB_FORMAT:')
    body_start = text.index('\n\t{\n', start) + len('\n\t{\n')
    end = text.index('\t\tvalue = 0;', body_start)
    handler = 'static int select_format(struct f_ncm *ncm, int w_value) { int w_length=0, w_index=0;\n' + text[body_start:end] + '\nreturn 0; invalid: return -1; }\n'
    return reset + '\n' + handler
checks = r'''
int main(void) {
 struct f_ncm n = {0};
 n.ndp_sign=0xdeadbeef; n.is_crc=true;
 ncm_reset_values(&n);
 if(n.ndp_sign!=0x304D434E || n.is_crc) return 1;
 for(int crc=0;crc<2;crc++) for(int format=0;format<2;format++) {
  n.is_crc=crc;
  if(select_format(&n,format)) return 2;
  uint32_t expected=(format ? 0x306D636E : 0x304D434E) | (crc ? NCM_NDP_HDR_CRC : 0);
  if(n.ndp_sign!=expected) return 3;
 }
 if(select_format(&n,2)!=-1) return 4;
 return 0;
}
'''
results = []
for label, source, expected in [('original', original, 1), ('patched', patched, 0)]:
    test = out / (label+'.test.c')
    test.write_text(prefix+functions(source)+checks)
    binary = out / (label+'.test')
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', str(test), '-o', str(binary)], check=True)
    actual = subprocess.run([str(binary)]).returncode
    assert actual == expected, (label, actual)
    results.append(f'{label}: return={actual} expected={expected}')
report = '\n'.join(results) + '\nPatch applies cleanly. Kernel source tree and phone image remain unchanged.\n'
(out/'validation.txt').write_text(report)
print(report)
