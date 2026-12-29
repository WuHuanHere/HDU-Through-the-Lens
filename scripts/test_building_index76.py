"""Checks use only the private ledger and synthetic tags. No Blender required."""

import unittest

import building_index76 as index


class Item(dict):
    def __init__(self, name, **props):
        super().__init__(props)
        self.type, self.name = "MESH", name


class BuildingIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = index.records()

    def find(self, query):
        return index.matches(self.rows, query)

    def test_ledger(self):
        self.assertEqual(len(self.find("")), 94)
        self.assertEqual(len(self.find("未具名")), 31)
        for key, row in self.rows.items():
            self.assertEqual(self.find(key), [key])
            self.assertIn(key, self.find(row["title"]))
            self.assertTrue(row["reason"])

    def test_numbers(self):
        self.assertEqual(self.find("一教"), ["w502268385"])
        self.assertEqual(self.find("９ 教"), self.find("力行楼"))
        self.assertEqual(self.find("第十二教学楼"), ["w502268396"])
        self.assertEqual(self.find("8教"), self.find("信远楼"))
        self.assertEqual(len(self.find("4教")), 2)
        self.assertEqual(self.find("宿舍 2"), ["w512991385"])
        self.assertEqual(self.find("2号宿舍"), self.find("宿舍2"))
        self.assertEqual(len(self.find("宿舍12")), 2)
        self.assertEqual(len(self.find("宿舍12南")), 1)
        self.assertEqual(len(self.find("文一苑 服务")), 3)
        self.assertEqual(self.find("兰亭"), ["w649459022"])
        self.assertEqual(self.find("信义楼北廊"), ["w512993535"])
        self.assertEqual(self.find("西看台"), ["w547180569"])
        self.assertFalse(self.find("未知建筑"))

    def test_host_is_not_a_parcel(self):
        main = Item("信义楼", osm="w502268386", building_type="school")
        bridge = Item("北廊", osm="w512993535", building_type="link", host=main["osm"])
        yard = Item("庭院", host=main["osm"])
        extra = Item("附属", osm=main["osm"])
        light = Item("灯", host=main["osm"])
        light.type = "LIGHT"
        objects = [main, bridge, yard, light, extra, Item("信义楼外")]
        groups = index.groups(objects, self.rows, {})
        self.assertEqual(
            groups[main["osm"]], {"main": [main], "linked": [yard], "tag": [extra]}
        )
        self.assertEqual(groups[bridge["osm"]]["main"], [bridge])

    def test_collection_priority(self):
        library = "21 · 图书馆 | Library"
        arena = "22 · 体育馆 | Arena"
        roof = Item("独立屋顶")
        other = Item("同组异楼", osm="r7465404", building_type="arena")
        objects = [roof, other]
        groups = index.groups(objects, self.rows, {library: objects})
        self.assertEqual(groups["w502268388"]["linked"], [roof])
        self.assertEqual(groups["r7465404"]["main"], [other])
        with self.assertRaises(ValueError):
            index.groups(objects, self.rows, {library: objects, arena: [roof]})

    def test_pavilion_roof_and_plinth(self):
        uid = "w649459022"
        plinth = Item("兰亭 · 石基与坐凳", osm=uid, building_type="roof")
        roof = Item("兰亭 · 攒尖屋面与翘角")
        objects = [plinth, roof]
        groups = index.groups(
            objects, self.rows, {"23 · 兰亭春晓 | Orchid pavilion": objects}
        )
        self.assertEqual(groups[uid]["main"], [plinth])
        self.assertEqual(groups[uid]["linked"], [roof])

    def test_stand_excludes_track(self):
        chair = Item("西看台 · seatRed.152")
        chair.data = Item("西看台 · seatRed")
        track = Item("白线")
        track.data = Item("跑道")
        objects = [chair, track]
        groups = index.groups(objects, self.rows, {"38 · 体育 | Athletics": objects})
        self.assertEqual([o.name for o in groups["w547180569"]["linked"]], [chair.name])


if __name__ == "__main__":
    unittest.main()
