# PM-3: Print-ready mesh standard

Revision C. Applies to every mesh we accept for printing, whoever made it. We repair a mesh that arrives broken to this standard before it goes to a printer, and a mesh that breaks any rule below doesn't print.

## 1. Units and positions

1.1 Meshes are in millimetres, in the coordinates they arrived in.

1.2 Repair never moves material. Every vertex of a repaired mesh is at a position of the mesh as received, exactly as it was, and no position is added.

## 2. Vertices

2.1 Points with identical coordinates are one vertex. A repaired mesh lists each position once, and every vertex it lists is used by a face.

## 3. Facets

3.1 Facets with the same three corner positions are duplicates, whatever order their corners are in. Keep one of them.

3.2 Keep every other facet as received. Its corners may be listed in another order to correct its facing (section 5).

## 4. Holes

4.1 A hole is a loop of edges that each border only one facet. Fill every hole with triangles whose corners are vertices of that loop. Add no vertices.

4.2 No face overlaps another face, and no face has zero area.

## 5. Facing

5.1 Every face is a triangle with its corners listed counter-clockwise as seen from outside the part, so that its normal by the right-hand rule points out of the material.

## 6. Closed surface

6.1 A repaired mesh is a closed 2-manifold: every edge is shared by exactly two faces, which run along it in opposite directions.

## 7. File format

7.1 Repaired meshes are Wavefront OBJ text files.

7.2 `v x y z` lines give the vertices, each with exactly three coordinates, and `f i j k` lines the faces, with positive, 1-based vertex indices. The `i/j/k`, `i/j` and `i//k` forms are allowed: only the vertex index is read. Every face has exactly three corners.

7.3 Comments and other line types, such as `vn`, `vt`, `o`, `g` and `s`, are allowed and ignored.
