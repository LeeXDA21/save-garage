# Scooter Bros listing and personal vehicle activation

12 December 2026 · Retail PS5 Story Mode · Save Garage 1.59.3 research branch

## Hardware evidence

The player reported no LAZER entry with C. With D the player saw Banshee, requested delivery, received a LAZER and saw the ordinary wheel immediately on entry. The earlier found aircraft was a parking pickup. The timing of active assignment in D is unknown. No observation holds delivery and active state fixed while changing the ItemId.

The exterior B aircraft could move with the correct vehicle wheel. The reported change coincided with “Vitello → Atlantic Court Garage” and “P-996 LAZER active”. The screenshot shows both messages with the ordinary wheel. This supersedes the first-motion hypothesis. Activation and replacement remain confounded. A missing phone entry happens before delivery and cannot establish the cause of a later wheel change.

## What the script tests

**High confidence in the skip branches, moderate confidence in their interpretation.** In the decompiled PS5 build, [func_292f55](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L545061-L545062) calls func_28a5f8 then func_23b642. The [first routine](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L538674-L538741) gets a collection via a virtual call on f90. It tests an entry and repeatedly reads +0x18 immediately before four predicates. Each true branch advances the loop via L_28a96c, before [duplicate checks and grouping](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L538741-L538825). The later writes include fA0 and fA8. The [second routine](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L480059-L480217) consumes collections and formats model and icon information. [Vehicle management logging](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L367484-L367517) and [service actions](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L480557-L480683) support this interpretation. The [Scooter Bros text hash](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L366762-L366780) is 0x90E1654F. The title alone does not identify the filter.

| Line | Native | Candidate interpretation |
|---|---|---|
| 538719 | 0xA48BC4EA86630383 | Boat |
| 538727 | 0xB9874E62FB539C94 | Helicopter |
| 538732 | 0x535078529427C5E3 | Plane |
| 538737 | 0x6241EB3F464A92E9 | Unresolved. The published car label conflicts with ordinary car listings. |

[Native database](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/natives/natives.tsv#L2212) and [Xbox wrapper research](https://github.com/letilav0/VISE/blob/b76f6f2a453f370260f043af51156bcf8b14eb5f/docs/re-shards/vehicles-customization-1.0.2.1.md#L435-L437) suggest model input and Boolean output. The Xbox evidence does not independently verify PS5 labels. [Program 3](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog3_48391b87.c#L1212-L1265) returns category 2 for the proposed plane test. Its categories 4 through 7 feed [icon selection](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L366446-L366487), where the Van tag check occurs. That tag check is not evidence for a listing ban.

[LAZER metadata](https://github.com/DurtyFree/gta-vi-data-dumps/blob/d8c6bc8dfaa7c1456336f5fdaf74aca85a457e13/vehicles.json#L16264-L16318) separates VEHICLE_TYPE_PLANE from VC_MILITARY. A scripted type exclusion is the leading explanation. No literal LAZER-specific comparison or saved eligibility bit was identified in this loop. The decompiler loses the argument stack. +0x18 is a runtime candidate offset, **never a save offset**. The producer behind f90 remains unresolved. Item-derived model selection, upstream inventory category filtering and additional saved prerequisites can coexist. No evidence supports flipping a bit to bypass the checks.

## Matched hardware test

The [trial verifier](../../tools/lazer_trial.py) restored C byte-for-byte from D by changing only Items 0xBE8E255C row 22. C uses 0x97F01789 and D uses 0x66A60AE5. Both have Atlantic Court 25797657:0, shared registration, bits 0x20, model 0xB39B0AE6, spec 0xDD5CC823 and record CRC 0x2A8A28C5. These are private experiment coordinates within this save, not universal row numbers.

1. Keep an independent backup. Load each separate test copy with the same character and game version. Check all Scooter Bros groups away from the garage, with a known road car visible. Avoid entering the enclosed garage because the jet can collide with it.
2. Look for LAZER in C and Banshee in D. Record listing, request availability, arrival model and active notification independently. Test delivery only with clear space. Restore the pre-test backup afterward.
3. D visible with C absent supports an ItemId-dependent listing with unchanged flags and record. It cannot distinguish an inventory allowlist from an item-derived model check. The same saved flag value alone cannot explain the difference.
4. Next trace the f90 collection producer and resolve +0x18. Compare a stock civilian plane with a verified listable military ground vehicle under matched ownership. For activation, compare B with a game-written resave immediately after the notification using tools/lazer_activation.py. Do not infer inventory reconstruction from the notification alone.

## Name versus listing

[Program 8, func_1a1f2f](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L365741-L365758) takes f90 from a10. The call at 474893 shows 18 arguments for 19 parameters, so tracing the provider by position alone is unsafe. The list formatter calls func_1a302e at 480216, 480358 and 480468, downstream of grouping. [The formatter](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/blob/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13/prog8_17ca1d94.c#L366239-L366312) reads two candidate words at +0x24 and +0x28 and builds text with one or two placeholders (CCB5FAC3 and 24DD2F91). These runtime offsets are inferred. [Flying and Machine](../../engine/vehiclenames.py) are ordinary name words 05197088 and 53BAF439. Neither is an inventory type.

Private test copies E (D proxy) and F (C genuine) set only NameOptions1 B3D46C50 from zero to signed -1745873015, the [P-996 LAZER text label](https://github.com/shyncf-source/gta6-runtime-hashes/blob/330dd7a115409293949f5dcd1d432342b0e80cb6/data/label_tables/vehicles.tsv#L293-L294). NameOptions2 stays zero. Both parse in Save Garage and differ from each other only in ItemId. Each grew by 16 bytes with alignment. This label is outside the normal word lists and the editor shows no decoded nickname. Retail behaviour is unknown. It could be rejected, ignored or reset. E tests label rendering on an eligible row. F tests whether a label has any upstream effect, with absence expected. Neither is a wheel fix. Revert using the unmodified backup.
