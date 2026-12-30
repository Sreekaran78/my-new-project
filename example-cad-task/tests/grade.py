# The grader: tests/test.sh runs it in the tests folder. It reads the model's STEP files in
# /home/agent/output/ and the answer key beside it, one reference solid for each size in
# reference/, and writes 1 or 0 to reward.txt. It only reads the model's files as data: it never
# runs anything the model wrote.
import sys
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Cylinder, GeomAbs_SurfaceOfExtrusion
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SOLID, TopAbs_VERTEX
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape, TopTools_ListOfShape

OUTPUT_DIR = Path("/home/agent/output")
REFERENCE_DIR = Path("reference")
REWARD_PATH = Path("reward.txt")

# Limits that keep a hostile file from stalling the grader. An exact model of one of these
# brackets has under 100 faces and a STEP file under 1 MB.
MAX_FILE_BYTES = 20_000_000
MAX_FACES = 2_000

# Tolerances. Exact models of the same part built by different routes agree to about 1e-6 mm^3
# and 1e-7 mm, while the smallest feature in the family, one corner radius on BRK-101, changes
# the volume by 23 mm^3. So these pass any exact model and fail any missing, misplaced or
# missized feature: a hole moved 0.1 mm or 0.01 mm too wide already exceeds them.
LENGTH_TOL_MM = 0.001  # bounding box, and the radius of each cylindrical face
VOLUME_TOL_MM3 = 0.5  # symmetric difference between the model's solid and the reference
AREA_TOL = 0.001  # relative: total cylindrical area at each radius
FUZZY_MM = 1e-5  # faces closer than this count as one in the comparison's booleans


class Fail(Exception):
    """One part fails a check. The message says which check and why."""


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    REWARD_PATH.write_text("0\n")
    sys.exit(0)


def read_step(path: Path):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise Fail(f"{path.name} isn't a STEP file that can be read")
    reader.TransferRoots()
    return reader.OneShape()


def sub_shapes(shape, kind):
    found = []
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        found.append(explorer.Current())
        explorer.Next()
    return found


def volume(shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def area(face) -> float:
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, props)
    return props.Mass()


