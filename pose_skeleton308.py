# -*- coding: utf-8 -*-
"""Sociopticon-308 keypoint layout: skeleton links, link colours, point colours.

Machine-generated from the vendored upstream definition so that the native
(308-keypoint) drawing path needs no mmengine / config parsing at runtime:

    vendor/sapiens/pose/configs/_base_/keypoints308.py  ->  dataset_info
    (dataset_name = "goliath", 308 keypoints, 65 skeleton links)

Do not hand-edit the tables; regenerate them from the upstream config if the
vendored layout ever changes.

Index layout (308 points):
    0..14    body        nose, eyes, ears, shoulders, elbows, hips, knees, ankles
    15..20   feet        big toe / small toe / heel, left then right
    21..41   right hand  21 points
    42..62   left hand   21 points
    63..69   body extra  elbow / acromion / neck landmarks (no upstream link)
    70..132  face        nose bridge, chin, brows, lash / eyelid / crease lines
    133..307 head detail ears, iris, pupil, teeth (sparse, no upstream link)

Only indices 0..62 carry an upstream skeleton link (65 links), so everything
above 62 is painted as points; the links stop at the wrists exactly like the
official vis_pose.py renderer.
"""

#: Skeleton links as (start_index, end_index) pairs over the 308-point layout.
SKELETON_LINKS = (
    (13, 11), (11, 9), (14, 12),
    (12, 10), (9, 10), (5, 9),
    (6, 10), (5, 6), (5, 7),
    (6, 8), (7, 62), (8, 41),
    (1, 2), (0, 1), (0, 2),
    (1, 3), (2, 4), (3, 5),
    (4, 6), (13, 15), (13, 16),
    (13, 17), (14, 18), (14, 19),
    (14, 20), (62, 45), (45, 44),
    (44, 43), (43, 42), (62, 49),
    (49, 48), (48, 47), (47, 46),
    (62, 53), (53, 52), (52, 51),
    (51, 50), (62, 57), (57, 56),
    (56, 55), (55, 54), (62, 61),
    (61, 60), (60, 59), (59, 58),
    (41, 24), (24, 23), (23, 22),
    (22, 21), (41, 28), (28, 27),
    (27, 26), (26, 25), (41, 32),
    (32, 31), (31, 30), (30, 29),
    (41, 36), (36, 35), (35, 34),
    (34, 33), (41, 40), (40, 39),
    (39, 38), (38, 37),
)

#: RGB colour of every link, aligned with SKELETON_LINKS.
SKELETON_LINK_COLORS = (
    (0, 255, 0), (0, 255, 0), (255, 128, 0), (255, 128, 0),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (0, 255, 0), (255, 128, 0), (0, 255, 0), (255, 128, 0),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (0, 255, 0),
    (0, 255, 0), (0, 255, 0), (255, 128, 0), (255, 128, 0),
    (255, 128, 0), (255, 128, 0), (255, 128, 0), (255, 128, 0),
    (255, 128, 0), (255, 153, 255), (255, 153, 255), (255, 153, 255),
    (255, 153, 255), (102, 178, 255), (102, 178, 255), (102, 178, 255),
    (102, 178, 255), (255, 51, 51), (255, 51, 51), (255, 51, 51),
    (255, 51, 51), (0, 255, 0), (0, 255, 0), (0, 255, 0),
    (0, 255, 0), (255, 128, 0), (255, 128, 0), (255, 128, 0),
    (255, 128, 0), (255, 153, 255), (255, 153, 255), (255, 153, 255),
    (255, 153, 255), (102, 178, 255), (102, 178, 255), (102, 178, 255),
    (102, 178, 255), (255, 51, 51), (255, 51, 51), (255, 51, 51),
    (255, 51, 51), (0, 255, 0), (0, 255, 0), (0, 255, 0),
    (0, 255, 0),
)

#: Index ranges used by the drawing switches.
BODY_SLICE = (0, 15)
FOOT_SLICE = (15, 21)
HAND_SLICES = ((21, 42), (42, 63))
BODY_EXTRA_SLICE = (63, 70)
FACE_SLICE = (70, 133)
HEAD_DETAIL_SLICE = (133, 308)
NUM_KEYPOINTS = 308

