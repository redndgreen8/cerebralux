// CerebraLux v1.0 Parametric Mechanical Parts (OpenSCAD)
// Set `part` to "baseplate", "spoilholder", or "stereotaxic_adapter".
// All dimensions in millimeters (mm).

part = "baseplate"; // ["baseplate", "spoilholder", "stereotaxic_adapter"]
$fn = 64;

// --- Baseplate HB_B10 Parameters (12.22 x 9.01 x 4.58 mm envelope) ---
body_w = 7.03;
body_l = 9.01;
body_r = 0.60;
flange_h = 2.68;
boss_h = 1.90;            // Total height = flange_h + boss_h = 4.58 mm
boss_l = 7.01;

ear_x = 4.31;             // Magnet center-to-center = 8.62 mm
ear_r = 1.80;             // Total width = 2 * (4.31 + 1.80) = 12.22 mm
magnet_d = 1.61;          // 1/16" magnet pocket
magnet_depth = 0.50;

cavity_w = 5.01;
lead_slot_l = 7.01;
lead_slot_depth = 0.80;
led_pocket_l = 4.99;
led_pocket_depth = 1.30;

ferrule_cbore_d = 2.08;
ferrule_bore_h = 2.09;
ferrule_inner_d = 1.28;   // Slip-fit for 1.25-1.27 mm zirconia ferrule
ferrule_x = cavity_w/2 - 1.75;      // +0.755 mm
ferrule_y = led_pocket_l/2 - 2.00;  // +0.495 mm

module rounded_rect_2d(w, l, r) {
    offset(r = r) square([w - 2*r, l - 2*r], center = true);
}

module hb_b10_top_profile_2d(clearance = 0) {
    union() {
        rounded_rect_2d(body_w + 2*clearance, body_l + 2*clearance, body_r);
        translate([-ear_x, 0]) circle(r = ear_r + clearance);
        translate([ ear_x, 0]) circle(r = ear_r + clearance);
        square([ear_x * 2, (ear_r + clearance) * 2], center = true);
    }
}

module baseplate_hb_b10() {
    difference() {
        union() {
            // Lower boss (z = 0 .. boss_h)
            linear_extrude(height = boss_h)
                rounded_rect_2d(body_w, boss_l, body_r);
            // Upper flange with ears (z = boss_h .. boss_h + flange_h)
            translate([0, 0, boss_h])
                linear_extrude(height = flange_h)
                    hb_b10_top_profile_2d(0);
        }
        // Lead recesses (depth 0.80 from top)
        translate([0, 0, boss_h + flange_h - lead_slot_depth])
            linear_extrude(height = lead_slot_depth + 0.1)
                square([cavity_w, lead_slot_l], center = true);

        // Central LED pocket (depth 1.30 from top)
        translate([0, 0, boss_h + flange_h - led_pocket_depth])
            linear_extrude(height = led_pocket_depth + 0.1)
                square([cavity_w, led_pocket_l], center = true);

        // Alignment magnet pockets (Ø1.61 x 0.50 from top)
        for (sx = [-ear_x, ear_x]) {
            translate([sx, 0, boss_h + flange_h - magnet_depth])
                cylinder(d = magnet_d, h = magnet_depth + 0.1);
        }

        // Ferrule through-hole
        translate([ferrule_x, ferrule_y, -0.1])
            cylinder(d = ferrule_inner_d, h = boss_h + flange_h + 0.2);

        // Ferrule bottom counterbore (Ø2.08 x 2.09)
        translate([ferrule_x, ferrule_y, -0.1])
            cylinder(d = ferrule_cbore_d, h = ferrule_bore_h + 0.1);
    }
}

module spoilholder() {
    sh_w = 29.97;
    sh_l = 64.97;
    sh_h = 12.70;
    difference() {
        translate([-sh_w/2, -sh_l/2, 0]) cube([sh_w, sh_l, sh_h]);
        // Center inverted HB_B10 pocket
        translate([0, 0, sh_h - 2.75])
            linear_extrude(height = 2.85)
                hb_b10_top_profile_2d(0.08);
        // Bed mounting holes
        for (sy = [-20, 20])
            translate([0, sy, -0.1]) cylinder(d = 5.5, h = sh_h + 0.2);
    }
}

module stereotaxic_adapter() {
    cap_h = 4.0;
    key_h = 1.0;
    shaft_d = 6.35;
    shaft_h = 18.0;
    difference() {
        union() {
            translate([0, 0, key_h])
                linear_extrude(height = cap_h)
                    rounded_rect_2d(12.22, 9.01, 1.5);
            // Alignment key for LED pocket
            linear_extrude(height = key_h)
                square([4.85, 4.85], center = true);
            // Kopf 1766-AP mounting post
            translate([0, 0, key_h + cap_h])
                cylinder(d = shaft_d, h = shaft_h);
        }
        for (sx = [-ear_x, ear_x])
            translate([sx, 0, key_h - 0.1]) cylinder(d = magnet_d, h = 1.1);
    }
}

if (part == "baseplate") {
    baseplate_hb_b10();
} else if (part == "spoilholder") {
    spoilholder();
} else if (part == "stereotaxic_adapter") {
    stereotaxic_adapter();
}
