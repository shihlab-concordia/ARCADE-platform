# Amplicon sequencing of the knockout panel

Raw sequencing data underlying Supplementary Figure 9 of the ARCADE manuscript: genotyping of
two representative conditions from the 24-condition arrayed knockout, confirming that the
intended locus was cut.

Files are exactly as returned by each sequencing provider. Nothing has been renamed, trimmed or
re-processed; the provider's own sample identifiers are kept so that each file can be traced back
to its submission.

## Sanger (`sanger/`)

IRIC Genomics Core, request S60033, 9 December 2026. Amplicon `LAG3-A`, 527 bp, sequenced from
the forward amplification primer.

| File | Sample | Condition |
|---|---|---|
| `L17_L.ab1`, `L17_L.seq` | L17 | unedited control |
| `L9_L.ab1`, `L9_L.seq` | L9 | *LAG3* single knockout |

These are the two traces shown in Supplementary Figure 9a. 56 % of alleles in L9 carry an
insertion or deletion at the Cas9 cut site, measured by decomposition of the chromatogram against
the matched unedited control.

## Nanopore amplicon sequencing (`nanopore/`)

Plasmidsaurus Premium PCR, order GG9K8G, 10 December 2026. For each sample: the per-base table
(`.tsv`), the assembled consensus (`.fasta`) and the coverage plot (`.png`).

| File prefix | Sample | Condition | Amplicon |
|---|---|---|---|
| `GG9K8G_1_assembly-2_L9` | L9 | *LAG3* single knockout | `LAG3-A`, 517 bp assembled |
| `GG9K8G_1_assembly-1_L9` | L9 | *LAG3* single knockout — see note | 318 bp assembled |
| `GG9K8G_4_P12` | P12 | PD-1 single knockout | `PDCD1`, 644 bp |

Indel percentages are computed from the per-base table as
`(deletions at the cut + insertions either side) / depth`, minus a per-sample background taken as
the median of positions more than 40 bp from any cut site.

**Note on the two L9 assemblies.** Sample L9 returned two assemblies. The 517 bp one
(`assembly-2`) is the amplicon. The 318 bp one (`assembly-1`) is a hairpin chimera, not a second
allele: its first 40 bases are the reverse complement of its last 40, and both halves map to the
same 155 bp at the reverse-primer end of the amplicon. It is included for completeness because it
is part of the raw return, but it should not be read as an allele.

**Note on `.ab1` files from Plasmidsaurus.** The provider also ships `.ab1` files for nanopore
samples. Those are generated from the assembled consensus rather than measured, so they show
clean single peaks through the cut site even in an edited sample. They are deliberately not
included here, to avoid their being mistaken for chromatograms. The only `.ab1` files in this
repository are real Sanger traces.

## Guide sequences

The Cas9 cut sites referred to above correspond to the following protospacers (PAM in lowercase,
not part of the guide):

- *LAG3*: `GTTCCGGAACCAATGCACAG` `agg`
- *PDCD1*, three-guide pool: `ACGGAAGCGGCAGTCCTGGC` `cgg`, `CAGCAACCAGACGGACAAGC` `tgg`,
  `CCCTTCGGTCACCACGAGCA` `ggg`. The third guide accounts for most of the editing measured in
  P12.