#: RGB colour of every keypoint, aligned with the 308-point layout.
KEYPOINT_COLORS = (
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255),
    (51, 153, 255), (51, 153, 255), (51, 153, 255), (51, 153, 255), (255, 255, 255), (255, 255, 255),
    (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255),
    (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255),
    (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255),
    (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255),
    (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128),
    (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128),
    (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128),
    (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128), (192, 64, 128),
    (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192),
    (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192),
    (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192),
    (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192), (64, 32, 192),
    (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128),
    (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128),
    (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 128), (64, 192, 32),
    (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32),
    (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32),
    (64, 192, 32), (64, 192, 32), (64, 192, 32), (64, 192, 32), (0, 192, 0), (0, 192, 0),
    (0, 192, 0), (0, 192, 0), (0, 192, 0), (0, 192, 0), (0, 192, 0), (0, 192, 0),
    (0, 192, 0), (0, 192, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0),
    (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0),
    (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0), (192, 0, 0),
    (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192),
    (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192),
    (0, 192, 192), (0, 192, 192), (0, 192, 192), (0, 192, 192), (200, 200, 0), (200, 200, 0),
    (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0),
    (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0),
    (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0),
    (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0), (200, 200, 0),
    (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200),
    (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200),
    (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200),
    (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200), (0, 200, 200),
    (0, 200, 200), (0, 200, 200), (128, 192, 64), (128, 192, 64), (128, 192, 64), (128, 192, 64),
    (128, 192, 64), (128, 192, 64), (128, 192, 64), (128, 192, 64), (128, 192, 64), (192, 32, 64),
    (192, 32, 64), (192, 32, 64), (192, 32, 64), (192, 32, 64), (192, 32, 64), (192, 32, 64),
    (192, 32, 64), (192, 32, 64), (192, 128, 64), (192, 128, 64), (192, 128, 64), (192, 128, 64),
    (192, 128, 64), (192, 128, 64), (192, 128, 64), (192, 128, 64), (192, 128, 64), (32, 192, 192),
    (32, 192, 192), (32, 192, 192), (32, 192, 192), (32, 192, 192), (32, 192, 192), (32, 192, 192),
    (32, 192, 192), (32, 192, 192),
)

