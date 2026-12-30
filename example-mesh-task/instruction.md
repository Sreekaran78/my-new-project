A supplier has sent us an STL of a channel bracket, `/home/agent/data/bracket_supplier.stl`, and our slicer rejects it. Every mesh we print has to meet our print-ready mesh standard, PM-3, in `/home/agent/data/PM-3_print_ready_mesh.md`. Repair the supplier's mesh so that it meets PM-3 in full.

Save the repaired mesh as `/home/agent/output/bracket_repaired.obj`: a Wavefront OBJ file in millimetres, in the STL's own coordinates. It is checked against every rule of PM-3, and against the bracket's exact volume and surface area.

`python3` has numpy, scipy, trimesh, networkx and manifold3d installed. There's no internet access.
