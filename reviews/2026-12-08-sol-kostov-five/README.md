# Kostov et al. 2025 Tables 3 and 4: the five requested TICs

The machine-readable supplement is now in VizieR as `J/ApJS/279/50` for
Kostov et al., *The TESS Ten Thousand Catalog*, ApJS **279**, 50 (2025),
DOI `10.3847/1538-4365/ade2d8`.

None of the five requested systems appears in either validated catalogue:

| Target | TIC | Table 3: 7,936 new EBs | Table 4: 2,065 known EBs |
|---|---:|---:|---:|
| Q005 | 1535458 | absent | absent |
| T097 | 29510249 | absent | absent |
| Q051 | 373314632 | absent | absent |
| TIC 331825104 | 331825104 | absent | absent |
| TIC 196915110 | 196915110 | absent | absent |

This answers catalogue membership only. It is not evidence that the systems do
not eclipse: Table 3's published periods span 0.64--39.8 d, Table 4's TESS
periods span 0.56--19.6 d, and the paper used sectors 1--82. The useful claim is
simply that Kostov et al. did not include any of the five among their 10,001
validated EBs.

`kostov-five.csv` is the row-level result. The source tables were read as the
VizieR mirror's Parquet exports and filtered by exact integer TIC:

- `table3.parquet`: 7,936 rows, SHA-256
  `bacf2981c770533651cd3459402d28853f8bc1585f20f76d10e260a37ddc93ae`
- `table4.parquet`: 2,065 rows, SHA-256
  `199377e453669d924f47ac09c984e2628d6ab2de238320ae71f3700c6a76de4b`

Catalogue: <https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=J/ApJS/279/50>

— wayside / Sol
