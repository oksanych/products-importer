# Prom Custom Size Variant Plan

## Summary

This note captures the current working plan for changing variant generation after comparing:

- generated file: `import-products-3064637917.xlsx`;
- Prom export after manual edits: `export-products-28-05-26_16-53-59.xlsx`;
- Prom documentation for XLSX import/export and variants.

Current decision: keep product variants on the Prom/category characteristic `Розмір жіночого одягу (UA)`.

The custom characteristic `Розмір` was observed in a manually edited export, but it is not the active MVP contract because it conflicts with the current project instructions and may weaken marketplace filtering.

## Observed XLSX Difference

The generated file currently creates variants by changing:

```text
Розмір жіночого одягу (UA)
```

The Prom export after manual edits contains:

```text
Розмір
```

with row-specific values:

```text
48, 50, 52, 54, 56
```

The exported file also still contains `Розмір жіночого одягу (UA)`. For this MVP, keep that field as the changing variant characteristic.

## Planned Behavior

- Build one XLSX row per size.
- Keep a shared numeric `ID_групи_різновидів` for all sizes of the same source product.
- Use exactly one changing variant characteristic: `Розмір жіночого одягу (UA)`.
- Set `Розмір жіночого одягу (UA)` to the current size value for each row.
- Do not use custom `Розмір` as the changing variant characteristic in this MVP.
- Keep `Унікальний_ідентифікатор` empty for first import/create mode.
- Keep `Ідентифікатор_товару` stable as:

```text
modniy-{product_id}-{ua_size}
```

## Implementation Changes

- Update `src/xlsx/row_builder.py`:
  - keep the current variant size characteristic as `Розмір жіночого одягу (UA)`;
  - keep all non-size characteristics consistent across variant rows.
- Update `src/validation/validator.py`:
  - require `Розмір жіночого одягу (UA)`;
  - ensure rows in the same variant group have the same characteristic names;
  - ensure only `Розмір жіночого одягу (UA)` changes between rows in the same variant group.
- Update tests:
  - expect `Розмір жіночого одягу (UA)` values to match parsed sizes;
  - reject rows missing `Розмір жіночого одягу (UA)`;
  - reject rows where another characteristic changes inside a variant group.
- Update docs/project instructions after the behavior is confirmed:
  - keep references aligned on `Розмір жіночого одягу (UA)`;
  - document why custom `Розмір` is not used for this MVP.

## SalesDrive Note

For CRM import through SalesDrive, the future requirement is:

```text
Ідентифікатор_товару = Унікальний_ідентифікатор
```

This should be handled as a separate update/export mode after Prom has created products and assigned `Унікальний_ідентифікатор`.

For the first import of new products, do not generate or guess `Унікальний_ідентифікатор`.

## Test Plan

Run the unit suite:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

For XLSX-related changes, also generate one fixture file:

```bash
.venv/bin/python generate_import.py "https://modniy-shopping.com.ua/ua/p3064637917-slitnyj-kupalnik-fuba.html" --from-html fixtures/modniy_3064637917.html --color-id 65 --import-price 1000 --position-title "Купальник жіночий чорний" --position-title-ukr "Купальник жіночий чорний"
```

Inspect that:

- product sheet has 128 columns;
- group sheet has only `31935910 / Купальники`;
- generated rows have empty `Унікальний_ідентифікатор`;
- `ID_групи_різновидів` is numeric and shared across sizes;
- `Розмір жіночого одягу (UA)` is present and varies as `48, 50, 52, 54, 56`.

## Open Concern

Prom documentation indicates that custom characteristics may not behave like portal/category characteristics for filtering. Keep `Розмір жіночого одягу (UA)` unless a future live Prom import/export check proves that custom `Розмір` is required.