def bounding_box(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return box.Get()


def open_edges(solid) -> int:
    """Edges that border only one face, where the solid's skin has a gap."""
    edge_faces = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(solid, TopAbs_EDGE, TopAbs_FACE, edge_faces)
    gaps = 0
    for i in range(1, edge_faces.Extent() + 1):
        edge = TopoDS.Edge_s(edge_faces.FindKey(i))
        if not BRep_Tool.Degenerated_s(edge) and edge_faces.FindFromIndex(i).Extent() < 2:
            gaps += 1
    return gaps


def cylindrical_faces(solid):
    """(radius, area) of every true cylindrical face: a cylinder, or a circle swept along its axis."""
    found = []
    for face in sub_shapes(solid, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        kind = surface.GetType()
        if kind == GeomAbs_Cylinder:
            radius = surface.Cylinder().Radius()
        elif kind == GeomAbs_SurfaceOfExtrusion and surface.BasisCurve().GetType() == GeomAbs_Circle:
            circle = surface.BasisCurve().Circle()
            if not circle.Axis().Direction().IsParallel(surface.Direction(), 1e-9):
                continue
            radius = circle.Radius()
        else:
            continue
        found.append((radius, area(face)))
    return found


def cut_volume(solid, tool) -> float:
    """Volume of the part of solid that lies outside tool."""
    cut = BRepAlgoAPI_Cut()
    arguments, tools = TopTools_ListOfShape(), TopTools_ListOfShape()
    arguments.Append(solid)
    tools.Append(tool)
    cut.SetArguments(arguments)
    cut.SetTools(tools)
    cut.SetFuzzyValue(FUZZY_MM)
    cut.SetRunParallel(False)
    cut.Build()
    if not cut.IsDone():
        raise Fail("the comparison with the reference solid failed, so the solid can't be checked")
    return volume(cut.Shape())


def check_part(name: str, reference) -> None:
    path = OUTPUT_DIR / f"{name}.step"

    # 2. The file: a regular file, not a symbolic link (which could point at the answer key).
    if path.is_symlink():
        raise Fail(f"{path} is a symbolic link")
    if not path.is_file():
        raise Fail(f"missing output file: {path}")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise Fail(f"{path.name} is over {MAX_FILE_BYTES // 1_000_000} MB")
    shape = read_step(path)

    # 3. Exactly one solid and nothing else, valid and closed, with its material inside.
    solids = sub_shapes(shape, TopAbs_SOLID)
    if len(solids) != 1:
        raise Fail(f"{path.name} holds {len(solids)} solids, not exactly 1")
    solid = solids[0]
    for kind, label in ((TopAbs_FACE, "faces"), (TopAbs_EDGE, "edges"), (TopAbs_VERTEX, "points")):
        if len(sub_shapes(shape, kind)) != len(sub_shapes(solid, kind)):
            raise Fail(f"{path.name} holds {label} outside its solid")
    faces = len(sub_shapes(solid, TopAbs_FACE))
    if faces > MAX_FACES:
        raise Fail(f"the solid has {faces} faces, far more than an exact model of this part has")
    if not BRepCheck_Analyzer(solid).IsValid():
        raise Fail("the solid isn't valid")
    gaps = open_edges(solid)
    if gaps:
        raise Fail(f"the solid isn't closed: {gaps} edges border only one face")
    model_volume = volume(solid)
    if model_volume <= 0:
        raise Fail("the solid has no volume, or is inside out")

    # 4. The same shape, in the same place, as the reference: compare their extents, then the
    #    volume each has that the other lacks.
    box_error = max(abs(p - q) for p, q in zip(bounding_box(solid), bounding_box(reference)))
    extra = cut_volume(solid, reference)
    missing = cut_volume(reference, solid)
    print(
        f"  {name}: volume {model_volume:.3f} mm^3 (reference {volume(reference):.3f}), "
        f"bounding box off by {box_error:.4f} mm, extra {extra:.3f} mm^3, missing {missing:.3f} mm^3"
    )
    if box_error > LENGTH_TOL_MM:
        raise Fail(f"the bounding box is off by {box_error:.4f} mm")
    if extra + missing > VOLUME_TOL_MM3:
        raise Fail(f"the solid differs from the standard's geometry by {extra + missing:.3f} mm^3")

    # 5. True cylindrical surfaces for the holes, the bend and the corner radii, not facets or
    #    splines: the same total area at each radius as the reference.
    model_cylinders = cylindrical_faces(solid)
    reference_cylinders = cylindrical_faces(reference)

    def area_at(cylinders, radius):
        return sum(a for r, a in cylinders if abs(r - radius) <= LENGTH_TOL_MM)

    for radius in sorted({r for r, _ in reference_cylinders}):
        want, got = area_at(reference_cylinders, radius), area_at(model_cylinders, radius)
        if abs(got - want) > AREA_TOL * want:
            raise Fail(
                f"cylindrical faces of radius {radius:g} mm total {got:.2f} mm^2, not {want:.2f} mm^2: "
                "holes, bend and corner radii must be true cylinders"
            )
    for radius, _ in model_cylinders:
        if not any(abs(radius - r) <= LENGTH_TOL_MM for r, _ in reference_cylinders):
            raise Fail(f"a cylindrical face of radius {radius:g} mm isn't in the standard's geometry")


def main() -> None:
    # 1. Load the answer key, stored only in tests/: one reference solid per part number.
    references = {}
    for path in sorted(REFERENCE_DIR.glob("*.step")):
        solids = sub_shapes(read_step(path), TopAbs_SOLID)
        if len(solids) != 1:
            raise RuntimeError(f"reference {path.name} doesn't hold exactly one solid")
        references[path.stem] = solids[0]
    if not references:
        raise RuntimeError("no reference solids found")

    # 2.-5. Check every part, and report each one, so a failed run shows everything that's wrong.
    passed = 0
    for name, reference in references.items():
        try:
            check_part(name, reference)
        except Fail as exc:
            print(f"  {name}: FAIL: {exc}")
        else:
            print(f"  {name}: pass")
            passed += 1

    print(f"Metrics: parts_passed={passed}/{len(references)}")
    if passed == len(references):
        print("PASS")
        REWARD_PATH.write_text("1\n")
    else:
        fail("not every part matches the standard's geometry")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(f"Unexpected grading error: {exc}")
