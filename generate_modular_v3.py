#!/usr/bin/env python3
"""
Modular Interlocking Desktop Nameplate V3 — Eco Stand & Drawer Generator
Time- and filament-optimized version of the V2 symmetric 49°/49° dual-grooved stand & drawer.

V3 Changes (Stand & Drawer ONLY — 100% compatible with ALL V1/V2 snap-on elements):
  - Open bottom cutout window under the drawer tunnel (saves filament & eliminates retractions).
  - 4 flush circular anti-slip corner pads (Ø 16.0 mm each, plenty of room for 12 mm adhesive rounds).
  - Thinner stand floor (2.4 mm vs 3.2 mm) & front/back inner wall (3.2 mm vs 4.5 mm).
  - Thinner drawer walls (1.6 mm = 4 lines @ 0.4 mm nozzle vs 2.0 mm) & tray height (18.0 mm vs 22.0 mm).
  - Keeps V2's 9 right-side horizontal snap-grooves (opposite drawer) & click-in detent latch.
  - Eco Kobra X slicer preset baked into .3mf: 0.24 mm layers + adaptive layer height,
    10% gyroid infill, 3 top / 3 bottom layers, 2 walls.

Outputs -> /home/antigravity/modular_nameplate_v3/
  - v3_1_stand_eco_single_color.{stl,3mf}
  - v3_2_drawer_eco_single_color.{stl,3mf}
"""

import argparse
import os
import time

import manifold3d as m3d
import numpy as np
from shapely.geometry import Point, box

import generate_modular_nameplate as mod
import generate_nameplate as base_cad
from kobra_x_profiles import project_settings as kobra_x_project_settings
from orca_3mf import export_orca_project_3mf

# =============================================================================
# V3 Eco Parametric Constants (all dimensions in mm)
# =============================================================================
WIDTH_MM = 200.0
HEIGHT_MM = 60.0
FRONT_TOE_MM = 2.2
TOP_RIDGE_MM = 3.0
SLANT_DEG = 49.0
BEZEL_W = 3.2
BEZEL_D = 1.8

# Eco wall/floor reductions (all snap-groove interfaces remain EXACT Standard 0.00 mm!)
FRONT_WALL = 3.2       # Leaves 1.35 mm solid behind -1.85 mm groove floors (was 4.5 mm)
FLOOR_MM = 2.4         # Thinner desk floor (was 3.2 mm)
RIGHT_WALL_MM = 4.8    # Keeps 2.95 mm solid backing behind right-side -1.85 mm snap grooves

# Anti-slip round corner pads inside the bottom cutout window
PAD_DIAMETER_MM = 16.0  # Generous room for >= 12 mm adhesive anti-slip rounds

DRAWER_CLR = 0.40
DRAWER_WALL = 1.6      # Exact 4 perimeters @ 0.4 mm nozzle (was 2.0 mm)
DRAWER_TRAY_H = 18.0   # Lowered slightly for faster print (was 22.0 mm)
DRAWER_CAP_T = 2.4     # (was 2.8 mm)

SNAP_DELTA_MM = 0.00   # Verified optimal fit from physical snap-test coupon!


def eco_kobra_x_settings(colors):
    s = kobra_x_project_settings(colors)
    s["layer_height"] = "0.24"
    s["adaptive_layer_height"] = "1"
    s["sparse_infill_density"] = "10%"
    s["sparse_infill_pattern"] = "gyroid"
    s["top_shell_layers"] = "3"
    s["bottom_shell_layers"] = "3"
    s["wall_loops"] = "2"
    return s


def _make_face_matrix(origin_recess, x_sign, y_sign, sin_t, cos_t):
    t_vec = np.array([0.0, y_sign * cos_t, sin_t])
    n_vec = np.array([0.0, -y_sign * sin_t, cos_t])
    return np.array(
        [
            [x_sign, 0.0, 0.0, origin_recess[0]],
            [0.0, t_vec[1], n_vec[1], origin_recess[1]],
            [0.0, t_vec[2], n_vec[2], origin_recess[2]],
        ],
        dtype=np.float64,
    )


