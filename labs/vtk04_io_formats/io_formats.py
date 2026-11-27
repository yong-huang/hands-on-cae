"""读写器矩阵：STL/PLY/VTP/legacy VTK 四格式写读回环 + 错误观察者 + 第三方 OBJ 读入。

对应清单 docs/cae.md 项目 4 的验收标准：
- 同一 PolyData 写 STL/PLY/VTP 后读回，点数与单元数逐项相等、点坐标 allclose
- VTP 标量数组逐位一致；legacy .vtk 与 XML .vtp 文件结构对比
- 写坏的文件路径触发 VTK 错误且程序不崩（错误观察者捕获 ErrorEvent）
"""
from __future__ import annotations

from pathlib import Path

import vtk

OUT_DIR = Path(__file__).parent / "output"
BAD_PATH = str(OUT_DIR / "no_such_file.stl")


class _CapturingOutputWindow(vtk.vtkOutputWindow):
    """替换全局输出窗口：VTK 的报错文本（含 executive 发出的）全部落进 lines。"""

    def __init__(self):
        super().__init__()
        self.lines: list[str] = []

    def DisplayText(self, txt: str) -> None:
        self.lines.append(txt)

    def DisplayError(self, txt: str) -> None:
        self.lines.append(f"[E] {txt}")

    def DisplayWarning(self, txt: str) -> None:
        self.lines.append(f"[W] {txt}")

    def DisplayGenericWarning(self, txt: str) -> None:
        self.lines.append(f"[GW] {txt}")


class VTKErrorCollector:
    """双通道收集 VTK 错误：对象级 ErrorEvent 观察者 + 全局输出窗口捕获。

    管线错误常由 vtkExecutive 发出而非算法对象本身，因此全局捕获是主通道。
    """

    def __init__(self, obj: vtk.vtkObject | None = None):
        self.messages: list[str] = []
        if not isinstance(vtk.vtkOutputWindow.GetInstance(), _CapturingOutputWindow):
            self._window = _CapturingOutputWindow()
            vtk.vtkOutputWindow.SetInstance(self._window)
        self._window = vtk.vtkOutputWindow.GetInstance()
        if obj is not None:
            obj.AddObserver("ErrorEvent", self._collect)

    def _collect(self, obj: vtk.vtkObject, event: str, message: str | None = None) -> None:
        self.messages.append(f"[{event}] {message or ''}")

    @property
    def errors(self) -> list[str]:
        event_errors = [m for m in self.messages if m.startswith("[ErrorEvent]")]
        window_errors = [ln for ln in self._window.lines if ln.startswith("[E]")]
        return window_errors + event_errors


def make_polydata() -> vtk.vtkPolyData:
    """球面网格源：自带三角拓扑，另挂点标量 z 与单元标量 pid 供 roundtrip 检验。"""
    sphere = vtk.vtkSphereSource()
    sphere.SetThetaResolution(48)
    sphere.SetPhiResolution(32)
    sphere.Update()

    tris = vtk.vtkTriangleFilter()
    tris.SetInputConnection(sphere.GetOutputPort())
    tris.Update()
    poly = vtk.vtkPolyData()
    poly.DeepCopy(tris.GetOutput())

    n = poly.GetNumberOfPoints()
    z = vtk.vtkDoubleArray()
    z.SetName("height")
    z.SetNumberOfValues(n)
    for i in range(n):
        z.SetValue(i, poly.GetPoint(i)[2])
    poly.GetPointData().SetScalars(z)

    pid = vtk.vtkDoubleArray()
    pid.SetName("patch_id")
    pid.SetNumberOfValues(poly.GetNumberOfCells())
    for i in range(poly.GetNumberOfCells()):
        pid.SetValue(i, i % 5)
    poly.GetCellData().SetScalars(pid)
    return poly


