# Datasheets

The PDF datasheets referenced by this design are **not redistributed in this repository**
— they are copyrighted by their respective manufacturers. Download them directly from the
vendors using the identifiers below. They are expected under `datasheets/` locally (the
`*.pdf` files are git-ignored).

| Local file | Part / document | Vendor | Where to get it |
|---|---|---|---|
| `an4410-...-stmicroelectronics.pdf` | **AN4410** — "3 W 5 V isolated flyback converter using the VIPer06HN from the VIPer Plus family" | STMicroelectronics | [st.com](https://www.st.com) → search `AN4410` |
| `viper06.pdf` | **VIPer06HN** — high-voltage off-line converter datasheet | STMicroelectronics | [st.com](https://www.st.com) → search `VIPer06` |
| `myrra_serie74.pdf` | **Série 74** — flyback transformer series datasheet | Myrra | [myrra.com](https://www.myrra.com) → Série 74 |
| `myrra_74001.pdf` | **74001** — E16 flyback transformer (used as `T1`) | Myrra | [myrra.com](https://www.myrra.com) → search `74001` |
| `myrra_74000.pdf` | **74000** — E16 flyback transformer (series reference) | Myrra | [myrra.com](https://www.myrra.com) → search `74000` |
| `myrra_74200.pdf` | **74200** — flyback transformer (series reference) | Myrra | [myrra.com](https://www.myrra.com) → search `74200` |

> The design uses the **Myrra 74001** transformer and the **STMicroelectronics VIPer06HN**
> controller; topology is adapted from ST's **AN4410** reference design. See
> [`../docs/specs/2026-07-07-230vac-5v-flyback-psu-design.md`](../docs/specs/2026-07-07-230vac-5v-flyback-psu-design.md)
> for how each is used.
