# QA and acceptance checklist

## Completed in this build
- [x] Eight CIC-IDS2017 CSVs inspected in chunks.
- [x] 2,830,743 rows and 15 observed labels counted.
- [x] Numeric missing/infinite cells recorded.
- [x] 77-predictor model schema persisted.
- [x] Decision Tree, Extra Trees and LightGBM trained and compared.
- [x] Per-class report, confusion matrix and feature importance written.
- [x] FastAPI API routes implemented.
- [x] Conditional temporal aggregation refuses to infer chronology without timestamps.
- [x] Next.js pages, charts, feature-importance/confusion-matrix figures and file upload interface implemented.
- [x] TypeScript/TSX source syntax-transpiled across 13 files with no syntax diagnostics.
- [x] Research limitations and decisions documented.
- [x] IEEE LaTeX and Word paper generated from measured outputs, with 15 in-text-cited references and matching bibliographies.
- [x] Final ZIP created, inspected (no raw CSVs, node_modules or caches), extracted into a clean directory, and backend tests re-run from the extracted copy (9 passed).

## Runtime verification
- [x] Backend test suite run in the current Python 3.13 environment and from the extracted ZIP (9 passed in each; not a clean-room install).
- [x] FastAPI integration smoke-tested with the saved model: `/health`, `/model-info`, `/analytics`, `/metrics`, `/alerts`, `/predict`, `/predict/batch` and `/analyze/file` returned expected responses.
- [ ] Next.js `npm install` and production build (package install timed out; production build not verified).
- [ ] Browser-based responsive and accessibility checks.
- [ ] Render/Vercel cloud deployment and real upload smoke test.

## Not completed / not claimed
- [ ] UNSW-NB15 analysis.
- [ ] Duplicate-grouped or connection-grouped holdout.
- [ ] Chronological attack progression evaluation.
- [ ] Live packet capture or production SOC deployment.
- [ ] Independent reproduction by another researcher.

## Reference update
- [x] BibTeX bibliography contains 15 entries; all 15 are cited in the IEEE LaTeX body.
- [x] Word draft contains 15 numbered references with corresponding in-text citations.
- [x] LaTeX PDF rebuilt with no unresolved citation warnings and visually checked (5 pages).
- [x] Word file rendered and visually checked (4 pages).
