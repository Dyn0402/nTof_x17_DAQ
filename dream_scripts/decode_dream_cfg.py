#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Decode every DREAM front-end setting from a DAQ .cfg (CosmicTb_*.cfg, Tcm_*.cfg, ...).

    python decode_dream_cfg.py <file.cfg> [<file.cfg> ...] [--json]
    python decode_dream_cfg.py --sweep <dir-or-cfg> ...    # distinct settings across many cfgs

The DAQ archives the cfg it ran with next to the raw data, e.g. on EOS
    cosmic_bench/june_tests/Run/<run>/<subrun>/raw_daq_data/CosmicTb_MX17.cfg
so this is a read-back of what was loaded, not of what a template says.

Cfg semantics applied here
--------------------------
* Lines are applied in file order; "*" is a wildcard and a later line overrides an earlier one
  (so "Feu * Dream * 1 ..." followed by "Feu 1 Dream * 1 ..." gives FEU 1 its own value).
* Only FEUs on an uncommented "Sys Topo Feu N" line are reported (role Trg / Dat / Msk per Dream).
* "Feu f Dream d R w0 w1 w2 w3": the DREAM register R, written as 16-bit words MOST-significant
  first and left-justified, so a 32-bit register is (w0 << 16) | w1, a 64-bit one uses all four
  and a 16-bit one is w0.

Word order — settled 2026-10-12 (MX17_Geant design/DREAM_SETTINGS.md)
---------------------------------------------------------------------
Register 1 is "0x081F 0xD023". Read high word first (0x081FD023) every field is coherent:
negative polarity (electrons on strips) with its matching VICM 1.35 V, CSA in the path (external
input "none"), discriminator 17.5 %, ThDAC -127, 180 ns peaking, 5 us CSA. Read low word first
(0xD023081F) the CSA would be BYPASSED (external input = SK filter), polarity positive against a
negative-input VICM, HIT disabled, and the trigger-FEU override "0x881F 0xD043" would no longer
change the peaking time even though that is the nibble the cfg comments and the commented-out
variants (0xD043 / 0xD063) edit. The low-word-first reading is not a working front end.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dream_register_reader import decode_register1  # noqa: E402

REG_BITS = {1: 32, 2: 32, 3: 32, 4: 32, 6: 64, 7: 64, 8: 32, 9: 32, 12: 16}
INPUT_RANGE_FC = (50.0, 100.0, 200.0, 600.0)   # DREAM gain code 0..3 (cfg comments: 0x5555 100 fC,
OUTPUT_SWING_V = 2.0                            # 0xAAAA 200 fC, 0xFFFF 600 fC)
BASE_CLOCK_NS = 10.0                            # 100 MHz; WrClk_Div 6 -> 60 ns samples

DREAM_PAT = re.compile(r'^Feu\s+(\*|\d+)\s+Dream\s+(\*|\d+)\s+(\d+)\s+((?:0x[0-9A-Fa-f]+\s*){1,4})')
FEU_KEY_PAT = re.compile(r'^Feu\s+(\*|\d+)\s+(\S+)\s+(.*)$')
TOPO_PAT = re.compile(r'^Sys\s+Topo\s+Feu\s+(\d+)\s+Dream\s+(.*)$')


def strip_comment(line):
    return line.split('#', 1)[0].rstrip()


def parse(path):
    topo, dream_lines, feu_keys, sys_keys = {}, [], [], {}
    with open(path, errors='replace') as f:
        for raw in f:
            line = strip_comment(raw).strip()
            if not line:
                continue
            m = TOPO_PAT.match(line)
            if m:
                roles = re.findall(r'(\d+)\s+(Trg|Dat|Msk)', m.group(2))
                topo[int(m.group(1))] = {int(d): r for d, r in roles}
                continue
            m = DREAM_PAT.match(line)
            if m:
                words = [int(w, 16) for w in m.group(4).split()]
                dream_lines.append((m.group(1), m.group(2), int(m.group(3)), words))
                continue
            if line.startswith('Sys '):
                toks = line.split()
                sys_keys[' '.join(toks[1:-1])] = toks[-1]
                continue
            m = FEU_KEY_PAT.match(line)
            if m and m.group(2) not in ('Dream',):
                feu_keys.append((m.group(1), m.group(2), m.group(3).strip()))
    return topo, dream_lines, feu_keys, sys_keys


def reg_value(reg, words):
    nwords = REG_BITS.get(reg, 64) // 16
    v = 0
    for w in (words + [0, 0, 0, 0])[:nwords]:
        v = (v << 16) | (w & 0xFFFF)
    return v


def resolve(topo, dream_lines, feu_keys):
    out = {}
    for feu in sorted(topo):
        keys = {}
        for f, k, v in feu_keys:
            if f in ('*', str(feu)):
                keys[k] = v
        dreams = {}
        for d in range(8):
            regs = {}
            for f, dd, reg, words in dream_lines:
                if f in ('*', str(feu)) and dd in ('*', str(d)):
                    regs[reg] = words
            dreams[d] = regs
        out[feu] = {'roles': topo[feu], 'keys': keys, 'dreams': dreams}
    return out


