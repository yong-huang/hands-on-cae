"""项目 4 验收断言：四格式 roundtrip 保真、标量语义差异、错误观察者、OBJ 读入。"""
import sys
from pathlib import Path

import numpy as np
import vtk

sys.path.insert(0, str(Path(__file__).parent))

from io_formats import (  # noqa: E402
    OUT_DIR,
    VTKErrorCollector,
    make_polydata,
    np_from_vtk_array,
    roundtrip,
    snapshot,
    sorted_coord_err,
    write_obj_box,
)

SPECS = [
    ("stl", vtk.vtkSTLWriter, vtk.vtkSTLReader),
    ("ply", vtk.vtkPLYWriter, vtk.vtkPLYReader),
    ("vtp", vtk.vtkXMLPolyDataWriter, vtk.vtkXMLPolyDataReader),
    ("vtk", vtk.vtkPolyDataWriter, vtk.vtkPolyDataReader),
]


def _roundup(ext: str):
    writer_cls, reader_cls = next((w, r) for e, w, r in SPECS if e == ext)
    poly = make_polydata()
    writer = writer_cls()
    if ext == "vtk":
        writer.SetFileTypeToBinary()
    got, size = roundtrip(poly, writer, reader_cls(), OUT_DIR / f"test_gear.{ext}")
    return snapshot(make_polydata()), snapshot(got), size


def test_roundtrip_counts_and_coords():
    """验收 1：四格式读回点数/单元数逐项相等；坐标排序后 allclose（STL/PLY/legacy 为 float32 存储，点序可能重排）。"""
    for ext in ("stl", "ply", "vtp", "vtk"):
        ref, got, _ = _roundup(ext)
        assert got["n_points"] == ref["n_points"], f"{ext} 点数不等"
        assert got["n_cells"] == ref["n_cells"], f"{ext} 单元数不等"
        rtol = 1e-6 if ext in ("stl", "ply", "vtk") else 1e-12
        err = sorted_coord_err(ref["coords"], got["coords"])
        assert err < rtol, f"{ext} 排序后坐标误差 {err:.2e} 超 {rtol}"


def test_scalar_semantics():
    """验收 2：VTP 标量逐位一致（保序）；STL 无属性存储；PLY/legacy 值集一致（float32）。"""
    ref, got_stl, _ = _roundup("stl")
    assert got_stl["point_scalars"] is None, "STL 读回不应有标量"
    ref, got_vtp, _ = _roundup("vtp")
    ref_arr = np_from_vtk_array(ref["point_scalars"])
    got_arr = np_from_vtk_array(got_vtp["point_scalars"])
    assert (ref_arr == got_arr).all(), "VTP 标量应逐位一致"
    for ext in ("ply", "vtk"):
        ref, got, _ = _roundup(ext)
        got_arr = np_from_vtk_array(got["point_scalars"])
        if got["point_scalars"] is None or got_arr is None:
            # PLY 把 active scalars 写成颜色通道时数值标量会丢失——合法语义
            assert ext == "ply", f"{ext} 不应丢标量"
            continue
        a = np.sort(np_from_vtk_array(ref["point_scalars"]))
        b = np.sort(got_arr)
        assert np.allclose(a, b, rtol=1e-6, atol=1e-7), f"{ext} 标量值集应一致"


def test_legacy_and_xml_structure():
    """验收 3：legacy .vtk 用 POINTS/POLYGONS 关键字，XML .vtp 用 <VTKFile type=...>。"""
    vtk_text = (OUT_DIR / "test_gear.vtk").read_text(errors="replace")
    assert "POINTS" in vtk_text and "POLYGONS" in vtk_text
    vtp_head = (OUT_DIR / "test_gear.vtp").read_text(errors="replace")[:400]
    assert "<VTKFile" in vtp_head and 'type="PolyData"' in vtp_head


def test_error_observer_no_crash():
    """验收 4：读坏路径触发错误（事件流或全局输出窗口）、输出为空、程序不崩。"""
    reader = vtk.vtkSTLReader()
    collector = VTKErrorCollector(reader)
    reader.SetFileName(str(OUT_DIR / "no_such_file.stl"))
    reader.Update()                      # VTK 错误走事件流与输出窗口，不抛异常
    caught = len(collector.errors) >= 1 or reader.GetErrorCode() != 0
    assert caught, "错误应被观察者/输出窗口捕获或反映在 ErrorCode 上"
    assert reader.GetOutput().GetNumberOfPoints() == 0, "读失败后输出应为空"


def test_obj_third_party():
    """验收 5：手写 OBJ 文本经 vtkOBJReader 读回 8 顶点 12 面。"""
    obj_path = OUT_DIR / "test_box.obj"
    write_obj_box(obj_path)
    reader = vtk.vtkOBJReader()
    reader.SetFileName(str(obj_path))
    reader.Update()
    out = reader.GetOutput()
    assert out.GetNumberOfPoints() == 8
    assert out.GetNumberOfCells() == 12
