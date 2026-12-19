-- Представление калибра патрона
CREATE VIEW Caliber_view AS
SELECT
    caliber_id,
    caliber_wid,
    caliber_len,
    caliber_wid || '/' || caliber_len AS caliber_name -- Весь VIEW нужен только чтобы нормально выводить полное название калибра, избежав проблем парсинга и нормализации
FROM Caliber;

CREATE VIEW Cartridge_case_view AS
SELECT
    cc.cartridge_case_id AS cartridge_case_id,
    man.manufacturer_name AS case_manufacturer,
    man.manufacturer_link AS case_manufacturer_link,
    cal_v.caliber_name AS case_caliber,
    bps.bps_type AS case_primer_slot,
    cc.case_model AS case_model,
    cc.case_length AS case_length,
    cc.case_width AS case_width,
    cc.case_material AS case_material,
    cc.case_weight AS case_weight,
    cc.case_cost AS case_cost
FROM cartridge_case cc
JOIN manufacturer man ON man.manufacturer_id = cc.case_manufacturer_id
JOIN caliber_view cal_v ON cal_v.caliber_id = cc.case_caliber_id
JOIN book_primer_slot bps ON bps.book_primer_slot_id = cc.case_primer_slot_id;

CREATE VIEW Primer_view AS
SELECT
    primer.primer_id AS primer_id,
    man.manufacturer_name AS prim_manufacturer,
    man.manufacturer_link AS prim_manufacturer_link,
    bps.bps_type AS prim_slot_type,
    primer.prim_model AS prim_model,
    primer.prim_power AS prim_power,
    primer.prim_weight AS prim_weight,
    primer.prim_cost AS prim_cost
FROM primer
JOIN manufacturer man ON man.manufacturer_id = primer.prim_manufacturer_id
JOIN book_primer_slot bps ON bps.book_primer_slot_id = primer.prim_slot_type;

CREATE VIEW Wad_n_cup_view AS
SELECT
    wc.wad_n_cup_id AS wad_n_cup_id,
    man.manufacturer_name AS wad_manufacturer,
    man.manufacturer_link AS wad_manufacturer_link,
    cal_v.caliber_name AS wad_caliber,
    wc.wad_model AS wad_model,
    wc.wad_type AS wad_type,
    wc.wad_weight AS wad_weight,
    wc.wad_cost AS wad_cost
FROM wad_n_cup wc
JOIN manufacturer man ON man.manufacturer_id = wc.wad_manufacturer_id
JOIN caliber_view cal_v ON cal_v.caliber_id = wc.wad_caliber_id;

CREATE VIEW Projectile_view AS
SELECT
    pro.projectile_id AS projectile_id,
    man.manufacturer_name AS proj_manufacturer,
    man.manufacturer_link AS proj_manufacturer_link,
    cal_v.caliber_name AS proj_caliber,
    pro.proj_model AS proj_model,
    pro.proj_type AS proj_type,
    pro.proj_weight AS proj_weight,
    pro.proj_cost AS proj_cost
FROM projectile pro
JOIN manufacturer man ON man.manufacturer_id = pro.proj_manufacturer_id
JOIN caliber_view cal_v ON cal_v.caliber_id = pro.proj_caliber_id;

CREATE VIEW Powder_view AS
SELECT
    po.powder_id AS powder_id,
    man.manufacturer_name AS powd_manufacturer,
    man.manufacturer_link AS powd_manufacturer_link,
    po.powd_model AS powd_model,
    po.powd_density AS powd_density,
    po.powd_cost AS powd_cost
FROM powder po
JOIN manufacturer man ON man.manufacturer_id = po.powd_manufacturer_id;

CREATE VIEW Ammo_build_view AS
SELECT
    ab.build_id                  AS build_id,
    ab.build_name                AS build_name,
    ab.build_author_id           AS build_author_id,
    u.user_nickname              AS build_author_nickname,
    cal_v.caliber_name           AS build_caliber,
    ab.build_cartridge_case_id   AS build_cartridge_case_id,
    cc_v.case_model              AS build_case_model,
    cc_v.case_material           AS build_case_type,
    ab.build_projectile_id       AS build_projectile_id,
    pro.proj_model               AS build_proj_model,
    pro.proj_type                AS build_proj_type,
    ab.build_powder_id           AS build_powder_id,
    po.powd_model                AS build_powd_model,
    ab.build_primer_id           AS build_primer_id,
    pr_v.prim_model              AS build_prim_model,
    pr_v.prim_slot_type          AS build_prim_type,
    ab.build_wad_or_wadcup_id    AS build_wad_or_wadcup_id,
    wc_v_wadcup.wad_model        AS build_wad_or_wadcup_model,
    wc_v_wadcup.wad_type         AS build_wad_or_wadcup_type,
    ab.build_cup_id              AS build_cup_id,
    wc_v_cup.wad_model           AS build_cup_model,
    wc_v_cup.wad_type            AS build_cup_type,
    ab.build_powder_height       AS build_powder_height,
    ab.build_weight              AS build_weight,
    ab.build_cost                AS build_cost
FROM ammo_build ab
JOIN users u ON u.user_id = ab.build_author_id
JOIN caliber_view cal_v ON cal_v.caliber_id = ab.build_caliber_id
JOIN cartridge_case_view cc_v ON cc_v.cartridge_case_id = ab.build_cartridge_case_id
JOIN projectile pro ON pro.projectile_id = ab.build_projectile_id
JOIN powder po ON po.powder_id = ab.build_powder_id
JOIN primer_view pr_v ON pr_v.primer_id = ab.build_primer_id
JOIN wad_n_cup_view wc_v_wadcup ON wc_v_wadcup.wad_n_cup_id = ab.build_wad_or_wadcup_id
LEFT JOIN wad_n_cup_view wc_v_cup ON wc_v_cup.wad_n_cup_id = ab.build_cup_id;