def decode_dream(regs):
    d = {}
    if 1 in regs:
        v = reg_value(1, regs[1])
        d['reg1'] = f'0x{v:08X}'
        d.update(decode_register1(v))
    if 6 in regs and 7 in regs:
        codes = []
        for r in (6, 7):
            v = reg_value(r, regs[r])
            codes += [(v >> (2 * i)) & 0x3 for i in range(32)]
        hist = Counter(codes)
        d['gain_codes'] = dict(sorted(hist.items()))
        if len(hist) == 1:
            c = codes[0]
            d['input_range_fC'] = INPUT_RANGE_FC[c]
            d['gain_mV_per_fC'] = OUTPUT_SWING_V * 1e3 / INPUT_RANGE_FC[c]
    for r in (8, 9):
        if r in regs:
            d[f'discr_mask_reg{r}'] = f'0x{reg_value(r, regs[r]):08X}'
    if 2 in regs:
        d['reg2'] = f'0x{reg_value(2, regs[2]):08X}'
    for r in (3, 4):
        if r in regs:
            d[f'pulser_reg{r}'] = f'0x{reg_value(r, regs[r]):08X}'
    if 12 in regs:
        d['latency_samples'] = reg_value(12, regs[12])
    return d


def summarize(path):
    topo, dream_lines, feu_keys, sys_keys = parse(path)
    feus = resolve(topo, dream_lines, feu_keys)
    report = {'cfg': path, 'sys': sys_keys, 'feus': {}}
    for feu, info in feus.items():
        k = info['keys']
        # "Feu * DrmClk WrClk_Div 6.0" shares the key DrmClk across sub-keys; collect them per sub-key.
        clk = {}
        for f, kk, v in feu_keys:
            if kk == 'DrmClk' and f in ('*', str(feu)):
                sub, val = v.split()[:2]
                clk[sub] = float(val)
        decoded = {d: decode_dream(r) for d, r in info['dreams'].items()
                   if info['roles'].get(d, 'Msk') != 'Msk'}
        uniq = {json.dumps(v, sort_keys=True) for v in decoded.values()}
        entry = {
            'roles': info['roles'],
            'samples': int(k.get('Main_Conf_Samples', sys_keys.get('NbOfSamples', 0))),
            'clock': clk,
            'sample_period_ns': clk.get('WrClk_Div', 0) * BASE_CLOCK_NS or None,
            'zero_suppress': k.get('Feu_RunCtrl_ZS'), 'sparse': k.get('Main_Conf_SparseRd'),
            'feu_pulser_enable': k.get('Feu_Pulser_Enable'),
            'dreams_identical': len(uniq) == 1,
            'dream': (next(iter(decoded.values())) if len(uniq) == 1 else decoded),
        }
        if entry['sample_period_ns'] and isinstance(entry['dream'], dict) and 'latency_samples' in entry['dream']:
            entry['dream']['latency_ns'] = entry['dream']['latency_samples'] * entry['sample_period_ns']
        report['feus'][feu] = entry
    return report


def print_report(rep):
    s = rep['sys']
    print(f"\n### {rep['cfg']}")
    print(f"Sys: NbOfSamples {s.get('NbOfSamples')}  Trig {s.get('DaqRun Trig')}  Mode {s.get('DaqRun Mode')}")
    for feu, e in rep['feus'].items():
        roles = ''.join(r[0] for _, r in sorted(e['roles'].items()))
        print(f"\nFEU {feu}  roles[d0..7]={roles}  samples={e['samples']}  "
              f"T_sample={e['sample_period_ns']} ns  clk={e['clock']}  ZS={e['zero_suppress']}  "
              f"pulser={e['feu_pulser_enable']}  dreams identical={e['dreams_identical']}")
        d = e['dream']
        if e['dreams_identical']:
            for k, v in d.items():
                print(f"    {k:28s} {v}")
        else:
            for dd, v in d.items():
                print(f"  Dream {dd}: {v}")


SWEEP_FIELDS = ('Peaking_time_ns', 'Integration_time_constant', 'Polarity', 'External_input',
                'input_range_fC', 'latency_samples')


def sweep(paths):
    """Count distinct per-FEU front-end settings over many cfgs (data FEUs and trigger FEUs apart)."""
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                files += [os.path.join(root, n) for n in names if '.cfg' in n]
        else:
            files.append(p)
    groups = {}
    for path in sorted(files):
        try:
            rep = summarize(path)
        except Exception as exc:  # a malformed/partial cfg should not stop the sweep
            print(f'# skipped {path}: {exc}', file=sys.stderr)
            continue
        for feu, e in rep['feus'].items():
            role = 'Trg' if 'Trg' in e['roles'].values() else 'Dat'
            dreams = [e['dream']] if e['dreams_identical'] else list(e['dream'].values())
            for d in dreams:
                key = (role, e['samples'], e['sample_period_ns']) + tuple(d.get(k) for k in SWEEP_FIELDS)
                g = groups.setdefault(key, {'n': 0, 'feus': set(), 'example': path})
                g['n'] += 1
                g['feus'].add(feu)
    print(f'{len(files)} cfg files')
    print('role nsmp T[ns] | ' + ' | '.join(SWEEP_FIELDS) + ' | n(FEU-cfg) | FEUs | example')
    for key, g in sorted(groups.items(), key=lambda kv: -kv[1]['n']):
        print(' | '.join(str(k) for k in key), '|', g['n'], '|', sorted(g['feus']), '|', g['example'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cfg', nargs='+')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--sweep', action='store_true')
    a = ap.parse_args()
    if a.sweep:
        sweep(a.cfg)
        return
    reps = [summarize(p) for p in a.cfg]
    if a.json:
        print(json.dumps(reps, indent=1, ensure_ascii=False))
    else:
        for r in reps:
            print_report(r)


if __name__ == '__main__':
    main()