def roundtrip(poly: vtk.vtkPolyData, writer: vtk.vtkWriter,
              reader: vtk.vtkReader, path: Path) -> tuple[vtk.vtkPolyData, int]:
    """写文件 → 读回：返回 (读回的 PolyData, 文件字节数)。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    writer.SetFileName(str(path))
    writer.SetInputData(poly)
    writer.Write()
    reader.SetFileName(str(path))
    reader.Update()
    out = reader.GetOutput()
    return out, path.stat().st_size


def snapshot(poly: vtk.vtkPolyData) -> dict:
    """把 PolyData 的关键信息摘成可比较的字典。"""
    pts = poly.GetPoints()
    coords = np_from_vtk_points(pts)
    return {
        "n_points": poly.GetNumberOfPoints(),
        "n_cells": poly.GetNumberOfCells(),
        "coords": coords,
        "point_scalars": poly.GetPointData().GetScalars(),
        "cell_scalars": poly.GetCellData().GetScalars(),
    }


def np_from_vtk_points(pts: vtk.vtkPoints) -> "np.ndarray":  # noqa: F821
    from vtk.util.numpy_support import vtk_to_numpy
    return vtk_to_numpy(pts.GetData()).copy() if pts is not None else None


def write_obj_box(path: Path) -> None:
    """手写一个立方体 OBJ 文本（8 顶点 12 三角），模拟第三方来源。"""
    lines = ["# tiny box obj"]
    corners = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
               (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    for c in corners:
        lines.append(f"v {c[0]}.0 {c[1]}.0 {c[2]}.0")
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
             (0, 1, 5), (0, 5, 4), (3, 2, 6), (3, 6, 7),
             (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3)]
    for f in faces:
        lines.append(f"f {f[0] + 1} {f[1] + 1} {f[2] + 1}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def head_lines(path: Path, count: int = 6) -> list[str]:
    with open(path, "r", errors="replace") as fh:
        return [next(fh).rstrip() for _ in range(count)]


def main() -> None:
    vtk.vtkObject.SetGlobalWarningDisplay(0)   # 错误走 observer，不刷屏
    OUT_DIR.mkdir(exist_ok=True)
    src = make_polydata()
    print(f"== 源 PolyData ==\n球面网格: {src.GetNumberOfPoints()} 点, "
          f"{src.GetNumberOfCells()} 三角形, 点标量 height + 单元标量 patch_id\n")

    print("== 写→读 roundtrip ==")
    specs = [
        ("stl", vtk.vtkSTLWriter, vtk.vtkSTLReader),
        ("ply", vtk.vtkPLYWriter, vtk.vtkPLYReader),
        ("vtp", vtk.vtkXMLPolyDataWriter, vtk.vtkXMLPolyDataReader),
        ("vtk", vtk.vtkPolyDataWriter, vtk.vtkPolyDataReader),
    ]
    ref = snapshot(src)
    for ext, writer_cls, reader_cls in specs:
        got, size = roundtrip(src, writer_cls(), reader_cls(), OUT_DIR / f"gear.{ext}")
        s = snapshot(got)
        coord_err = sorted_coord_err(ref["coords"], s["coords"])   # 点序可能重排
        ps = s["point_scalars"]
        if ext == "stl":
            scalar_note = "丢失（STL 格式无属性存储）" if ps is None else "意外保留"
        elif ext == "vtp":
            exact = bool((np_from_vtk_array(ref["point_scalars"]) ==
                          np_from_vtk_array(ps)).all())
            scalar_note = "逐位一致" if exact else "不一致!"
        else:
            import numpy as np
            got_arr = np_from_vtk_array(ps)
            if ps is None or got_arr is None:
                scalar_note = ("数值标量丢失（PLY 把 active scalars 写成颜色通道）"
                               if ext == "ply" else "丢失")
            else:
                a = np.sort(np_from_vtk_array(ref["point_scalars"]))
                b = np.sort(got_arr)
                ok = bool(np.allclose(a, b, rtol=1e-6, atol=1e-7))
                scalar_note = ("值集一致（float32 存储，点序可能重排）"
                               if ok else "值集不一致!")
        print(f"{ext:<5} 点数相等={s['n_points'] == ref['n_points']}  "
              f"单元相等={s['n_cells'] == ref['n_cells']}  "
              f"坐标误差(排序后)={coord_err:.1e}  标量: {scalar_note}  ({size} bytes)")

    print("\n== 格式结构对比（legacy .vtk 与 XML .vtp 文件头）==")
    ascii_writer = vtk.vtkPolyDataWriter()
    ascii_writer.SetFileTypeToASCII()
    ascii_path = OUT_DIR / "gear_ascii.vtk"
    ascii_writer.SetFileName(str(ascii_path))
    ascii_writer.SetInputData(src)
    ascii_writer.Write()
    print(f"{ascii_path.name} 头 4 行: {' | '.join(head_lines(ascii_path, 4)[:2])} ...")
    print(f"gear.vtp 头 1 行:   {head_lines(OUT_DIR / 'gear.vtp', 1)[0][:70]} ...")
    print("（legacy 用关键字段组织：POINTS/POLYGONS；XML 用标签 <VTKFile type=...>）")

    print("\n== 错误观察者 ==")
    reader = vtk.vtkSTLReader()
    collector = VTKErrorCollector(reader)
    reader.SetFileName(BAD_PATH)
    reader.Update()
    out = reader.GetOutput()
    print(f"读不存在文件 {Path(BAD_PATH).name}: 捕获 {len(collector.errors)} 条错误文本 "
          f"(ErrorCode={reader.GetErrorCode()}), 输出点数 {out.GetNumberOfPoints()}, 程序未崩")

    print("\n== OBJ 第三方读入 ==")
    obj_path = OUT_DIR / "box.obj"
    write_obj_box(obj_path)
    obj_reader = vtk.vtkOBJReader()
    obj_reader.SetFileName(str(obj_path))
    obj_reader.Update()
    obj_out = obj_reader.GetOutput()
    print(f"box.obj: {obj_out.GetNumberOfPoints()} 顶点 {obj_out.GetNumberOfCells()} 面")


def np_absmax(a, b):
    import numpy as np
    return float(np.max(np.abs(a - b))) if a is not None and b is not None else float("nan")


def sorted_coord_err(a, b) -> float:
    """按字典序排序后比较坐标最大误差：STL/PLY/legacy 读回不保证点序，只保证点集。"""
    import numpy as np
    if a is None or b is None:
        return float("nan")
    if len(a) != len(b):
        return float("inf")
    a_sorted = a[np.lexsort(a.T)]
    b_sorted = b[np.lexsort(b.T)]
    return float(np.max(np.abs(a_sorted - b_sorted)))


def np_from_vtk_array(arr):
    if arr is None:
        return None
    from vtk.util.numpy_support import vtk_to_numpy
    return vtk_to_numpy(arr).copy()


if __name__ == "__main__":
    main()
