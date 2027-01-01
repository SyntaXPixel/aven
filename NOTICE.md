# Third-Party Notices

**aven** is original software copyrighted by the aven Authors (see [`LICENSE`](LICENSE)).
The project does **not** copy or redistribute third-party source code in `src/`, `ml/`,
or `tests/`. Runtime and build dependencies declared in [`package.json`](package.json)
remain under their respective open-source licenses:

## Direct Dependencies

| Package | Version Range | License | Purpose |
| --- | --- | --- | --- |
| `next` | `16.2.6` | MIT | Web application framework and bundler (test harness only) |
| `react` | `19.2.4` | MIT | UI component runtime (test harness only) |
| `react-dom` | `19.2.4` | MIT | DOM renderer for React (test harness only) |
| `tailwindcss` | `^4` | MIT | Utility CSS compiler (test harness only) |
| `@tailwindcss/postcss` | `^4` | MIT | PostCSS integration for Tailwind |
| `typescript` | `^5` | Apache-2.0 | Static type checker and compiler |
| `eslint` | `^9` | MIT | Linter |
| `eslint-config-next` | `16.2.6` | MIT | Next.js ESLint preset |

## Notable Transitive Build Dependencies

The following packages are pulled in transitively by Next.js / Tailwind / ESLint
tooling (not copied into this repository's source):

- `sharp` / `@img/sharp-libvips-*` -- optional image-optimization binary (`LGPL-3.0-or-later` / `Apache-2.0`)
- `lightningcss*` and `axe-core` -- CSS optimizer / lint rules (`MPL-2.0`)
- `caniuse-lite` -- build-time browser compatibility data (`CC-BY-4.0`)

## Offline Python Tooling (Not Bundled at Runtime)

- `numpy` -- offline MLP model training in `ml/train_signal_model.py` (`BSD-3-Clause`)
- `reportlab` -- offline PDF documentation generation in `scripts/build_docs_pdfs.py` (`BSD-3-Clause`)

## Fonts

Typography (`Plus Jakarta Sans` and `JetBrains Mono`) is loaded via `next/font/google`
and is governed by the SIL Open Font License (OFL-1.1). Font files are not vendored
in this repository.

## Assets & Geography

All procedural vector road geometry (`src/lib/simulation/graph.ts` and
`src/lib/simulation/engine.ts`), custom SVG iconography (`src/app/icon.svg` and
inline header mark), and Canvas landmark glyphs are original artwork created for
**aven**. Midtown Manhattan street and landmark names represent publicly known
factual geography; no third-party map tiles, OSM dumps, or external vector tile
databases are bundled.
