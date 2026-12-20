import json, sys
for tic in sys.argv[1:]:
    a = json.load(open(f'/home/user/work/fits/{tic}.json'))
    print(tic, 'status', a.get('status'), 'P', a.get('P'), 'eP', a.get('eP'), 'T0', a.get('T0'), 'depth', a.get('depth_ppt'), 'T14', a.get('T14_h'), 'fin', a.get('fin'), 'mode', a.get('mode'))
    print('  sec', a.get('secondary_fit'), 'sector_depth', a.get('sector_depth_ppt'))
    for e in a.get('events') or []:
        print(f"   n={e['n']} s{e['sector']} tc={e['tc']:.4f} et={e['et']*1440 if e['et'] else float('nan'):.1f}min amp={e['amp']:.2f}+-{e['eamp']:.2f} good={e['good']} edge={e['edge']}")
