"""网格阶段：gmsh 导入 STEP、面网格化、skfem MeshTri 装配。"""
from __future__ import annotations

from pathlib import Path

import gmsh
import numpy as np
from skfem import MeshTri


def mesh_from_step(step_path: Path, size: float, msh_path: Path):
    """gmsh(OCC) 导入 STEP → 底面(z=0) 2D 网格 → 写 msh。

    返回 (points (n,2), tris (m,3))，节点/单元按全局 tag 对齐。
    """
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.open(str(step_path))
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", size)
        gmsh.option.setNumber("Mesh.Algorithm", 6)          # frontal-delaunay

        faces = gmsh.model.getEntities(2)
        target = None
        for dim, tag in faces:                              # 找 z=0 的底面
            bbox = gmsh.model.getBoundingBox(dim, tag)
            if abs(bbox[2]) < 1e-6 and abs(bbox[5]) < 1e-6:
                target = tag
                break
        if target is None:
            raise RuntimeError("STEP 中未找到 z=0 底面")
        gmsh.model.mesh.generate(2)

        node_tags, coords, _ = gmsh.model.mesh.getNodes()
        pos = {int(t): k for k, t in enumerate(node_tags)}
        points = np.asarray(coords).reshape(-1, 3)[:, :2]

        _, _, node_tags_e = gmsh.model.mesh.getElements(2, target)
        tris_tag = np.asarray(node_tags_e[0]).reshape(-1, 3)
        tris = np.vectorize(pos.get)(tris_tag).astype(np.int64)

        gmsh.write(str(msh_path))
    finally:
        gmsh.finalize()

    # 裁剪：只保留被三角引用的节点（STEP 其它面的 gmsh 节点剔除）并重编号
    used = np.unique(tris)
    remap = np.full(points.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return points[used], remap[tris]


def to_skfem(points: np.ndarray, tris: np.ndarray) -> MeshTri:
    """(n,2) 点 + (m,3) 三角 → skfem MeshTri。"""
    return MeshTri(points.T, tris.T)
