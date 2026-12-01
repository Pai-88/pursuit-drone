union() {
  difference() {
    import("/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/quatrefoil_r3_assembled_cfd_fixed.stl");
    union() {
      translate([40.305087, 40.305087, -1.0]) difference() { cylinder(r = 9.0, h = 3.9, $fn = 360); translate([0, 0, -1]) cylinder(r = 6.80, h = 6, $fn = 360); }
      translate([-40.305087, 40.305087, -1.0]) difference() { cylinder(r = 9.0, h = 3.9, $fn = 360); translate([0, 0, -1]) cylinder(r = 6.80, h = 6, $fn = 360); }
      translate([-40.305087, -40.305087, -1.0]) difference() { cylinder(r = 9.0, h = 3.9, $fn = 360); translate([0, 0, -1]) cylinder(r = 6.80, h = 6, $fn = 360); }
      translate([40.305087, -40.305087, -1.0]) difference() { cylinder(r = 9.0, h = 3.9, $fn = 360); translate([0, 0, -1]) cylinder(r = 6.80, h = 6, $fn = 360); }
    }
  }
    import("/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/hub_r5_1.stl");
    import("/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/hub_r5_2.stl");
    import("/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/hub_r5_3.stl");
    import("/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/build/fc/hub_r5_4.stl");

}
