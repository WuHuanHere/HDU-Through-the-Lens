import bpy
from mathutils import Vector
from weather import apply, presets

proofs = {
    "Cover": ((3, -103, 38), (4.7, 69, 13.6), 42),
    "CoverLow": ((-21, -66, 10.6), (6, 24, 12.5), 32),
    "Canopy": ((95, 798, 2.25), (76, 838, 6.4), 32),
    "Vines": ((-64, 779.9, 1.59), (-29, 779.6, 1.83), 46),
    "Postgrad": ((2117, 591, 48), (2120, 720, 4), 36),
    "Lake": ((128, 26, 1.15), (23, 15, 10.6), 38),
    "Field": ((-272, 687, 3.1), (-325, 786, 5), 27),
    "FromNorth": ((5, 568, 87), (2, 212, -16), 41),
    "Gateway": ((-11, -52, 4.7), (7, 9, 10), 24),
    "Axis": ((2, -173, 82), (3, 145, 9), 40),
    "Tower": ((126, 40, 2.3), (9, 5, 10.2), 40),
    "Square": ((2, 254, 2.84), (2, 326, 7.2), 38),
    "Library": ((10, 441, 2.1), (3, 535, 23.8), 26),
    "Gym": ((-201, 528, 2.6), (-310, 528, 14), 23),
    "Windows": ((-42, 117, 3), (-78, 148, 10), 43),
    "Residence": ((14, 780, 3.5), (-73, 782, 7), 32),
    "West": ((31, 290, 2.5), (-62, 321, 10), 45),
}
from math import pi

from reel import cuts, total


