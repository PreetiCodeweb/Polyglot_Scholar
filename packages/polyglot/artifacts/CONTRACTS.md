# Paper artifact contracts

These paths are the ingest surface for each paper.

## Metadata paths

- Parser markdown: `{paper_dir}/metadata/{pdf_stem}/mathpix/{pdf_stem}.md`
- MinerU fallback: `{paper_dir}/metadata/{pdf_stem}/auto/{pdf_stem}.md`
- Page images: `{paper_dir}/metadata/page/page-NNN.png`
- Organized text: `{paper_dir}/metadata/paper/full.md`
- References: `{paper_dir}/metadata/paper/references.json`
- Sections: `{paper_dir}/metadata/paper/sections/*.md`
- Original working copy: `{paper_dir}/metadata/paper/original.md`
- English working copy: `{paper_dir}/metadata/paper/english.md`
- Language metadata: `{paper_dir}/metadata/language.json`
- Reading-guide blocks: `{paper_dir}/metadata/guide/blocks.json`

## `references.json` entry

```json
{"id": "ref-001", "year": "2024", "raw_text": "..."}
```
