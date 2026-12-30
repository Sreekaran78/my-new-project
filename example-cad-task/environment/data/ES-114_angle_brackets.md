# ES-114: Formed angle brackets

Revision C. This standard defines the geometry of every bracket in the formed angle bracket family. A bracket's row in the family table gives its driving dimensions: the leg lengths A and B, the width W, the thickness T and the bolt size. Everything else follows from the rules below. All dimensions are in millimetres.

## 1. Coordinate system

Model each bracket in its own coordinate system, with Z up:

- The base leg (leg A) lies flat, with its underside on the plane z = 0, and runs from x = 0 to x = A.
- The upright leg (leg B) stands on it, with its back face on the plane x = 0, and runs from z = 0 to z = B.
- The width runs along +Y, from the bracket's end at y = 0 to its other end at y = W.

## 2. Section

The bracket has the same L-shaped section at every y from 0 to W.

- A and B are outside dimensions: A runs from the back face to the free edge of leg A, and B from the underside to the free edge of leg B.
- Both legs are T thick.
- The heel, where the legs meet, is a bend with an inside radius of T and an outside radius of 2T. Both arcs are centred on the line through x = 2T, z = 2T, parallel to Y, and each is tangent to the flat faces it joins.
- No other edge of the section is rounded or chamfered.

## 3. Bolt holes

Each leg has a row of n plain round through holes of diameter D, drilled square to the leg. D is the clearance hole for the bracket's bolt size, from Table 1.

Table 1: Clearance holes, ISO 273 medium series

| Bolt | D |
|---|---|
| M4 | 4.5 |
| M5 | 5.5 |
| M6 | 6.6 |
| M8 | 9.0 |

- The holes in leg A have their axes parallel to Z, on the line x = (A + 2T) / 2. That is the middle of the leg's flat, between the end of the bend at x = 2T and the free edge at x = A.
- The holes in leg B have their axes parallel to X, on the line z = (B + 2T) / 2, the middle of that leg's flat.
- Both rows have their holes at the same y positions. The first and last holes are centred e = 2D from the ends, at y = e and y = W - e, and any others are evenly spaced between them.
- n is the fewest holes, and at least 2, that keep the centre-to-centre spacing at 50 or less: n = max(2, ceil((W - 2e) / 50) + 1), where ceil rounds up to a whole number.

## 4. Corner radii

The four outer corners at the free edges of the legs are rounded to a radius of 2T, in the plane of each leg, through its full thickness:

- On leg A, the two edges parallel to Z where the free edge x = A meets the ends y = 0 and y = W.
- On leg B, the two edges parallel to X where the free edge z = B meets the ends y = 0 and y = W.

These and the bend are the only curved faces besides the holes.