def stage(s, camera, data):
    if data.get("edition", 0) >= 74:
        import library_views

        library_views.install(camera)
    if data.get("edition",0)>=70:
        import portraits
        portraits.install(camera, data["edition"])
    if data.get("edition", 0) >= 67:
        camera("StudySeat", (-6.64,445.16,1.534), (-9.95,447.58,1.001), 52)
        camera("GardenReaders", (14.2,412,24.1), (2,454,3.0), 26)
        camera("VineGate", (-66.7,779.89,1.441), (-42.3,779.65,1.715), 29)
        camera("VineRows", (-83,779.8,26.1), (-39,778.7,2.32), 28)
        if data.get("wenyi_bays"):
            from vine_views import cameras

            cameras(camera, data["wenyi_bays"])
        camera("StartBlock", (-255.45,731.463,.434), (-255.48,731.946,.072), 49)
        camera("TrackBend", (-278.239,681.97,5.55),(-257.09,710,1.49), 26)
        camera("FlightCover", (-25.8,-95.5,30.9), (4,33.2,12), 32)
    if data.get("edition", 0) >= 63:
        import lookdev

        lookdev.install(camera)
    if data.get("edition", 0) >= 58:
        camera("CrescentWest", (-195.11, 451.426, 2.69), (-168.422, 446.524, 8.402), 22)
        camera("RoundFlight", (-172.511, 462.535, 2.673), (-178.785, 451.932, 5.087), 26)
        camera("RoundTop", (-177.929, 449.053, 5.988), (-171.341, 459.136, 3.618), 24)
        camera("Sundial", (-219.318, 528.333, 45.781), (-123.33, 447.88, 15.742), 28)
        camera("WingNorth", (-191.314, 498.593, 1.739), (-180.136, 496.671, 10.566), 19)
        camera("SixDisk", (-187.492, 507.357, 17.411), (-180.439, 504.293, 18.036), 74)
        camera("SixLane", (-153.193, 421.036, 1.608), (-101.53, 419.844, 3.516), 33)
        camera("SixUnder", (-65.347, 419.986, 1.596), (-112.351, 419.678, 2.15), 23)
        camera("SixEast", (-34.69, 419.04, 1.699), (-73.245, 420.179, 9.102), 27)
        camera("SixNorth", (-103.72, 471.211, 1.681), (-134.69, 471.795, 4.106), 27)
        camera("SixRoof", (-54.134, 475.156, 76.036), (-131.95, 448.357, 14.531), 32)
        camera("SixReturn", (-29.328, 446.143, 1.73), (-62.703, 469.488, 11.087), 25)
    if data.get("edition", 0) >= 57:
        camera("DawnBloom", (-56.746, 289.573, 1.112), (-73.48, 301.11, 9.485), 16.818)
        camera("PetalStudy", (-57.131, 291.15, 1.395), (-58.076, 291.616, 1.259), 46)
    if data.get("edition", 0) >= 55:
        camera("Xinzhi", (-32.105, 319.727, 1.632), (-96.788, 322.541, 16.713), 24)
        camera("UpperGate", (-80.729, 324.217, 7.367), (-100.158, 325.014, 8.112), 26)
        camera("FourthSoffit", (-94.491, 329.468, 7.356), (-139.613, 325.883, 10.755), 26)
        camera("FourthCourt", (-130.21, 321.267, 1.612), (-113.211, 333.757, 13.945), 21)
        camera("RearWalk", (-171.636, 322.173, 1.688), (-120.396, 320.854, 5.253), 31)
        camera("FourthSky", (-104.871, 315.762, 63.162), (-131.947, 327.33, 23.339), 28)
        camera("FourthHigh", (-193.62, 400.851, 50.194), (-123.833, 335.877, 19.847), 25)
        camera("BladeDetail", (-75.673, 299.417, 23.313), (-88.983, 317.721, 22.334), 51)
        camera("LandingFour", (-64.412, 335.775, 3.925), (-91.814, 332.102, 9.547), 30)
        camera("Zigzag", (-63.111, 316.242, 6.273), (-89.793, 329.331, 12.785), 38)
        camera("AxialFourth", (-80.961, 317.157, 7.318), (16.129, 319.851, 7.137), 36)
    if data.get("edition", 0) >= 54:
        camera("GroveCross", (38.423, 327.063, 1.665), (89.276, 331.061, 3.036), 32)
        camera("GroveGate", (89.077, 331.33, 1.611), (37.317, 326.887, 2.375), 37)
        camera("GroveCut", (54.989, 345.771, 1.638), (52.607, 329.541, 1.604), 30.5)
    if data.get("edition", 0) >= 52:
        camera("ThirdWest", (20.174, 275.117, 3.653), (44.111, 275.519, 11.781), 24.95)
        camera("ThirdLanding", (35.125, 283.035, 1.636), (46.078, 275.411, 4.708), 27)
        camera("ThirdLobby", (45.941, 275.569, 4.264), (52.214, 275.619, 5.188), 25)
        camera("ThirdDoor", (29.811, 267.796, 7.820), (46.307, 274.712, 6.199), 31)
        camera("ThirdSign", (31.265, 232.552, 20.221), (41.022, 242.712, 22.514), 52)
        camera("ThirdEast", (140.471, 242.267, 17.494), (125.612, 246.931, 21.881), 39)
        camera("ThirdCove", (126.418, 274.671, 1.786), (62.731, 272.441, 9.151), 32)
        camera("ThirdSouth", (110.135, 215.348, 15.662), (80.455, 237.119, 14.869), 24)
        camera("ThirdRamp", (35.735, 250.784, 1.609), (45.924, 249.892, 1.954), 33)
        camera("Crescent", (122.18, 335.245, 7.741), (81.324, 295.621, 14.125), 29)
        camera("ThirdNorth", (90.847, 315.767, 1.622), (90.447, 304.895, 4.627), 23.471)
        camera("ThirdHigh", (151.123, 318.081, 58.648), (86.751, 270.719, 21.171), 30)
        camera("ThirdRoof", (114.769, 245.946, 35.316), (91.534, 256.672, 33.807), 45)
        camera("ThirdPlaza", (-8.417, 301.625, 4.795), (54.748, 271.375, 16.013), 33)
    if data.get("edition", 0) >= 51:
        camera("StarCourt", (-134.463, 153.631, 3.197), (-134.116, 158.951, 0.36), 24)
        camera("Racks", (-100.353, 177.653, 1.622), (-72.719, 180.26, 2.917), 25)
        camera("BikeAisle", (-73.91, 178.617, 1.663), (-100.619, 178.461, 2.137), 24.6)
        camera("IndoorPlate", (-62.891, 177.673, 1.633), (-62.861, 173.034, 4.552), 40)
        camera("Switchback", (-120.771, 170.063, 1.698), (-136.423, 164.112, 5.419), 27)
        camera("AnnexDisk", (-13.982, 128.712, 13.791), (-41.986, 141.772, 10.288), 33.42)
    if data.get("edition", 0) >= 50:
        camera("XinyiHall", (-39.11, 178.61, 1.596), (-62.711, 178.146, 4.885), 31)
        camera("UnderSouth", (-80.142, 171.432, 1.621), (-118.027, 171.041, 4.149), 28)
        camera("UnderNorth", (-84.894, 218.949, 1.614), (-122.614, 222.474, 4.009), 27.5)
        camera(
            "SecondBoard",
            (-62.71, 177.63, 2.362),
            (-62.889, 173.025, 4.704 if data["edition"] >= 51 else 4.3),
            44,
        )
        camera("SecondDisk", (-24.395, 149.271, 14.29), (-29.521, 141.613, 15.539), 53)
        camera("SecondAnnex", (-2.336, 141.113, 5.834), (-41.986, 141.772, 8.288), 23)
        camera("SecondRoof", (-130.927, 193.637, 21.296), (-124.291, 199.046, 19.685), 41)
        camera("CellWall", (-115.641, 126.978, 1.555), (-89.991, 139.347, 5.881), 30)
        camera("SecondWest", (-173.599, 141.943, 28.531), (-127.688, 195.566, 12.706), 30)
        camera("SecondNorth", (-98.576, 277.963, 13.423), (-106.779, 234.933, 11.486), 18)
        camera("WestFacade", (-136.271, 160.771, 1.794), (-132.463, 179.413, 7.414), 25)
        camera("SecondSky", (-51.544, 295.957, 96.723), (-98.784, 196.481, 4.781), 29)
    if data.get("edition", 0) >= 49:
        camera("ShadeWalk", (-25.723, 185.087, 1.609), (-32.251, 217.128, 1.78), 34)
        camera("GardenBank", (21.428, 200.89, 1.477), (3.178, 208.257, 0.78), 35)
        camera("Florist", (20.87, 223.459, 1.457), (25.45, 229.601, 0.354), 46)
        camera("RillReturn", (16.425, 306.944, 31.974), (2.186, 215.262, 2.214), 41)
        camera("RillCycling", (-29.17, 215.95, 1.58), (-31.811, 210.937, 1.003), 39)
    if data.get("edition", 0) >= 48:
        camera("Rill", (30.356, 170.748, 1.583), (24.932, 199.81, 1.773), 33)
        camera("Jet", (21.336, 183.117, 1.56), (22.551, 185.016, 0.955), 48)
        camera("NorthRill", (-20.563, 282.433, 1.623), (-16.166, 240.116, 1.683), 39)
        camera("OverPool", (29.591, 188.733, 1.548), (11.453, 188.066, 2.59), 31)
        camera("RillWest", (-24.171, 259.335, 1.59), (-10.061, 233.23, 1.452), 37)
        camera("LowSpan", (24.933, 225.029, -0.124), (24.216, 238.833, 0.374), 37)
        camera("Hello", (2.661, 177.009, 1.58), (2.293, 192.44, 1.653), 41)
        camera("FacingSouth", (3.289, 282.063, 12.128), (2.133, 201.114, 3.342), 32)
        camera("SouthTrees", (2.516, 124.351, 1.671), (2.174, 168.11, 3.217), 31)
        camera("Promenade", (-26.41, 150.43, 3.116), (-20.343, 187.274, 2.391), 34)
        camera("GardenAerial", (15.328, 101.285, 76.101), (1.158, 221.683, 0), 38)
    if data.get("edition", 0) >= 47:
        camera("Iron", (94.41, 173.454, 0.537), (93.5, 174.918, 0.078), 47)
        camera("Blade", (166.353, 450.976, 0.73), (166.123, 452.124, 0.54), 68)
        camera("Flush", (166.491, 451.404, 0.853), (166.123, 452.3, 0.59), 73)
        camera("LeafWalk", (-88.276, 620.183, 2.614), (-82.719, 625.113, 6.154), 50)
        camera("ShadeSteps", (91.24, 180.209, 1.463), (90.89, 184.641, 2.046), 35)
        camera("OneChannel", (15.176, 162.577, 3.22), (36.641, 198.63, 0.77), 30)
    if data.get("edition", 0) >= 45:
        camera("OneDriveN", (142.666, 188.671, 1.534), (127.391, 189.167, 3.629), 30)
        camera("OneDriveS", (119.657, 145.041, 1.587), (102.671, 144.919, 4.881), 30)
        camera("OneShade", (114.521, 171.222, 1.605), (95.672, 177.42, 3.116), 26)
        camera("OneWheel", (39.158, 179.51, 1.713), (44.751, 184.408, 2.216), 22)
        camera("OneRow", (35.421, 174.291, 1.714), (34.967, 208.111, 3.809), 27)
        camera("OneGlass", (45.791, 172.826, 4.559), (50.365, 175.775, 5.783), 43)
    if data.get("edition", 0) >= 44:
        from faculty_basis import world

        def near(label, loc, aim, focal):
            camera(label, (*world(*loc[:2]), loc[2]), (*world(*aim[:2]), aim[2]), focal)

        near("OneBoard", (144.983, 203.655, 19.93), (135.018, 203.58, 20.443), 76)
        near("OnePool", (19.471, 175.753, 2.01), (51.414, 175.865, 12.791), 27)
        near("OneDoor", (40.522, 173.429, 3.16), (50.22, 176.43, 5.496), 33)
        near("OneHall", (55.10, 176.69, 1.596), (78.309, 176.329, 1.862), 22)
        near("OneCourt", (87.795, 173.093, 1.655), (105.921, 173.532, 4.639), 25)
        near("OneBridge", (106.601, 167.805, 6.082), (106.033, 184.321, 6.736), 26)
        near("OneLane", (140.037, 169.034, 1.595), (121.614, 180.16, 7.69), 21)
        near("OneScreen", (91.591, 119.273, 1.718), (86.449, 143.601, 9.362), 27)
        near("OneSouth", (51.631, 116.2, 5.796), (59.829, 136.198, 8.269), 23)
        near("OneRoof", (135.2, 237.05, 49.605), (82.199, 178.927, 14.947), 26)
        near("OneBack", (86.414, 231.989, 1.809), (91.21, 209.409, 11.247), 24)
    if data.get("edition", 0) >= 41:
        camera("ShopWalk", (162.643, 446.846, 1.563), (158.846, 444.725, 4.335), 20)
        camera("ReturnLane", (188.432, 515.552, 1.599), (173.474, 518.83, 1.379), 25)
        camera("Cloister", (85.218, 470.427, 1.811), (95.422, 453.446, 8.117), 24)
        camera("BookSide", (152.865, 458.635, 1.606), (127.916, 466.836, 5.487), 29)
        camera("AirWell", (141.473, 492.815, 9.613), (129.67, 488.811, 7.883), 21)
    if data.get("edition", 0) >= 40:
        camera("Jinsha", (232.223, 483.185, 60.449), (207.575, 449.182, 33.315), 26.4375)
        camera("Junction", (162.118, 391.624, 12.843), (174.137, 410.281, 0.711), 26)
        camera("MorningCycle", (164.022, 451.815, 1.399), (167.778, 467.862, 1.118), 34)
        camera("SeatLane", (171.262, 442.373, 1.596), (176.235, 488.857, 4.134), 35)
        camera("Sidepath", (171.353, 486.172, 1.516), (158.724, 491.58, 4.692), 22)
        camera("Span", (114.057, 464.925, 1.71), (128.723, 467.198, 2.362), 25)
        camera("UpperSpan", (122.496, 467.741, 5.639), (123.293, 454.732, 5.724), 31)
        camera("Cuttings", (181.764, 450.663, 0.885), (180.921, 451.469, 0.693), 43)
        camera("Hedge", (166.322, 449.213, 0.764), (166.118, 452.162, 0.562), 34)
    if data.get("edition", 0) >= 39:
        camera("NoSeven", (166.316, 503.597, 16.127), (157.963, 503.355, 16.419), 67)
        camera("BookShop", (164.884, 442.772, 2.648), (158.853, 444.907, 5.005), 31)
        camera("Press", (173.195, 444.654, 3.394), (154.694, 445.063, 5.571), 22)
        camera("RoundEnd", (172.613, 466.059, 15.988), (145.112, 450.611, 7.993), 32)
        camera("WestEntry", (46.655, 465.371, 1.713), (61.119, 466.752, 2.15), 22)
        camera("Passage", (56.028, 466.241, 1.663), (79.472, 466.736, 1.982), 22)
        camera("Through", (133.571, 466.763, 1.63), (111.274, 466.773, 3.106), 22)
        camera("Well", (129.702, 493.561, 2.804), (150.051, 494.302, 9.287), 19)
        camera("NorthFace", (172.933, 494.057, 4.605), (157.848, 493.503, 7.545), 21)
        camera("Balustrade", (162.393, 489.672, 6.043), (158.706, 493.831, 5.123), 23)
        camera("WestReturn", (24.675, 514.63, 33.142), (71.188, 469.814, 12.863), 36)
        camera("CampusNE", (170.447, 535.118, 42.118), (111.583, 475.714, 13.224), 31)
    if data.get("edition", 0) >= 38:
        camera("AcrossCourt", (212.892, 506.254, 1.517), (222.682, 512.421, 0.701), 36)
        camera("Sedan", (80.239, 565.517, 1.106), (78.497, 570.401, 0.762), 34)
        camera("RoofPlant", (267.511, 529.62, 19.421), (266.361, 540.084, 14.928), 26)
        camera("Columns", (248.66, 594.22, 1.612), (270.471, 594.455, 2.131), 24)
        camera("Stalls", (230.57, 516.741, 1.34), (221.918, 511.627, 0.841), 41)
    if data.get("edition", 0) >= 37:
        camera("Turn", (258.18, 516.62, 2.181), (249.921, 526.684, 2.573), 26)
        camera("Vault", (252.96, 521.37, 1.663), (251.875, 524.79, 1.438), 19)
        camera("Bentgrass", (228.616, 500.151, -0.316), (235.43, 508.834, -0.052), 39)
        camera("YouthLane", (205.76, 506.72, 1.574), (194.861, 514.41, 2.09), 25)
    if data.get("edition", 0) >= 36:
        camera("Youth", (216.894, 489.63, 1.163), (232.112, 533.586, 6.58), 24)
        camera("FanSteps", (231.14, 515.118, 1.693), (233.027, 535.12, 4.73), 23)
        camera("GrassStand", (219.584, 530.237, 12.119), (234.114, 485.623, -3.86), 26)
        camera("Parade", (199.721, 478.763, 6.223), (235.42, 500.11, 3.083), 23)
        camera("WestPortal", (199.251, 509.118, 1.733), (190.997, 516.702, 3.164), 19)
        camera("BlueRoof", (343.717, 627.546, 76.48), (250.117, 550.373, 9.744), 32)
        camera("RampEast", (275.207, 498.794, 3.59), (265.612, 524.28, 7.661), 23)
        camera("ServiceNorth", (238.127, 607.941, 5.185), (240.18, 584.898, 6.891), 20)
        camera("GateStone", (207.17, 515.412, 1.733), (206.641, 521.52, 1.341), 31)
        camera("YouthReturn", (229.51, 538.921, 4.671), (229.616, 494.615, 5.849), 24)
    if data.get("edition", 0) >= 35:
        camera("ClinicBoard", (84.889, 573.452, 3.039), (86.612, 576.661, 3.802), 31)
        camera("MailInside", (148.332, 579.372, 1.913), (156.688, 576.421, 1.569), 13)
        camera("ClinicRoof", (72.403, 568.216, 24.972), (84.661, 588.983, 12.376), 36)
    if data.get("edition", 0) >= 34:
        camera("Postal", (160.041, 578.116, 1.673), (151.383, 578.91, 2.46), 32)
        camera("PostType", (154.491, 578.245, 3.507), (151.409, 578.801, 3.797), 48)
        camera("Hospital", (78.11, 559.009, 1.534), (85.785, 578.921, 4.877), 23)
        camera("MailReturn", (148.861, 579.344, 1.975), (156.68, 577.656, 2.146), 22)
        camera("EastReturn", (183.494, 606.486, 24.833), (142.635, 587.63, 8.452), 28)
        camera("ClinicWard", (79.674, 567.804, 1.723), (84.916, 577.287, 3.006), 28)
    if data.get("edition", 0) >= 33:
        camera("Zhiyuan", (-7.11, 113.105, 3.841), (4.119, 125.486, 1.627), 24)
        camera("TwinCrossings", (38.48, 103.152, 88.78), (1.58, 108.73, 0), 34)
        camera("Serving", (130.823, 641.394, 1.656), (128.842, 654.137, 3.028), 24)
    if data.get("edition", 0) >= 32:
        camera("Meihua", (117.768, 627.805, 4.119), (125.372, 652.298, 6.036), 27)
        camera("MeihuaType", (125.77, 634.262, 12.87), (128.832, 653.228, 13.477), 35)
        camera("ServiceWest", (88.921, 642.66, 4.961), (94.533, 671.135, 7.184), 22)
        camera("Collectors", (85.498, 668.714, 38.13), (122.674, 675.177, 12.636), 23)
        camera("WenyiOne", (-121.893, 629.415, 12.245), (-163.706, 667.611, 8.227), 29)
        camera("Portico", (-142.024, 660.192, 1.667), (-146.178, 671.194, 3.187), 21)
        camera("CanteenBack", (-210.341, 735.272, 21.776), (-171.676, 695.471, 10.354), 24)
    if data.get("edition", 0) >= 31:
        camera("RampJoin", (-638.133, 520.33, 110.6), (-650.787, 616.214, 0.14), 33)
        camera("TreeMedian", (-1.817, -45.81, 3.662), (2.529, -7.43, 3.809), 28)
    if data.get("edition", 0) >= 30:
        camera("Xinyuan", (-50.11, 451.8, 48.23), (-134.2, 585.4, 7.519), 44)
        camera("Depot", (-97.31, 559.77, 2.522), (-96.81, 589.51, 4.14), 30)
        camera(
            "CoachScript",
            (-107.1, 570.199, 4.742),
            (-98.15, 585.521, 5.199),
            37 if data["edition"] == 30 else 22,
        )
        camera("XinyuanCourt", (-77.36, 533.76, 65.851), (-148.76, 586.7, 9.577), 43)
        camera("Faculty8", (-125.08, 555.71, 1.7), (-116.871, 579.31, 5.763), 28)
        camera("CoachRoof", (-76.131, 550.12, 17.472), (-107.619, 586.87, 10.33), 32)
        camera("XinyuanRear", (-188.7, 629.193, 16.6), (-141.15, 599.34, 8.95), 31)
    if data.get("edition", 0) >= 29:
        camera("UrbanNorth", (-22.318, 485.74, 84.62), (-345, 1437.62, 39.25), 39)
        camera("HorizonWest", (-80, 505.7, 124.92), (-1305.7, 356.89, 41.75), 38)
        camera("HorizonSouth", (-40.4, 402.05, 97.613), (149, -501.6, 15.28), 41)
        camera("UrbanEast", (1822, 447.2, 169.68), (2108.7, 749.84, 21.234), 41)
    if data.get("edition", 0) >= 28:
        camera("Broadcast", (-157.49, 600.737, 55.03), (-410, 1143, 74.991), 113)
        camera("StudioTower", (-504.7, 1022.7, 87.1), (-406, 1147, 67.5), 38)
        camera("Beyond", (-240.18, 454.71, 67.81), (-254.61, 903.105, 28.97), 66)
        camera("Wenze", (539.6, -214.44, 81.48), (632, -7.27, 15.066), 42)
        camera("EastQuarter", (1926.851, 684.9, 95.24), (2116.32, 739.7, 36.35), 29)
        camera("District", (424.3, -403.8, 197.58), (36.0, 505.733, 14.6), 31)
    if data.get("edition", 0) >= 26:
        camera("LeafStreet", (-70, 623.21, 1.73), (-114, 625.16, 4.76), 38)
        camera("SlowLane", (-105.9, 628.09, 1.672), (-133, 628.36, 2.73), 28)
        camera("Autumn", (-23.7, 597.31, 27.34), (-122.48, 627.31, 8.483), 61)
        camera("Crosswalk", (-142.61, 614.96, 1.713), (-132.272, 636.592, 4.525), 25)
        camera("AutumnBack", (-192.319, 620.712, 13.322), (-98.511, 624.43, 6.279), 38)
        camera("Shopside", (45.4, 631.19, 1.785), (78.8, 633.37, 3.241), 27)
    if data.get("edition", 0) >= 25:
        camera("RoofWater", (181.0, 750.0, 36.5), (181.6, 798.6, 18.22), 39)
        camera("HighStair", (132, 846, 43.7), (170, 881, 46.6), 31)
        camera("TopFloor", (199, 839, 60.1), (201, 882, 54.7), 38)
        camera("GCluster", (2169, 520, 75.5), (2114, 700, 26.71), 32)
        camera("GReverse", (2036, 822.5, 62.2), (2122, 696, 27.4), 26)
        camera("GStreet", (2116, 677, 1.73), (2087, 732, 13.87), 26)
    if data.get("edition", 0) >= 24:
        camera("NorthStreet", (-48.2, 591.2, 35.18), (-98.8, 645.87, 16.608), 38)
        camera("Wing4", (-64.91, 620.72, 15.223), (-71.82, 651.003, 14.77), 32)
        camera("Rank2", (58.331, 592.704, 18.38), (58.822, 642.02, 10.911), 34)
        camera("Drying", (-86.117, 634.62, 15.36), (-89.29, 638.146, 14.91), 34)
        camera("Overtile", (-54.146, 613.45, 45.227), (-94.62, 651.33, 22.726), 38)
        camera("Eaves4", (-98.73, 615.831, 23.413), (-98.652, 641.724, 18.298), 41)
        camera("HighReturn", (114.9, 774.3, 42.83), (202.691, 877.599, 33.48), 54)
        camera("BlueLane", (-102.48, 621.27, 1.688), (-83.18, 639.14, 7.47), 28)
    if data.get("edition", 0) >= 23:
        camera("QuietDoor", (2.19, 509.6, 1.719), (3, 527.811, 7.07), 24)
        camera("Chiselled", (-6.46, 516.613, 12.839), (2.1, 528.15, 14.21), 34)
        camera("RoofDeck", (32.384, 571.598, 24.832), (4.306, 559.692, 18.459), 29)
        camera("NorthNotch", (5.72, 587.65, 36.79), (3.11, 560.88, 36.114), 32)
        camera("Librarian", (37.88, 537.472, 34.63), (22.59, 548.177, 34.854), 35)
        camera("Oculus", (10.66, 509.352, 45.4), (3.4, 527.8, 48.317), 45)
        camera("RoofEast", (50.541, 594.21, 77.15), (1.851, 544.799, 33.775), 30)

    if data.get("edition", 0) >= 21:
        if data.get("edition", 0) >= 22:
            camera("Basin", (2.422, 311.653, 2.825), (2.751, 320.893, 3.28), 21)
            camera("Bronze", (16.71, 309.84, 17.46), (2.34, 319.642, 17.34), 51)
            camera("Evening", (11.96, 283.741, 10.69), (2.595, 319.796, 10.45), 29)
            camera("AlongBridge", (-4.888, 285.23, 1.673), (-5.079, 304.507, 0.932), 28)
        else:
            camera("Basin", (-4.37, 316.319, 2.83), (4.74, 321.43, 3.86), 23)
        camera("Mosaic", (4.42, 302.02, 1.688), (2.46, 310.714, 1.597), 32)
        camera("StepsNorth", (-5.16, 353.56, 1.793), (2.18, 319.31, 8.43), 31)
        camera("Ring", (2.25, 312.547, 2.84), (2.519, 319.316, 17.95), 31)
        camera("Crossings", (35.32, 347.861, 41.265), (2.45, 319.82, 2.643), 27)
    if data.get("edition", 0) >= 20:
        camera("Monolith", (2.745, 34.55, 1.253), (2.456, 48.339, 1.271), 48)
        camera("RedInk", (-1.34, 42.95, 1.161), (2.11, 48.342, 1.447), 59)
        camera("ReverseRock", (-5.56, 58.841, 2.171), (2.426, 48.195, 1.284), 39)
        camera("Parterre", (-26.14, 38.799, 23.462), (1.2, 98, 1.36), 36)
        camera("Welcome", (2.67, 16.95, 1.446), (2.5, 48.343, 2.993), 36)
    detail = data.get("edition", 0) >= 18
    if detail:
        camera("Slope", (234.06, 51.71, 49.46), (183.59, 108, 3.08), 29)
        camera("Balcony", (-85.24, 631.36, 10.35), (-89.2, 638, 9.21), 30)
        camera("Forum", (23.94, 289.09, 1.89), (2.45, 320, 10.13), 28)
        if data.get("edition", 0) >= 19:
            camera("Interval", (6.4, 478.2, 1.87), (1, 513, 5.463), 40)
            if data.get("edition", 0) >= 55:
                camera("LetterLine", (-63.342, 303.867, 7.962), (-74.14, 303.867, 7.962), 39)
                camera("LetterRake", (-69.418, 298.767, 7.113), (-74.148, 301.397, 7.861), 55)
            else:
                camera("LetterLine", (-27.0, 296.38, 5.59), (-39.14, 296.38, 5.59), 37)
                camera("LetterRake", (-34.52, 290.6, 4.56), (-39.14, 293.45, 5.54), 55)
        else:
            camera("Interval", (-7.1, 480, 2.17), (1, 513, 4.46), 44)
        camera("Between", (7.8, 492.48, 1.47), (-1.87, 505.2, 1.68), 43)
        camera("Threshold", (-0.14, -27.95, 1.53), (-0.44, 4, 2.15), 45)
        camera("Parked", (-9.82, 498, 1.53), (-18.55, 504.32, 1.07), 43)
    if data.get("edition", 0) >= 17:
        if not detail:
            camera("Forum", (22.8, 293.42, 2.018), (2.45, 320, 8.53), 31)
        camera("Carving", (12.15, 315.9, 12.58), (6.050, 317.92, 11.816), 35)
        camera("GardenSteps", (-21.6, 310.08, 2.306), (-72.83, 319.16, 10.67), 23)
        camera("LanTing", (203.69, 95.41, 6.27), (190.36, 97.58, 7.36), 34)
        camera("Eaves", (189.83, 97.55, 6.51), (193, 98, 7.88), 17)
        if not detail:
            camera("Slope", (256, 53.1, 42.6), (170, 115, 7.5), 39)
        camera("HillPath", (179.5, 101.52, 5.14), (190.30, 97.6, 6.84), 25)
        if not detail:
            camera("Balcony", (-90.48, 630.89, 9.23), (-94.7, 638, 10.21), 34)
    if data.get("edition", 0) >= 16:
        camera("House4", (-70.7, 593, 20.8), (-95, 645, 10.29), 30)
        camera("FlatEast", (133, 716, 36), (204, 739, 11.21), 39)
        camera("Tower32", (150, 777, 48), (204, 887, 31.14), 35)
        if data.get("edition", 0) < 17:
            camera("Balcony", (-90, 625, 8.92), (-98, 639, 10.19), 48)
        if data.get("edition", 0) >= 55:
            camera("HallType", (-60.351, 298.354, 5.318), (-74.141, 303.149, 7.462), 40)
        else:
            camera("HallType", (-24.65, 290.34, 3.83), (-39.11, 296.26, 5.336), 40)
        camera("WenyiRoof", (-133.7, 617.7, 37.7), (-89, 677.14, 7.11), 33)
    if data.get("edition", 0) >= 14:
        camera("Nameplate", (39.3, -19.08, 14.65), (36.95, 1.53, 14.85), 36)
        camera("ArenaType", (-243.52, 526.06, 5.9), (-266.7, 527.28, 10.422), 49)
        if data.get("edition", 0) >= 23:
            camera("LibraryType", (-1.57, 506.784, 9.315), (3, 528.108, 14.224), 47)
        else:
            camera("LibraryType", (-2.5, 500, 7.86), (3, 520.4, 13.23), 51)
        camera("Crest", (39.1, -11.6, 23.1), (34.47, 3.49, 23.32), 79)
        camera("Sail", (51, -21.4, 14.47), (33.92, 3.05, 18.05), 31)
        camera("ArrivalWalk", (3.71, -26.4, 1.62), (4.48, 14, 6.72), 19)
        camera("Truss", (-5.23, 9.3, 1.68), (27.8, 4.3, 5.83), 24)
    if data.get("forecourt"):
        camera("ReadingCorner", (-27, 493, 2.25), (3, 533, 19), 23)
        camera("ArenaStairs", (-213, 529, 1.6), (-311, 529, 20), 26)
        camera("Planters", (24, 292, 1.73), (-3, 316, 8.36), 22)
    if data.get("facilities"):
        camera("Swim", (-318, 849, 46), (-384, 785, 6), 31)
        camera("SwimInside", (-376, 744, 2.15), (-386, 781, 3.8), 22)
        camera("Towers", (-297, 733, 51), (-312, 889, 18), 36)
    if data.get("edition", 0) >= 62:
        camera("WestTouchline", (-280.378, 688.582, 7.735), (-336, 760, 3.91), 30)
        camera("WestPress", (-302, 730, 3.068), (-356, 754.88, 5.012), 35)
        camera("WestCircuit", (-274.62, 686.24, 44.46), (-312.51, 768.52, 4.87), 26)
        camera("WestBanner", (-331.547, 771.014, 4.915), (-357.52, 754.814, 5.177), 42)
        camera("WestNorth", (-289.11, 853.34, 15.052), (-339.125, 748.751, 4.553), 32)
        camera("WestGate", (-386.26, 665.401, 6.46), (-358, 704.5, 6.25), 30)
        camera("WestAisle", (-354.777, 718.314, 4.236), (-343.77, 748.45, 2.235), 25)
        camera("WestPost", (-300.08, 702.845, 1.63), (-300.14, 710.119, 1.482), 26)
        camera("EastPost", (406.98, 417.475, 24.011), (397.31, 507, 4.691), 26)
        camera("Courts", (-272.735, 265.616, 1.798), (-262.598, 271.746, 2.889), 25)
        camera("Racquet", (-336.74, 135.173, 1.683), (-330.114, 155.453, 1.266), 32)
        camera("RainHall", (-214.423, 443.617, 28.137), (-249, 386.1, 5.243), 30)
        camera("EastEleven", (421.686, 355.964, 21.516), (406.774, 353.217, 20.625), 51)
        camera("EastEnd", (418.368, 285.632, 21.851), (405.303, 288.332, 20.625), 45)
    if data.get("edition", 0) >= 60:
        camera("StairTurn", (-74.464, 462.603, 5.059), (-73.378, 459.571, 5.559), 22)
        camera("HighStreet", (-124.213, 462.719, 5.942), (-124.074, 485.928, 6.087), 29)
        if data.get("edition", 0) >= 61:
            camera("SixReturnRoof", (-83.32, 476.157, 26.31), (-74.686, 462.61, 3.02), 41)
            camera("EastGate", (298.961, 347.617, 1.627), (299.446, 375.662, 4.813), 24)
            camera("EastGateBack", (299.52, 383.91, 1.713), (299.421, 363.2, 4.117), 23)
            camera("EastGallery", (203.812, 337.47, 4.611), (206.561, 350.126, 13.492), 17)
            camera("EastFlight", (286.068, 335.116, 1.667), (286, 368, 6.117), 28)
            camera("EastSlate", (168.64, 318.937, 28.42), (230.156, 354.758, 12.243), 26)
            camera("EastSouth", (179.185, 239.411, 28.271), (223.25, 288.29, 18.087), 38)
            camera("EastBack", (385.3, 441.547, 57.754), (320, 348, 12.643), 36)
            camera("EastSchool", (212.742, 326.15, 48.055), (326.673, 322.644, 12.575), 32)
            camera("EastNumber", (169.364, 345.677, 21.364), (183.306, 352.125, 22.997), 62)
            camera("EastTen", (165.002, 294.24, 19.673), (180.05, 292.5, 20.651), 58)
            camera(
                "EastNine",
                (298.348, 318.441, 15.732) if data["edition"] >= 62 else (295.848, 311.413, 8.861),
                (326, 293.46, 10.471),
                30,
            )
            camera("EastGateRoof", (339.441, 310.708, 44.707), (298.947, 363.473, 30.221), 37)
        else:
            camera("SixReturnRoof", (-83.342, 477.327, 13.472), (-73.892, 462.577, 4.746), 39)
    for title, args in proofs.items():
        if title == "Axis" and data.get("edition", 0) >= 60:
            args = ((1.96, -106, 68), (3, 153, 9), 38)
        if title == "Postgrad" and data.get("edition", 0) >= 25:
            args = ((2117, 567, 62), (2120, 709, 19), 28)
        camera(title, *args)
    import json
    from pathlib import Path

    fit = Path(__file__).resolve().parents[1] / "data/metadata/camera-fit.json"
    for title, values in json.loads(fit.read_text()).items():
        cam = camera(title, *values["camera"])
        cam["basis"] = "Photographic alignment estimate, not EXIF or survey"
        cam["median_px_at_800w"] = values["check_median_px"]
    if data.get("edition", 0) >= 12:
        from studies import models

        for structure in models(data["edition"]).values():
            if data["edition"] < structure.get("since", 12):
                continue
            for name, record in structure["cameras"].items():
                cam = camera(name, *record["camera"])
                cam.rotation_euler.rotate_axis("Z", record.get("roll", 0))
                cam.data.sensor_fit = "HORIZONTAL"
                cam.data.shift_x = record.get("shift_x", 0)
                cam.data.shift_y = record.get("shift_y", 0)
                cam["photo_size"] = record["dimensions"]
                cam["reference"] = record["reference"]
                cam["validation_median_px"] = record["review_median"]
    s.camera = s.objects["Axis"]
    if not data.get("walk"):
        apply(s, "sun")
        return
    s.frame_start = 1
    s.frame_end = total
    s["walk_start"] = 1101
    s["walk_end"] = 1100 + data["walk"][-1][0]
    prefs = bpy.context.preferences.edit
    prefs.keyframe_new_interpolation_type = "LINEAR"

    def bind(title, frame, cam):
        m = s.timeline_markers.new(title, frame=frame)
        m.camera = cam

    for title, key, first, last, mm, p, a, q, b in cuts():
        cam = camera(title, p, a, mm)
        cam["weather"] = key
        cam["cut_in"] = first
        cam["cut_out"] = last
        bind(title, first, cam)
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 6.3
        cam.data.dof.aperture_blades = 9
        for frame, p0, p1 in [(first, p, a), (last, q, b)]:
            v = Vector(p1) - Vector(p0)
            cam.location = p0
            cam.rotation_euler = v.to_track_quat("-Z", "Y").to_euler("XYZ", cam.rotation_euler)
            cam.keyframe_insert("location", frame=frame)
            cam.keyframe_insert("rotation_euler", frame=frame)
            cam.data.dof.focus_distance = v.length
            cam.data.dof.keyframe_insert("focus_distance", frame=frame)
            apply(s, key, frame)
    for ix, key in enumerate(presets, 1001):
        bind(key, ix, s.objects["Axis"])
        apply(s, key, ix)
    if data.get("edition", 0) >= 12:
        # Assign to the actual rain swatch. Markers don't change Scene.camera until frame_set.
        s.objects["Rain"].constraints[0].target = s.objects["Axis"]
    cam = camera("Long walk", data["walk"][0][1], (3, 42, 1.8), 24)
    bind("South to Wenyi", 1101, cam)
    apply(s, "sun", 1101)
    for f, p, angle in data["walk"]:
        cam.location = p
        cam.rotation_euler = (pi / 2 + 0.026, 0, angle)
        cam.keyframe_insert("location", frame=1100 + f)
        cam.keyframe_insert("rotation_euler", frame=1100 + f)
    s.frame_set(1)
    s.camera = s.objects["01 Arrival"]