#: Human readable names, useful when debugging a specific native index.
KEYPOINT_NAMES = (
    "nose", "left_eye", "right_eye", "left_ear",
    "right_ear", "left_shoulder", "right_shoulder", "left_elbow",
    "right_elbow", "left_hip", "right_hip", "left_knee",
    "right_knee", "left_ankle", "right_ankle", "left_big_toe",
    "left_small_toe", "left_heel", "right_big_toe", "right_small_toe",
    "right_heel", "right_thumb4", "right_thumb3", "right_thumb2",
    "right_thumb_third_joint", "right_forefinger4", "right_forefinger3", "right_forefinger2",
    "right_forefinger_third_joint", "right_middle_finger4", "right_middle_finger3", "right_middle_finger2",
    "right_middle_finger_third_joint", "right_ring_finger4", "right_ring_finger3", "right_ring_finger2",
    "right_ring_finger_third_joint", "right_pinky_finger4", "right_pinky_finger3", "right_pinky_finger2",
    "right_pinky_finger_third_joint", "right_wrist", "left_thumb4", "left_thumb3",
    "left_thumb2", "left_thumb_third_joint", "left_forefinger4", "left_forefinger3",
    "left_forefinger2", "left_forefinger_third_joint", "left_middle_finger4", "left_middle_finger3",
    "left_middle_finger2", "left_middle_finger_third_joint", "left_ring_finger4", "left_ring_finger3",
    "left_ring_finger2", "left_ring_finger_third_joint", "left_pinky_finger4", "left_pinky_finger3",
    "left_pinky_finger2", "left_pinky_finger_third_joint", "left_wrist", "left_olecranon",
    "right_olecranon", "left_cubital_fossa", "right_cubital_fossa", "left_acromion",
    "right_acromion", "neck", "center_of_glabella", "center_of_nose_root",
    "tip_of_nose_bridge", "midpoint_1_of_nose_bridge", "midpoint_2_of_nose_bridge", "midpoint_3_of_nose_bridge",
    "center_of_labiomental_groove", "tip_of_chin", "upper_startpoint_of_r_eyebrow", "lower_startpoint_of_r_eyebrow",
    "end_of_r_eyebrow", "upper_midpoint_1_of_r_eyebrow", "lower_midpoint_1_of_r_eyebrow", "upper_midpoint_2_of_r_eyebrow",
    "upper_midpoint_3_of_r_eyebrow", "lower_midpoint_2_of_r_eyebrow", "lower_midpoint_3_of_r_eyebrow", "upper_startpoint_of_l_eyebrow",
    "lower_startpoint_of_l_eyebrow", "end_of_l_eyebrow", "upper_midpoint_1_of_l_eyebrow", "lower_midpoint_1_of_l_eyebrow",
    "upper_midpoint_2_of_l_eyebrow", "upper_midpoint_3_of_l_eyebrow", "lower_midpoint_2_of_l_eyebrow", "lower_midpoint_3_of_l_eyebrow",
    "l_inner_end_of_upper_lash_line", "l_outer_end_of_upper_lash_line", "l_centerpoint_of_upper_lash_line", "l_midpoint_2_of_upper_lash_line",
    "l_midpoint_1_of_upper_lash_line", "l_midpoint_6_of_upper_lash_line", "l_midpoint_5_of_upper_lash_line", "l_midpoint_4_of_upper_lash_line",
    "l_midpoint_3_of_upper_lash_line", "l_outer_end_of_upper_eyelid_line", "l_midpoint_6_of_upper_eyelid_line", "l_midpoint_2_of_upper_eyelid_line",
    "l_midpoint_5_of_upper_eyelid_line", "l_centerpoint_of_upper_eyelid_line", "l_midpoint_4_of_upper_eyelid_line", "l_midpoint_1_of_upper_eyelid_line",
    "l_midpoint_3_of_upper_eyelid_line", "l_midpoint_6_of_upper_crease_line", "l_midpoint_2_of_upper_crease_line", "l_midpoint_5_of_upper_crease_line",
    "l_centerpoint_of_upper_crease_line", "l_midpoint_4_of_upper_crease_line", "l_midpoint_1_of_upper_crease_line", "l_midpoint_3_of_upper_crease_line",
    "r_inner_end_of_upper_lash_line", "r_outer_end_of_upper_lash_line", "r_centerpoint_of_upper_lash_line", "r_midpoint_1_of_upper_lash_line",
    "r_midpoint_2_of_upper_lash_line", "r_midpoint_3_of_upper_lash_line", "r_midpoint_4_of_upper_lash_line", "r_midpoint_5_of_upper_lash_line",
    "r_midpoint_6_of_upper_lash_line", "r_outer_end_of_upper_eyelid_line", "r_midpoint_3_of_upper_eyelid_line", "r_midpoint_1_of_upper_eyelid_line",
    "r_midpoint_4_of_upper_eyelid_line", "r_centerpoint_of_upper_eyelid_line", "r_midpoint_5_of_upper_eyelid_line", "r_midpoint_2_of_upper_eyelid_line",
    "r_midpoint_6_of_upper_eyelid_line", "r_midpoint_3_of_upper_crease_line", "r_midpoint_1_of_upper_crease_line", "r_midpoint_4_of_upper_crease_line",
    "r_centerpoint_of_upper_crease_line", "r_midpoint_5_of_upper_crease_line", "r_midpoint_2_of_upper_crease_line", "r_midpoint_6_of_upper_crease_line",
    "l_inner_end_of_lower_lash_line", "l_outer_end_of_lower_lash_line", "l_centerpoint_of_lower_lash_line", "l_midpoint_2_of_lower_lash_line",
    "l_midpoint_1_of_lower_lash_line", "l_midpoint_6_of_lower_lash_line", "l_midpoint_5_of_lower_lash_line", "l_midpoint_4_of_lower_lash_line",
    "l_midpoint_3_of_lower_lash_line", "l_outer_end_of_lower_eyelid_line", "l_midpoint_6_of_lower_eyelid_line", "l_midpoint_2_of_lower_eyelid_line",
    "l_midpoint_5_of_lower_eyelid_line", "l_centerpoint_of_lower_eyelid_line", "l_midpoint_4_of_lower_eyelid_line", "l_midpoint_1_of_lower_eyelid_line",
    "l_midpoint_3_of_lower_eyelid_line", "r_inner_end_of_lower_lash_line", "r_outer_end_of_lower_lash_line", "r_centerpoint_of_lower_lash_line",
    "r_midpoint_1_of_lower_lash_line", "r_midpoint_2_of_lower_lash_line", "r_midpoint_3_of_lower_lash_line", "r_midpoint_4_of_lower_lash_line",
    "r_midpoint_5_of_lower_lash_line", "r_midpoint_6_of_lower_lash_line", "r_outer_end_of_lower_eyelid_line", "r_midpoint_3_of_lower_eyelid_line",
    "r_midpoint_1_of_lower_eyelid_line", "r_midpoint_4_of_lower_eyelid_line", "r_centerpoint_of_lower_eyelid_line", "r_midpoint_5_of_lower_eyelid_line",
    "r_midpoint_2_of_lower_eyelid_line", "r_midpoint_6_of_lower_eyelid_line", "tip_of_nose", "bottom_center_of_nose",
    "r_outer_corner_of_nose", "l_outer_corner_of_nose", "inner_corner_of_r_nostril", "outer_corner_of_r_nostril",
    "upper_corner_of_r_nostril", "inner_corner_of_l_nostril", "outer_corner_of_l_nostril", "upper_corner_of_l_nostril",
    "r_outer_corner_of_mouth", "l_outer_corner_of_mouth", "center_of_cupid_bow", "center_of_lower_outer_lip",
    "midpoint_1_of_upper_outer_lip", "midpoint_2_of_upper_outer_lip", "midpoint_1_of_lower_outer_lip", "midpoint_2_of_lower_outer_lip",
    "midpoint_3_of_upper_outer_lip", "midpoint_4_of_upper_outer_lip", "midpoint_5_of_upper_outer_lip", "midpoint_6_of_upper_outer_lip",
    "midpoint_3_of_lower_outer_lip", "midpoint_4_of_lower_outer_lip", "midpoint_5_of_lower_outer_lip", "midpoint_6_of_lower_outer_lip",
    "r_inner_corner_of_mouth", "l_inner_corner_of_mouth", "center_of_upper_inner_lip", "center_of_lower_inner_lip",
    "midpoint_1_of_upper_inner_lip", "midpoint_2_of_upper_inner_lip", "midpoint_1_of_lower_inner_lip", "midpoint_2_of_lower_inner_lip",
    "midpoint_3_of_upper_inner_lip", "midpoint_4_of_upper_inner_lip", "midpoint_5_of_upper_inner_lip", "midpoint_6_of_upper_inner_lip",
    "midpoint_3_of_lower_inner_lip", "midpoint_4_of_lower_inner_lip", "midpoint_5_of_lower_inner_lip", "midpoint_6_of_lower_inner_lip",
    "l_top_end_of_inferior_crus", "l_top_end_of_superior_crus", "l_start_of_antihelix", "l_end_of_antihelix",
    "l_midpoint_1_of_antihelix", "l_midpoint_1_of_inferior_crus", "l_midpoint_2_of_antihelix", "l_midpoint_3_of_antihelix",
    "l_point_1_of_inner_helix", "l_point_2_of_inner_helix", "l_point_3_of_inner_helix", "l_point_4_of_inner_helix",
    "l_point_5_of_inner_helix", "l_point_6_of_inner_helix", "l_point_7_of_inner_helix", "l_highest_point_of_antitragus",
    "l_bottom_point_of_tragus", "l_protruding_point_of_tragus", "l_top_point_of_tragus", "l_start_point_of_crus_of_helix",
    "l_deepest_point_of_concha", "l_tip_of_ear_lobe", "l_midpoint_between_22_15", "l_bottom_connecting_point_of_ear_lobe",
    "l_top_connecting_point_of_helix", "l_point_8_of_inner_helix", "r_top_end_of_inferior_crus", "r_top_end_of_superior_crus",
    "r_start_of_antihelix", "r_end_of_antihelix", "r_midpoint_1_of_antihelix", "r_midpoint_1_of_inferior_crus",
    "r_midpoint_2_of_antihelix", "r_midpoint_3_of_antihelix", "r_point_1_of_inner_helix", "r_point_8_of_inner_helix",
    "r_point_3_of_inner_helix", "r_point_4_of_inner_helix", "r_point_5_of_inner_helix", "r_point_6_of_inner_helix",
    "r_point_7_of_inner_helix", "r_highest_point_of_antitragus", "r_bottom_point_of_tragus", "r_protruding_point_of_tragus",
    "r_top_point_of_tragus", "r_start_point_of_crus_of_helix", "r_deepest_point_of_concha", "r_tip_of_ear_lobe",
    "r_midpoint_between_22_15", "r_bottom_connecting_point_of_ear_lobe", "r_top_connecting_point_of_helix", "r_point_2_of_inner_helix",
    "l_center_of_iris", "l_border_of_iris_3", "l_border_of_iris_midpoint_1", "l_border_of_iris_12",
    "l_border_of_iris_midpoint_4", "l_border_of_iris_9", "l_border_of_iris_midpoint_3", "l_border_of_iris_6",
    "l_border_of_iris_midpoint_2", "r_center_of_iris", "r_border_of_iris_3", "r_border_of_iris_midpoint_1",
    "r_border_of_iris_12", "r_border_of_iris_midpoint_4", "r_border_of_iris_9", "r_border_of_iris_midpoint_3",
    "r_border_of_iris_6", "r_border_of_iris_midpoint_2", "l_center_of_pupil", "l_border_of_pupil_3",
    "l_border_of_pupil_midpoint_1", "l_border_of_pupil_12", "l_border_of_pupil_midpoint_4", "l_border_of_pupil_9",
    "l_border_of_pupil_midpoint_3", "l_border_of_pupil_6", "l_border_of_pupil_midpoint_2", "r_center_of_pupil",
    "r_border_of_pupil_3", "r_border_of_pupil_midpoint_1", "r_border_of_pupil_12", "r_border_of_pupil_midpoint_4",
    "r_border_of_pupil_9", "r_border_of_pupil_midpoint_3", "r_border_of_pupil_6", "r_border_of_pupil_midpoint_2",
)
