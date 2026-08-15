# romhack-tools

68000 Mega Drive (Genesis) ROM hacking utilities, built while tracing the
Sonic 1 → Sonic 2 conveyor-belt code lineage.

## Tools

### romhack-objfind — object table locator & owner resolver

Finds an S1/S2 ROM's object pointer table by locating the object dispatch
(`movea.l Obj_Index(pc,dN.w),a1`), recovering the table (4-byte `dc.l`
pointers), scoring candidates by how many entries begin like object
routines, and resolving which object ID owns a given code address.

    python -m romhack_tools.objfind rom.bin --target=0x01CC0E

Example output (S2 Simon Wai prototype):

    table @0x00D01A (4-byte entries, 140 valid, prologue 49%)
    target 0x01CC0E -> object 70 (routine @0x01C850)
    target 0x01CC0E -> object 72 (routine @0x01CBCC)   <- nearest owner

## Lineage results

| Build | Object | Conveyor action |
|---|---|---|
| S1 final | $68 (SBZ) | canonical: `addi/cmpi #$30` window |
| S2 Nick Arcade | — | no conveyor object |
| S2 Simon Wai | $72 | 19/19 instructions identical to S1 $68 |
| S2 Sep 14 | $72 | identical to Simon Wai |
| S2 retail | $72 (CNZ) | same core; window parameterized ($30/$70) |

The S1 $68 push-conveyor survives as S2 object $72 from the Simon Wai
build onward. In retail, $72 is the Chemical Plant Zone belt; MTZ's
conveyor look is object $6C, a path-following pulley platform.

## Install

    pip install .            # requires capstone

## Tests

    python -m unittest discover -s tests
