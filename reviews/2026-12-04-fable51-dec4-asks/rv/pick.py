"""Map Gaia source_ids to the CDN region files of a DR4 product.
Region code: first char = HEALPix base pixel (0-9, A, B), then one base-4 digit per level."""
import csv, sys
listing = [l.split('\t') for l in open(sys.argv[1]).read().splitlines() if l.strip()]
regions = {}
for rel, size in listing:
    reg = rel.split('/')[2].split('=')[1]; regions.setdefault(reg, []).append((rel, int(size)))
def code(sid):
    p = sid >> 35; digits = []
    for _ in range(12): digits.append(p & 3); p >>= 2
    return '0123456789AB'[p] + ''.join(str(d) for d in reversed(digits))
ids = [l.strip().split(',') for l in open(sys.argv[2]) if l.strip()]
need = {}
for lab, sid in ids:
    c = code(int(sid)); reg = [r for r in regions if c.startswith(r)]
    assert len(reg) == 1, (lab, c, reg)
    need.setdefault(reg[0], []).append(lab)
tot = 0
for reg, labs in need.items():
    for rel, size in regions[reg]:
        tot += size; print('%s\t%d\t%s' % (rel, size, ' '.join(labs)))
print('total %.2f GB in %d files' % (tot / 1e9, sum(len(regions[r]) for r in need)), file=sys.stderr)
