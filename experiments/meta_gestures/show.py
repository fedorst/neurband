import json,glob,sys
for f in sorted(glob.glob('results/*.json')):
    d=json.load(open(f))
    if 'cler' not in d: continue
    print(f"{f[8:-5]:28s} CLER {d['cler']:.3f} [{d['cler_ci95'][0]:.2f},{d['cler_ci95'][1]:.2f}] miss {d['missed_frac']:.2f} wrong {d['wrong_class']:3d} false/min {d['false_per_min']:.1f} lat {d['median_latency_ms']:.0f}"
          + (f" awake g/n/all {d['awake_frac_gesture']:.2f}/{d['awake_frac_null']:.2f}/{d['awake_frac_all']:.2f} wakes/min {d['wakes_per_min']:.1f}" if 'awake_frac_all' in d else ''))
    if '-v' in sys.argv: print('   ', {k:(None if v['err'] is None else round(v['err'],2),v['missed']) for k,v in d['per_class'].items()})
