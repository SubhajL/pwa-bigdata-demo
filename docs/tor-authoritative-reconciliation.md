# Locally retained TOR scan and Appendix 13 content reconciliation

This record identifies a locally retained scan matching the PWA TOR used to interpret the scored
demonstration. It records binary identity and a bilingual content reconciliation; it does not prove
official portal origin, is not a legal opinion, and does not replace the procurement authority's
document-control process.

## Source identity

- Procurement/announcement identifier: `69069355199`.
- Source filename: `TOR.pdf`, found in the announcement-numbered download directories
  `69069355199_02072569` and `69069355199_13072569_1`.
- Project title: `โครงการยกระดับระบบวิเคราะห์ฐานข้อมูลขนาดใหญ่ เพื่อขับเคลื่อนการบริหารจัดการน้ำประปา`.
- Owner shown on the document: การประปาส่วนภูมิภาค (Provincial Waterworks Authority).
- Binary SHA-256: `66435601337aa0dbda64b8addf255e950caf33ddc7da00809e9311f10789a3df`.
- Format: A4 scanned PDF, 33 pages, 2,907,530 bytes.
- PDF metadata: created 2026-06-29 by Wondershare PDFelement; unencrypted; the file is not cryptographically signed.
- Visual inspection: pages 1 and 31-33 show the PWA identity/project title and committee wet
  signatures. The reviewed pages are visually signed but the file is not cryptographically signed.
  Two independently named local copies have the exact same binary digest.

The PDF itself is not committed because the repository has no recorded redistribution authority
for the procurement document. The digest is the stable identity reviewers must compare against an
authorized copy.

## Appendix 13 constraints transcribed from the retained scan

The signed scan uses `ภาคผนวก 13` (Appendix 13). The following page references are PDF page numbers.

- Page 31 sets price at 20%, technical performance at 80%, a technical floor of 70 points, and a
  100-point live demonstration across three topics.
- Page 31 defines Topic 1 at 35 points. Item 1.3 requires the average response time displayed on
  screen through **Network Monitor or DevTools** to be at most 500 ms.
- Page 31 gives item 1.4 an explicit partial-credit rule: 10/10 for time-series write plus correct
  historical retrieval, 5/10 when the write succeeds but historical retrieval is incorrect, and
  zero otherwise. The remaining Appendix 13 rows are binary at their stated weight.
- Pages 31-32 define Topic 2 at 35 points and Topic 3 at 30 points, preserving the repository's
  35 + 35 + 30 = 100 weighting and the 16 checklist rows.
- Page 32 says item 2.3's Specific Energy Consumption must be calculated from **real data**. The
  permission to use a simulated MQTT broker in item 1.1 does not make simulated pump telemetry real
  and does not waive item 2.3's separate wording.
- Page 32 requires item 2.5 to show source-code structure on screen, including a config file and at
  least three component files.
- Page 33 fixes the session at 90 minutes: test 1, test 2, and test 3 receive 20 minutes each, with
  30 minutes for committee questions (`20 + 20 + 20 + 30`). Work beyond the time limit is stopped
  and only completed checklist rows count.
- Page 33 requires a committee majority of at least 2/3 for a topic to pass. The committee may
  inspect source structure, execution steps, and system logic at any point, and an inability to
  explain them reasonably can fail the relevant topic.
- Page 33 makes the committee's scoring final after acknowledgment; objections or clarification
  must occur during the demonstration and test.

## Reconciliation with this repository

| Area | Retained scan | Repository disposition |
|---|---|---|
| Weights and floor | 20% price, 80% technical, technical floor 70 | `POC_SPEC.md` transcription matches. |
| Checklist | 16 rows, 35/35/30 | Row names and weights match. |
| Item 1.3 | Network Monitor or DevTools, on-screen mean <=500 ms | The implementation is present; exact-current-SHA literal capture remains a separate evidence gate. |
| Item 1.4 | 10/10, 5/10 partial, or 0 | Earlier statements that no official partial-credit rule existed are superseded. |
| Item 2.3 | SEC calculated from real data | Current induced telemetry is visibly `SIMULATED`/`source='DEMO'`; calculation behavior is implemented, but literal real-data authority is not proven. Do not claim 10/10 without authoritative real pump power and flow inputs or a written committee interpretation. |
| Item 2.4 | Highlight pipe on map and automatically list affected water users | The GIS/logical journey is implemented; pipe binding, pressure footprint, and 200-customer impact remain explicitly simulated where authority is absent. |
| Timing | 90 minutes total, 20 minutes per topic plus 30 minutes questions | Rehearsal planning must budget each topic independently, not only aggregate runtime. |
| Source inspection | Committee may inspect and question source at any time | Keep IDE/config/component paths and operator explanations ready. |

## Sign-off disposition

- **Locally retained matching scan obtained:** PASS - an exact binary is retained outside the
  repository and identified by SHA-256; authenticated official origin is not proven.
- **Bilingual technical transcription:** PASS - title, weights, all 16 scored rows, partial-credit
  rule, timing, voting, and source-inspection language were checked against the rendered scan.
- **Official-origin and cryptographic/legal authenticity:** NOT PROVEN - the reviewed pages have
  visible committee wet signatures
  but no cryptographic PDF signature, and this review did not redownload it from an authenticated
  procurement session.
- **Current candidate conformance:** PARTIAL - item 1.3 still needs literal exact-SHA browser
  evidence; item 2.3's real-data clause is not satisfied by simulated pump telemetry; committee and
  second-operator acknowledgments are human acts.

An authorized procurement owner should compare their controlled copy to the recorded digest and
sign the organizational acknowledgment before this record is called legal or contractual sign-off.