def _extrude_yz_x(poly_yz, x0: float, x1: float) -> m3d.Manifold:
    cs = m3d.CrossSection([poly_yz])
    m = cs.extrude(x1 - x0)
    mat = np.array(
        [[0.0, 0.0, 1.0, x0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    return m.transform(mat)


def _overhang_stats(tm):
    normals = tm.face_normals
    areas = tm.area_faces
    cents = tm.triangles_center
    air = (cents[:, 2] > 0.15) & (normals[:, 2] < -1e-4)
    if not np.any(air):
        return 0.0, 0.0, 0.0
    ang = np.rad2deg(np.arcsin(np.clip(-normals[air, 2], 0.0, 1.0)))
    return ang.max(), areas[air][ang > 45.5].sum(), areas[air][ang > 50.5].sum()


def build_v3_stand_and_drawer():
    theta = np.deg2rad(SLANT_DEG)
    sin_t, cos_t = np.sin(theta), np.cos(theta)
    dz = HEIGHT_MM - FRONT_TOE_MM
    dy_slant = dz / np.tan(theta)
    slant_len = np.hypot(dy_slant, dz)
    depth_v3 = 2.0 * dy_slant + TOP_RIDGE_MM

    # Outer symmetric 49° / 49° A-frame wedge (identical outer footprint & grooves to V2!)
    wedge_yz = [
        [0.0, 0.0],
        [depth_v3, 0.0],
        [depth_v3, FRONT_TOE_MM],
        [dy_slant + TOP_RIDGE_MM, HEIGHT_MM],
        [dy_slant, HEIGHT_MM],
        [0.0, FRONT_TOE_MM],
    ]
    wedge_outer = _extrude_yz_x(wedge_yz, -0.5 * WIDTH_MM, +0.5 * WIDTH_MM)

    n_f = np.array([0.0, -sin_t, cos_t])
    n_b = np.array([0.0, +sin_t, cos_t])
    mat_front = _make_face_matrix(np.array([0.0, 0.0, FRONT_TOE_MM]) - BEZEL_D * n_f, +1.0, +1.0, sin_t, cos_t)
    mat_back = _make_face_matrix(np.array([0.0, depth_v3, FRONT_TOE_MM]) - BEZEL_D * n_b, -1.0, -1.0, sin_t, cos_t)

    # Matching 45°-chamfered recessed faceplate pockets on BOTH sides
    outer_w = WIDTH_MM - 2.0 * BEZEL_W
    outer_h = slant_len - 2.0 * BEZEL_W
    inner_w = outer_w - 2.0 * BEZEL_D
    inner_h = outer_h - 2.0 * BEZEL_D
    v_center = 0.5 * slant_len
    pad_out = 1.0
    pts_recess = [
        [-0.5 * inner_w, v_center - 0.5 * inner_h, 0.0],
        [+0.5 * inner_w, v_center - 0.5 * inner_h, 0.0],
        [+0.5 * inner_w, v_center + 0.5 * inner_h, 0.0],
        [-0.5 * inner_w, v_center + 0.5 * inner_h, 0.0],
        [-(0.5 * outer_w + pad_out), v_center - (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [+(0.5 * outer_w + pad_out), v_center - (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [+(0.5 * outer_w + pad_out), v_center + (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
        [-(0.5 * outer_w + pad_out), v_center + (0.5 * outer_h + pad_out), BEZEL_D + pad_out],
    ]
    recess_m = m3d.Manifold.hull_points(pts_recess)
    stand = wedge_outer - recess_m.transform(mat_front) - recess_m.transform(mat_back)

    # Exact SAME 14 horizontal 4.50 mm Standard (0.00 mm) grooves on BOTH front & back!
    grid_h = mod.NUM_FACE_GROOVES * mod.GROOVE_PITCH_MM
    v_grid_base = v_center - 0.5 * grid_h
    groove_vcs = [v_grid_base + (k + 0.5) * mod.GROOVE_PITCH_MM for k in range(mod.NUM_FACE_GROOVES)]
    u_groove_half = 0.5 * inner_w - mod.GROOVE_END_MARGIN_MM

    g_list = [mod.extrude_vw_along_u(mod.stand_groove_poly(vc), -u_groove_half, +u_groove_half) for vc in groove_vcs]
    grooves_m = m3d.Manifold.batch_boolean(g_list, m3d.OpType.Add)
    c_end = 1.85
    end_clip_uw = [
        [-u_groove_half + c_end, -2.0],
        [+u_groove_half - c_end, -2.0],
        [+u_groove_half + 0.5, +0.5],
        [-u_groove_half - 0.5, +0.5],
    ]
    end_clip_m = m3d.CrossSection([end_clip_uw]).extrude(slant_len + 4.0).transform(
        np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, -2.0], [0.0, 1.0, 0.0, 0.0]], float)
    )
    grooves_m = grooves_m ^ end_clip_m
    stand = stand - grooves_m.transform(mat_front) - grooves_m.transform(mat_back)

    # Thinner eco hollow pyramidal drawer bay
    d_inner = BEZEL_D + FRONT_WALL

    def y_front_in(z, extra=0.0):
        return (d_inner + extra + (z - FRONT_TOE_MM) * cos_t) / sin_t

    y_mid = 0.5 * depth_v3
    z_apex = FRONT_TOE_MM + (y_mid * sin_t - d_inner) / cos_t
    z_bot = FLOOR_MM
    yf0 = y_front_in(z_bot + 1.5)
    yb0 = depth_v3 - yf0

    tunnel_yz = [[yf0, z_bot], [yb0, z_bot], [yb0, z_bot + 1.5], [y_mid, z_apex], [yf0, z_bot + 1.5]]
    x_tun_end = 0.5 * WIDTH_MM - RIGHT_WALL_MM
    stand = stand - _extrude_yz_x(tunnel_yz, -0.5 * WIDTH_MM - 1.0, x_tun_end)

    # 1.0 mm 45° entry lead-in chamfer on left drawer opening
    t_outer = m3d.CrossSection([tunnel_yz]).offset(1.0, join_type=m3d.JoinType.Miter).to_polygons()[0]
    pts_e = (
        [[-0.5 * WIDTH_MM - 0.5, y, z] for y, z in t_outer]
        + [[-0.5 * WIDTH_MM, y, z] for y, z in t_outer]
        + [[-0.5 * WIDTH_MM + 1.0, y, z] for y, z in tunnel_yz]
    )
    stand = stand - m3d.Manifold.hull_points(pts_e)

    # Open bottom cutout window under the drawer tunnel + 4 standout Ø 16 mm circular anti-slip corner pads!
    win_x0, win_x1 = -88.0, +84.0
    win_y0, win_y1 = 16.0, depth_v3 - 16.0
    pad_r = 0.5 * PAD_DIAMETER_MM  # 8.0 mm radius -> Ø 16.0 mm flat circle in each corner!
    win_shp = box(win_x0, win_y0, win_x1, win_y1).buffer(-4.0).buffer(4.0, resolution=16)

    # Circular pads centered neatly at each corner so they protrude inward with a clear rounded silhouette
    # and connect seamlessly into the perimeter frame (zero floating islands, 100% flat on Z=0).
    pad_centers = [
        (win_x0 + 3.5, win_y0 + 3.5),
        (win_x1 - 3.5, win_y0 + 3.5),
        (win_x0 + 3.5, win_y1 - 3.5),
        (win_x1 - 3.5, win_y1 - 3.5),
    ]
    cutout_shp = win_shp
    for px, py in pad_centers:
        # Subtract circle (plus slight collar margin is NOT subtracted -> circle stays solid!)
        cutout_shp = cutout_shp.difference(Point(px, py).buffer(pad_r, resolution=32))
    cs_cutout = base_cad.shapely_to_cross_section(cutout_shp)
    stand = stand - cs_cutout.extrude(FLOOR_MM + 1.5).translate([0.0, 0.0, -0.5])

    # 9 horizontal Standard (0.00 mm) snap-grooves on closed RIGHT end-cap (X = +100.0 mm)
    def _side_groove_poly(zc: float):
        return [
            [zc - 1.92,  0.50],
            [zc - 1.92,  0.00],
            [zc - 1.11, -0.81],
            [zc - 1.11, -1.08],
            [zc - 1.33, -1.48],
            [zc - 1.33, -1.85],
            [zc + 1.20, -1.85],
            [zc + 2.40,  0.00],
            [zc + 2.40,  0.50],
        ]

    mat_right = np.array(
        [[0.0, 0.0, 1.0, 0.5 * WIDTH_MM], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    side_z_base = 5.5
    side_g_parts = []
    for k in range(9):
        zc = side_z_base + (k + 0.5) * mod.GROOVE_PITCH_MM
        y_edge = max(0.0, (zc + 2.4 - FRONT_TOE_MM) / np.tan(theta))
        u_lo, u_hi = y_edge + 4.2, depth_v3 - y_edge - 4.2
        if u_hi - u_lo >= 10.0:
            side_g_parts.append(mod.extrude_vw_along_u(_side_groove_poly(zc), u_lo, u_hi))
    stand = stand - m3d.Manifold.batch_boolean(side_g_parts, m3d.OpType.Add).transform(mat_right)

    # Eco flat-bottom drawer (thinner 1.6 mm walls, 18.0 mm tray height, click-in detent latch bumps)
    clr = DRAWER_CLR
    z_dr_apex = FRONT_TOE_MM + (y_mid * sin_t - (d_inner + clr)) / cos_t
    z_dr_top = z_dr_apex - 1.5
    yf_dr = y_front_in(z_bot + 1.5, extra=clr)
    yb_dr = depth_v3 - yf_dr
    yf_top = y_front_in(z_dr_top, extra=clr)
    yb_top = depth_v3 - yf_top

    dr_full_yz = [[yf_dr, z_bot], [yb_dr, z_bot], [yb_dr, z_bot + 1.5], [yb_top, z_dr_top], [yf_top, z_dr_top], [yf_dr, z_bot + 1.5]]
    x_dr0 = -0.5 * WIDTH_MM + 0.2
    x_dr1 = x_tun_end - 2.0

    # Matching shallow detent dimple pockets inside left tunnel entry (45° chamfered roof -> 0.00 mm² overhang!)
    bump_x = x_dr0 + 8.5
    bump_h = 0.55
    dimp_d = bump_h + 0.15

    def _make_detent_dimple(y_wall: float, sign_y: float) -> m3d.Manifold:
        z_lo, z_mid, z_hi = z_bot - 0.05, z_bot + 1.55, z_bot + 1.55 + dimp_d + 0.1
        pts_bot = [
            [bump_x - 2.4, y_wall - sign_y * 0.5, z_lo],
            [bump_x + 2.4, y_wall - sign_y * 0.5, z_lo],
            [bump_x + 1.2, y_wall + sign_y * dimp_d, z_lo],
            [bump_x - 1.2, y_wall + sign_y * dimp_d, z_lo],
        ]
        pts_mid = [[x, y, z_mid] for x, y, _ in pts_bot]
        pts_top = [
            [bump_x - 2.4, y_wall - sign_y * 0.5, z_hi],
            [bump_x + 2.4, y_wall - sign_y * 0.5, z_hi],
        ]
        return m3d.Manifold.hull_points(pts_bot + pts_mid + pts_top)

    stand = stand - _make_detent_dimple(yf0, -1.0) - _make_detent_dimple(yb0, +1.0)

    dr_front = _extrude_yz_x(dr_full_yz, x_dr0, x_dr0 + DRAWER_CAP_T)
    pull_w, pull_h, pull_d = 18.0, 9.0, 1.4
    pull_z_c = z_bot + 16.0
    pull_pts = [
        [x_dr0 - 0.5, y_mid - 0.5 * pull_w, pull_z_c - 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid + 0.5 * pull_w, pull_z_c - 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid + 0.5 * pull_w, pull_z_c + 0.5 * pull_h],
        [x_dr0 - 0.5, y_mid - 0.5 * pull_w, pull_z_c + 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid - 0.5 * pull_w + 1.0, pull_z_c - 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid + 0.5 * pull_w - 1.0, pull_z_c - 0.5 * pull_h],
        [x_dr0 + pull_d, y_mid + 0.5 * pull_w - 0.8, pull_z_c + 0.5 * pull_h - pull_d * 1.5],
        [x_dr0 + pull_d, y_mid - 0.5 * pull_w + 0.8, pull_z_c + 0.5 * pull_h - pull_d * 1.5],
    ]
    tab_pts = [
        [x_dr0 + 0.5, y_mid - 10.0, pull_z_c - 7.0],
        [x_dr0 + 0.5, y_mid + 10.0, pull_z_c - 7.0],
        [x_dr0 + 0.5, y_mid + 10.0, pull_z_c - 1.5],
        [x_dr0 + 0.5, y_mid - 10.0, pull_z_c - 1.5],
        [x_dr0 - 2.4, y_mid - 9.5, pull_z_c - 3.6],
        [x_dr0 - 2.4, y_mid + 9.5, pull_z_c - 3.6],
        [x_dr0 - 2.4, y_mid + 9.5, pull_z_c - 1.5],
        [x_dr0 - 2.4, y_mid - 9.5, pull_z_c - 1.5],
    ]
    dr_front = (dr_front - m3d.Manifold.hull_points(pull_pts)) + m3d.Manifold.hull_points(tab_pts)
    dr_rear = _extrude_yz_x(dr_full_yz, x_dr1 - DRAWER_WALL, x_dr1)

    z_tray = z_bot + DRAWER_TRAY_H
    yf_tr = y_front_in(z_tray, extra=clr)
    yb_tr = depth_v3 - yf_tr
    tray_yz = [[yf_dr, z_bot], [yb_dr, z_bot], [yb_dr, z_bot + 1.5], [yb_tr, z_tray], [yf_tr, z_tray], [yf_dr, z_bot + 1.5]]
    dr_tray_solid = _extrude_yz_x(tray_yz, x_dr0 + DRAWER_CAP_T - 0.2, x_dr1 - DRAWER_WALL + 0.2)

    z_in = z_bot + DRAWER_WALL
    yf_in_b = y_front_in(z_in, extra=clr + DRAWER_WALL)
    yb_in_b = depth_v3 - yf_in_b
    yf_in_t = y_front_in(z_tray + 2.0, extra=clr + DRAWER_WALL)
    yb_in_t = depth_v3 - yf_in_t
    cav_yz = [[yf_in_b, z_in], [yb_in_b, z_in], [yb_in_t, z_tray + 2.0], [yf_in_t, z_tray + 2.0]]
    x_c0, x_c1 = x_dr0 + DRAWER_CAP_T, x_dr1 - DRAWER_WALL
    dr_tray = dr_tray_solid - _extrude_yz_x(cav_yz, x_c0, x_c1)

    divs = []
    for k in (1, 2):
        dx = x_c0 + (x_c1 - x_c0) * (k / 3.0)
        d_yz = [[yf_dr + 0.6, z_bot + 0.6], [yb_dr - 0.6, z_bot + 0.6], [yb_tr - 0.6, z_tray - 2.0], [yf_tr + 0.6, z_tray - 2.0]]
        divs.append(_extrude_yz_x(d_yz, dx - 0.8, dx + 0.8))

    def _make_detent_bump(y_wall: float, sign_y: float) -> m3d.Manifold:
        pts_xy = [
            [bump_x - 2.1, y_wall - sign_y * 0.2],
            [bump_x + 2.1, y_wall - sign_y * 0.2],
            [bump_x + 1.1, y_wall + sign_y * bump_h],
            [bump_x - 1.1, y_wall + sign_y * bump_h],
        ]
        if sign_y < 0:
            pts_xy = list(reversed(pts_xy))
        return m3d.CrossSection([pts_xy]).extrude(1.4).translate([0.0, 0.0, z_bot + 0.1])

    bumps_m = _make_detent_bump(yf_dr, -1.0) + _make_detent_bump(yb_dr, +1.0)
    drawer_inst = dr_front + dr_rear + dr_tray + m3d.Manifold.batch_boolean(divs, m3d.OpType.Add) + bumps_m

    db = drawer_inst.bounding_box()
    drawer_print = drawer_inst.translate([-(db[0] + db[3]) * 0.5, -db[1], -db[2]])

    dr_coll = (stand ^ drawer_inst).volume()
    assert dr_coll < 1e-4, f"V3 drawer intersects stand: {dr_coll:.5f}"

    info = {
        "depth_v3": depth_v3,
        "tunnel_w": yb0 - yf0,
        "tunnel_h": z_apex - z_bot,
        "drawer_coll": dr_coll,
        "pad_diameter_mm": PAD_DIAMETER_MM,
    }
    return stand, drawer_print, info


def main():
    parser = argparse.ArgumentParser(description="Build V3 Eco Stand & Drawer (Cutout + Ø16 mm Anti-Slip Pads)")
    parser.add_argument("--outdir", default="/home/antigravity/modular_nameplate_v3", help="Output directory")
    args = parser.parse_args()

    t0 = time.time()
    os.makedirs(args.outdir, exist_ok=True)
    stand_m, drawer_print_m, info = build_v3_stand_and_drawer()

    tm_stand = base_cad.manifold_to_trimesh(stand_m)
    tm_drawer = base_cad.manifold_to_trimesh(drawer_print_m)
    assert tm_stand.is_watertight and tm_stand.is_volume
    assert tm_drawer.is_watertight and tm_drawer.is_volume

    p_stand_stl = os.path.join(args.outdir, "v3_1_stand_eco_single_color.stl")
    p_stand_3mf = os.path.join(args.outdir, "v3_1_stand_eco_single_color.3mf")
    p_drawer_stl = os.path.join(args.outdir, "v3_2_drawer_eco_single_color.stl")
    p_drawer_3mf = os.path.join(args.outdir, "v3_2_drawer_eco_single_color.3mf")

    tm_stand.export(p_stand_stl)
    tm_drawer.export(p_drawer_stl)

    eco_settings = eco_kobra_x_settings(["#3898EC"])
    export_orca_project_3mf(
        [{"name": "V3_Stand_Eco_Cutout_AntiSlipPads", "parts": [{"name": "Stand_V3_Eco_Blue", "mesh": tm_stand, "extruder": 1}]}],
        ["#3898EC"], p_stand_3mf,
        title="Modular Desk Nameplate V3 Eco — Dual-Grooved Stand w/ Cutout & Ø16mm Anti-Slip Pads",
        project_settings=eco_settings,
    )
    export_orca_project_3mf(
        [{"name": "V3_Drawer_Eco_ThinWall_Detent", "parts": [{"name": "Drawer_V3_Eco_Blue", "mesh": tm_drawer, "extruder": 1}]}],
        ["#3898EC"], p_drawer_3mf,
        title="Modular Desk Nameplate V3 Eco — Thin-Wall Flat-Bottom Drawer w/ Detent Latch",
        project_settings=eco_settings,
    )

    for nm, tm in [("v3_1_stand_eco_single_color.stl", tm_stand), ("v3_2_drawer_eco_single_color.stl", tm_drawer)]:
        base_cad.audit_mesh(f"{nm} (coll={info['drawer_coll']:.5f} mm^3)", tm, check_overhangs=True)
    max_ov_d, gt45_d, _ = _overhang_stats(tm_drawer)
    assert gt45_d == 0.0, f"V3 drawer overhang >45.5°: {gt45_d:.3f} mm^2"
    print(f"\nV3 Stand: 200.0 x {info['depth_v3']:.2f} x 60.0 mm | Tunnel: {info['tunnel_w']:.1f} x {info['tunnel_h']:.1f} mm | Pads: 4 x Ø{info['pad_diameter_mm']:.0f} mm")
    print(f"Exported V3 Eco Stand & Drawer in {time.time() - t0:.2f}s -> {args.outdir}")


if __name__ == "__main__":
    main()
