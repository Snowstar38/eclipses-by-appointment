"""Translate positional evidence into ceilings. Only the listed exceptions change a raw ceiling."""
from screen import *

# These are judgments about specific frames, documented with the measurements.
joint={x['tic']:x for x in read(here/'joint.csv')}
special={
    '70663347':('probable','Conflicting s73 leans toward the nearby rival. Two other sectors, a joint fit at 2.23 arcsec and resolved Gaia deficits support the target.'),
    '190223929':('hold','A close rival fits comparably in the joint test and better in the sole matched sector.'),
    '406115330':('hold','The close rival fits better jointly and takes most of the two-source amplitude in s94.'),
    '372441593':('hold','The 1.72 arcsec rival can carry the signal and fits equally well.'),
    '144873362':('probable','The 6.84 arcsec rival is competitive in TESS but repeated Gaia deficits support the target.'),
    '423903685':('probable','The displaced s83 image is broad. The joint center is 0.75 arcsec from the target but a close rival is unresolved.'),

    '1340608':('confirmed','G 17.52 rival unresolved. It needs more than twice its G flux even at the 3-sigma lower depth in both s89 and s99, assuming equal throughput. Colour and dilution remain uncertain.'),
    '301891357':('probable','One primary lacks a second shoulder. Three secondary images match in s1, s28 and s92.'),
    '44410350':('probable','Corrected duration. Secondary images conflict in a crowded field. The s66 secondary has both signs of extreme residuals across the image.'),
    '372102262':('probable','Long primary placed with the corrected duration. Secondary offsets reach 17 arcsec in s65.'),
    '300394159':('probable','Fresh FFI s111 and the resolved Gaia deficits support the target. Earlier images favor a neighbour, so attribution is uncertain.'),
    '453051078':('probable','Repeated Gaia deficits support the target beside a companion unresolved by TESS.'),
    '456771841':('probable','Sector 55 WCS disagrees with the direct image. Deficit and direct centroids agree to 0.2 arcsec.'),
    '417644279':('probable','Sector 58 shows opposite-sign residuals near the target. Sixteen other sectors match.'),
    '348804216':('probable','Large opposite-sign residuals in s88. New FFI s108 supports the target.'),
    '48477974':('probable','Large opposite-sign residuals in s99. New FFI s111 supports the target.'),
    '270515566':('probable','Sector 79 is displaced with strong opposite-sign residuals. Two other sectors match and no close rival fits.'),
    '377008333':('probable','Sector 64 is displaced with strong opposite-sign residuals. A nearby rival remains plausible.'),
    '143047115':('probable','Sector 63 is displaced with opposite-sign residuals. Two sectors match and the nearest expanded rival is over 50 arcsec away.'),
}

def decide(t):
    stamps,cut,usable,good,off,ta,cap,test,worst,med,closest,near=overview(t)
    notes=[]
    tier='confirmed'
    switched=t in new
    if not good or off:
        tier='hold'
    if good:
        notes.append(f"{len(good)} matched sector"+("s" if len(good)>1 else "")+f", median offset {med:.2f} arcsec.")
    elif stamps:
        notes.append("No primary image passed the placement cuts.")
    else:
        notes.append("No primary image.")
    if cut:notes.append("Edge clipping excludes "+', '.join('s'+s for s in cut)+".")
    if off:notes.append("Displaced in "+', '.join('s'+s['sector'] for s in off)+".")
    if good and tier!='hold':
        if len(good)<2:tier='probable'
        if near is not None and near<4:
            tier='probable'
            if t!='1340608':notes.append(f"Rival at {near:.2f} arcsec unresolved.")
        if worst is not None and worst<.7:
            tier='probable'
            notes.append(f"Lowest median two-source target share {worst:.2f}.")
        if not any(str(s['peak_global'])=='True' for s in good):
            tier='probable'
            notes.append("Stronger distant pixel in every matched sector.")
        if any(float(s["target_reg_offset"])>10.5 and float(s["signal_noise"])>=8 for s in usable):
            tier='probable'
            notes.append("Discordant offset above 10.5 arcsec.")
    if abs(float(targets[t]['delta_g']))>.3 or float(targets[t]['propagated_offset_mas'])>100:
        notes.append("Check cross-release Gaia match.")
        if tier=='confirmed':tier='probable'
    if t in ('191851104','26173467','111014008'):
        j=joint[t]
        assert tier=='hold' and not off
        assert all(float(j[k])<=5.25 for k in ['offset','offset_narrow','offset_wide','offset_flat'])
        assert float(j['score_target'])>max(6,float(j['outer_peak']),float(j['score_rival'] or 0)+3)
        tier='probable'
        notes.append(f"Joint-only placement from {j['sectors']} sectors, offset {j['offset']} arcsec. Individual images are inconclusive.")
    if t in special:
        tier,note=special[t]
        notes.append(note)
        if t=='1340608':
            assert len(good)==2 and not off and worst>.9 and near<4
            for s in good:
                assert (float(s['ap_depth_ppt'])-3*float(s['ap_error_ppt']))/1000*(1+1/float(closest['relative_g']))>2
        if t=='301891357':assert sum(matched(x) for x in secondfits[t])==3
    if not test:notes.append("No Gaia DR3 rival passes the expanded flux screen.")
    return dict(tic=t,host_tier=tier,host_note=' '.join(notes),gaia_dr3=ta['source_id'],g=ta['phot_g_mean_mag'],
            n_neighbours=len(oldfields[t])-1,n_capable=len(cap),n_tested=len(test),nearest_test_arcsec=near if closest else '',
            n_good_sectors=len(good),median_offset_arcsec=med,min_median_target_share=round(worst,3) if worst is not None else '',
            close_rival=closest['source_id'] if closest else '',good_sectors='|'.join(x['sector'] for x in good))

if __name__=='__main__':
    result=[decide(t) for t in targets]
    write(here/'hosts.csv',result)
    print(Counter(x['host_tier'] for x in result))
    print(Counter((verdict[x['tic']]['verdict'],x['host_tier']) for x in result))
    for x in result:
        if x['host_tier']=='hold' and verdict[x['tic']]['verdict'] in ('confirmed','probable'):
            print(x['tic'],x['host_note'])
