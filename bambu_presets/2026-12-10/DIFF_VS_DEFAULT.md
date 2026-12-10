# 내 프리셋 vs Bambu 기본값 (2026-12-10)

`python ../tools/diff_vs_default.py <json>` 로 생성. P1S 가 쓰는 Direct Drive Standard 칸 기준. 다른 값만 표시.

### 2026-12-03 외벽느림  (기본: 0.20mm Standard @BBL X1C)

| 키 | 기본값 | 내 값 |
|---|---|---|
| `brim_type` | (기본 미지정) | **outer_only** |
| `brim_width` | 5 | **9** |
| `enable_support` | 0 | **1** |
| `initial_layer_infill_speed` | 105 | **60** |
| `initial_layer_speed` | 50 | **25** |
| `inner_wall_speed` | 300 | **200** |
| `ironing_type` | no ironing | **top** |
| `outer_wall_acceleration` | 5000 | **2000** |
| `outer_wall_speed` | 200 | **100** |
| `precise_outer_wall` | (기본 미지정) | **1** |
| `reduce_crossing_wall` | 0 | **1** |
| `reduce_infill_retraction` | 1 | **0** |
| `skeleton_infill_density` | 15% | **5%** |
| `skin_infill_density` | 15% | **5%** |
| `sparse_infill_pattern` | grid | **gyroid** |
| `support_threshold_angle` | 30 | **45** |
| `top_shell_layers` | 5 | **6** |
| `top_surface_speed` | 200 | **120** |
| `wall_generator` | classic | **arachne** |
| `wall_loops` | 2 | **5** |
| `xy_hole_compensation` | 0 | **0.1** |

### Bambu PLA Basic @BBL P1S 0.4 nozzle - 복사  (기본: Bambu PLA Basic @BBL P1S 0.4 nozzle)

| 키 | 기본값 | 내 값 |
|---|---|---|
| `additional_cooling_fan_speed` | 70 | **100** |
| `close_fan_the_first_x_layers` | 1 | **3** |
| `filament_z_hop` | (기본 미지정) | **0.4** |
| `filament_z_hop_types` | (기본 미지정) | **Spiral Lift** |
| `nozzle_temperature` | 220 | **210** |
| `nozzle_temperature_initial_layer` | 220 | **210** |
| `textured_plate_temp` | 55 | **60** |
| `textured_plate_temp_initial_layer` | 55 | **60** |
