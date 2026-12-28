extends Node

## 全局游戏数据：完整承接《红狼历险记》世界设定、武器/装备/敌人/赏金首数值体系

const WORLD_SIZE := 640.0
const HALF_WORLD := WORLD_SIZE*.5
const TRAVEL_LIMIT:=HALF_WORLD-18.
const START:=Vector2(-125.,22.)
const WATER_CENTER := Vector2(-115.0, -75.0)
const WATER_RADIUS := Vector2(62.0, 42.0)

const QUARRY:=Vector2(263.,-87.)
const COLLAPSE:=Vector2(-141.,203.31)
const COLLAPSE_RADII:=Vector2(13.78,9.564)

const POI := {
	"lado": { "name": "拉多镇", "pos": Vector2(-150.0, 85.0), "radius": 44.0, "height": 4.0, "desc": "荒野西部的起点集镇" },
	"quay": { "name": "断潮港", "pos": Vector2(-256,34.2), "radius": 26.0, "desc": "回收船搁浅的旧货运码头" },
	"oasis": { "name": "绿洲湖畔", "pos": Vector2(-115.0, -75.0), "radius": 58.0, "height": 0.6, "desc": "东岸有一座航标塔。沿取水管上的栈桥就能进去，电源在北岸变电所。" },
	"camp": { "name": "拾荒者营地", "pos": Vector2(-25.0, 20.0), "radius": 24.0, "height": 6.5, "desc": "旧加油站改成了食堂。绕过红色加油机，进门能吃碗热的。" },
	"pass": { "name": "东山口 · 巨炮阵地", "pos": Vector2(105.0, -25.0), "radius": 34.0, "height": 8.0, "desc": "赏金首「巨炮」盘踞的要塞山口" },
	"bobu": { "name": "波布镇", "pos": Vector2(175.0, 65.0), "radius": 40.0, "height": 5.5, "desc": "东部荒野商旅据点" },
	"desert": { "name": "红沙大荒漠", "pos": Vector2(110.0, 175.0), "radius": 75.0, "height": 3.5, "desc": "满载补给的车队在盐滩上失踪了。沙鲨会循着发动机的震动追过来。" },
	"works": { "name": "北岸电厂家属区", "pos": Vector2(-41.,-178.), "radius": 37., "height": 7.46, "desc":"从旧加油站往北沿东堤走，灌木丛里还能看见电厂的家属楼。" },
	"terminal": {"name":"灰谷东站","pos":Vector2(188.,-96.),"radius":32.,"height":6.76,"desc":"穿过山口继续向东。高架桥断了，最后一列车还停在矿坑边的站台。"},
	"oldcity":{"name":"灰港旧城","pos":Vector2(-166.,203.),"radius":47.,"height":8.72,"desc":"从拉多西门沿海崖往南。顺着电车轨道走，能看见旧邮局的铜穹顶。"},
	"airfield":{"name":"折岩迫降场","pos":Vector2(224.61,76.78),"radius":16.,"desc":"穿过波布东门双油罐，岩壁下是当年最后一架货运飞机。尾舱的跳板还连着地面。"},
	"fort":{"name":"东北匪帮据点","pos":Vector2(179.5,-240.),"height":4.783,"radius":39.,"desc":"沿灰谷东站门前的公路向北。两座粮仓之间的铁门上，留着许多炮弹打出来的浅坑。"},
	"solar":{"name":"赤沙镜场","pos":Vector2(218.725,240.385),"height":6.217,"radius":36.,"desc":"盐滩东南，顺着反光的碎镜找那座白塔。控制室在二楼，门开在朝西的那面墙上。"},
	"soundings":{"name":"西海听潮台","pos":Vector2(-286.3,-69.734),"radius":14.,"desc":"断潮港往北，盐滩外有座旧海况站。游到朝岸的黄梯，值班室里还能给航道灯送电。"},
	"petrel":{"name":"黑石湾 · 海燕号","pos":Vector2(-281.48,-261.017),"radius":20.,"desc":"过北岸电厂，沿白杨林下的干河道往西。海湾里有艘搁浅的勘测潜艇，朝岸那侧挂着黄梯。"},
	"ferry":{"name":"西岬渡口","pos":Vector2(-260.5,203.31),"radius":15.,"desc":"灰港电车道向西穿过海岬。下车走北侧的铁梯，客轮驾驶台的值班钟还在。"},
}

# Chainage and finished road elevation share the same surveyed control points.
const ROAD_GRADES := [
	[Vector3(-142.25,4,86.5), Vector3(-115.8,4,86.12), Vector3(-108.81,4,81.58), Vector3(-95.0,4.49,58.0), Vector3(-25.0,6.5,20.0), Vector3(42.0,8.96,-5.0), Vector3(105.0,8,-25.0)],
	[Vector3(105.0,8,-25.0), Vector3(115.0,8,-14.25), Vector3(145,7.26,18), Vector3(161.18,5.5,44.762), Vector3(171.88,5.5,63.63)],
	[Vector3(-142.25,4,86.5), Vector3(-145.7,4,79.9), Vector3(-149.65,4,74.85), Vector3(-149.6,4,50.0), Vector3(-132.0,10.8,21.0), Vector3(-115.0,1.18,-35.0)],
	[Vector3(171.88,5.5,63.63), Vector3(163.47,5.5,72.075), Vector3(156.94,5.5,88.671), Vector3(142.0,7.41,125.0), Vector3(110.0,4.17,175.0)],
	[Vector3(-142.25,4,86.5), Vector3(-151.61,4,86.75), Vector3(-170.17,4,85.11), Vector3(-189,4,83.74), Vector3(-214,5.87,69), Vector3(-243,3.42,37), Vector3(-254,2.24,34)],
	[Vector3(-25.,6.5,20.),Vector3(-5.4,6.5,8.),Vector3(-9.,6.27,-21.),Vector3(-29.,5.42,-62.),Vector3(-25.,5.06,-102.),Vector3(-38.,7.46,-135.),Vector3(-41.,7.46,-161.),Vector3(-41.,7.46,-178.)],
	[Vector3(105.,8.,-25.),Vector3(121.4,8.,-30.084),Vector3(146.,7.264,-37.71),Vector3(166.,6.61,-43.52),Vector3(181.,6.312,-57.4),Vector3(188.,6.76,-75.),Vector3(188.,6.76,-96.)],
	[Vector3(171.88,5.5,63.63),Vector3(181.868,5.5,66.172),Vector3(205.06,5.5,66.172),Vector3(214.492,5.5,66.632),Vector3(219.314,5.5,68.761)],
	[Vector3(-189.,4.,83.74),Vector3(-202.11,5.28,102.82),Vector3(-202.41,6.89,123.727),Vector3(-193.71,8.04,140.971),Vector3(-174.667,8.72,148.603),Vector3(-166.,8.72,159.142),Vector3(-166.,8.72,203.)],
	[Vector3(188.,6.76,-96.),Vector3(188.,6.76,-123.702),Vector3(192.373,4.146,-140.197),Vector3(199.166,3.193,-156.794),Vector3(196.383,3.784,-168.511),Vector3(182.851,4.353,-180.163),Vector3(179.5,4.783,-187.136),Vector3(179.5,4.783,-195.529)],
]
# A sand track follows the drainage between dunes. Keep it off the paved
# network so the salt pan remains open for the shark and loose under tires.
const SALT_TRAIL:=[
	Vector3(110.,4.061,175.),Vector3(113.68,4.061,181.272),Vector3(119.736,4.061,185.161),
	Vector3(130.213,4.061,186.596),Vector3(139.,4.09,189.4),
	Vector3(145.678,4.91,195.731),Vector3(155.,6.61,204.93),Vector3(162.873,6.786,208.745),
	Vector3(172.927,5.24,213.493),Vector3(181.83,5.056,217.95),Vector3(186.,5.839,220.),
	Vector3(191.17,6.81,226.648),Vector3(195.37,6.119,232.801),Vector3(197.63,5.917,234.966),
	Vector3(205.227,6.217,237.101),Vector3(218.725,6.217,240.385)]
var salt_track:=PackedVector2Array()
var roads: Array[PackedVector2Array]=[]

func _init() -> void:
	# The editor reads project.godot before its first import. Bind the
	# shipped font only when the game starts and the font data exists.
	var typeface:Font=load("res://assets/fonts/NotoSansCJKsc-Regular.otf")
	ThemeDB.fallback_font=typeface
	ThemeDB.get_default_theme().default_font=typeface
	for p:Vector3 in SALT_TRAIL:salt_track.append(Vector2(p.x,p.z))
	for line in ROAD_GRADES:
		var path:=PackedVector2Array()
		for p in line:
			path.append(Vector2(p.x,p.z))
		roads.append(path)

const RARITY_COLOR := [
	Color("#d8d8d8"),
	Color("#5fb8ff"),
	Color("#d08cff"),
	Color("#ffb030"),
]

const GUNS := {
	"g88": { "speed": 125.0, "name": "88mm 战车炮", "atk": 180, "ammo": 16, "cd": 1.35, "splash": 5.0, "price": 0, "rarity": 0, "desc": "红狼战车原装主炮，重型穿甲爆破弹。" },
	"g105": { "speed": 156.0, "name": "105mm 加农炮", "atk": 320, "ammo": 18, "cd": 1.45, "splash": 6.0, "price": 1200, "rarity": 1, "desc": "拉多镇最均衡的重炮，威力与溅射兼备。" },
	"g125": { "speed": 192.0, "name": "125mm 滑膛炮", "atk": 480, "ammo": 20, "cd": 1.55, "splash": 6.5, "price": 3800, "rarity": 2, "desc": "高初速穿甲滑膛炮，专克重甲赏金首。" },
	"howitzer": { "speed": 85.0, "name": "150mm 巨炮榴弹", "atk": 760, "ammo": 14, "cd": 2.0, "splash": 8.5, "price": 0, "rarity": 2, "desc": "击毁东山口巨炮缴获的超重型主炮。" },
	"rail_t": { "speed": 310.0, "name": "电磁轨道炮", "atk": 1050, "ammo": 16, "cd": 1.6, "splash": 5.5, "price": 8500, "rarity": 3, "desc": "旧时代黑科技，超高速电磁弹丸。" },
}

const MGS := {
	"m77": { "name": "7.7mm 航向机枪", "atk": 14, "cd": 0.14, "price": 0, "rarity": 0, "desc": "弹药无限，清杂兵与压制火力。" },
	"vulcan": { "name": "火神旋转机炮", "atk": 22, "cd": 0.10, "price": 900, "rarity": 1, "desc": "六管旋转机炮，射速惊人。" },
	"twin": { "name": "双联重机炮", "atk": 34, "cd": 0.11, "price": 2600, "rarity": 2, "desc": "大口径穿甲弹幕。" },
}

const SES := {
	"rocket": { "name": "红狼三联火箭", "atk": 185, "cnt": 3, "ammo": 4, "cd": 2.4, "splash": 5.0, "price": 0, "rarity": 0, "desc": "三连装追踪火箭，自动锁定敌方目标。" },
	"swarm": { "name": "蜂群导弹巢", "atk": 175, "cnt": 5, "ammo": 5, "cd": 2.2, "splash": 4.5, "price": 3800, "rarity": 2, "desc": "五发齐射追踪导弹，覆盖整片战场。" },
	"nuke": { "name": "战术核弹头", "atk": 1800, "cnt": 1, "ammo": 2, "cd": 4.0, "splash": 14.0, "price": 9500, "rarity": 3, "desc": "大破坏时代遗留的战术核弹。" },
}

const HAND_WPNS := {
	"revolver": { "ammo": 6, "reload": 1.78, "velocity": 165., "kick": 0.041, "name": "左轮手枪", "atk": 28, "cd": 0.34, "price": 0, "rarity": 0, "desc": "红狼的老伙计，六发转轮永不卡壳。" },
	"shotgun": { "ammo": 5, "reload": 2.03, "velocity": 144., "kick": 0.068, "name": "荒野霰弹枪", "atk": 78, "cd": 0.55, "price": 450, "rarity": 1, "desc": "近距离爆发惊人。" },
	"rifle": { "ammo": 24, "reload": 1.51, "velocity": 246., "kick": 0.023, "name": "突击步枪", "atk": 52, "cd": 0.14, "price": 1600, "rarity": 1, "desc": "荒野猎人标准配置。" },
	"rail_p": { "ammo": 8, "reload": 2.21, "velocity": 427., "kick": 0.044, "name": "便携电磁步枪", "atk": 260, "cd": 0.95, "price": 6800, "rarity": 3, "desc": "单兵电磁加速步枪。" },
}

const ENEMIES := {
	"ant": { "name": "沙漠巨蚁", "hp": 85, "atk": 14, "exp": 16, "gold": 28, "speed": 7.0, "radius": 1.3, "boss": false, "color": Color("#6e2418") },
	"drone": { "name": "侦察无人机", "hp": 70, "atk": 16, "exp": 22, "gold": 42, "speed": 9.0, "radius": 1.1, "boss": false, "fly": 5.0, "color": Color("#384452") },
	"raider": { "name": "荒野武装车", "hp": 220, "atk": 26, "exp": 48, "gold": 95, "speed": 10.5, "radius": 2.0, "boss": false, "color": Color("#4a3a2a") },
	"cannon": { "name": "赏金首 · 巨炮", "hp": 1700, "atk": 45, "exp": 420, "gold": 3000, "speed": 0.0, "radius": 4.8, "boss": true, "color": Color("#2b2e33") },
	"mane": {"name":"赏金首 · 黑鬃", "hp":2000, "atk":120, "exp":0, "gold":12000, "speed":7.3, "radius":3.21, "boss":true, "color":Color("#37292a")},
	"shark": {"name":"赏金首 · 沙鲨", "hp":2140, "atk":76, "exp":560, "gold":4800, "speed":21.8, "radius":2.32, "boss":true, "color":Color("#516269")},
}

var pad:DriverPad
var prefs:=preload("res://scripts/preferences.gd").new()
var gold: int = 1200
var kills: int = 0
var hero_lv: int = 18
var hero_exp: int = 0
var hero_hp: int = 210
var hero_mhp: int = 210
var tank_sp: int = 400
var tank_msp: int = 400
var boost: float = 100.0
var boost_max: float = 100.0

const CATALOG := {"gun":GUNS,"mg":MGS,"se":SES,"hand":HAND_WPNS}
## Enamel, chassis primer, stencil colours and application. Order matches
## the six coupons above the paint bench in the motor shed.
const COATS:={
	"red":["铁锈红","原厂烤漆","#99382b","#692e27","#99382b","#692e27",0],
	"pine":["北岸松林","三色斑纹","#555e39","#3b4133","#252d21","#917d4a",1],
	"dune":["盐海沙丘","沙色条带","#c79859","#826542","#784634","#dbbe82",2],
	"navy":["灰港船坞","舰艇折线","#3e7080","#314459","#193c4c","#9eaca5",3],
	"lime":["矿山石灰","越冬刷白","#d3cbb7","#78766e","#6b6962","#424749",4],
	"coal":["夜班列车","黑钢红边","#363d40","#842f22","#363d40","#842f22",0]
}
const SLOT_NAMES := {"gun":"主炮","mg":"副炮","se":"特装","hand":"随身"}
var equipped := {"gun":"g88","mg":"m77","se":"rocket","hand":"revolver"}
# 每件武器的余弹随武器保存。机枪没有弹数上限。
var inventory := {"gun":{"g88":GUNS.g88.ammo},"mg":{"m77":-1},"se":{"rocket":SES.rocket.ammo},"hand":{"revolver":HAND_WPNS.revolver.ammo}}
var gun_ammo:int:
	get: return inventory.gun[equipped.gun]
	set(value): inventory.gun[equipped.gun]=value
var se_ammo:int:
	get: return inventory.se[equipped.se]
	set(value): inventory.se[equipped.se]=value
var hand_ammo:int:
	get: return inventory.hand[equipped.hand]
	set(value): inventory.hand[equipped.hand]=value

const OFFERS:={"foundry":{"armor":90},"shop_item":{"capsule":25,"armor":150},"souk":{"capsule":18},"inn":{"night":30}}
var capsules: int = 5
var ampoules:=0
var armor_packs: int = 2
var flags := {}

var in_tank: bool = true
var weapon_drawn: bool = false
var time_of_day: float = 10.8 # 晴朗上午（对齐参考图光影）
var weather_index: int = 0
const WEATHERS := ["晴朗", "金色落霞", "薄雾", "沙暴", "阴雨"]

signal stats_changed
signal banner_requested(title: String, subtitle: String, color: Color)
signal toast_requested(msg: String)

func get_gun() -> Dictionary:
	return GUNS[equipped.gun]

func get_mg() -> Dictionary:
	return MGS[equipped.mg]

func get_se() -> Dictionary:
	return SES[equipped.se]

func get_hand_wpn() -> Dictionary:
	return HAND_WPNS[equipped.hand]

func acquire(kind:String,id:String) -> void:
	if inventory[kind].has(id):return
	inventory[kind][id]=CATALOG[kind][id].get("ammo",-1)

func equip(kind:String,id:String) -> void:
	if not inventory[kind].has(id):return
	equipped[kind]=id
	stats_changed.emit()

func purchase(kind:String,id:String) -> bool:
	var price:int=CATALOG[kind][id].price
	if inventory[kind].has(id) or price>gold:return false
	gold-=price
	acquire(kind,id)
	equip(kind,id)
	return true

func pay_at_counter(shop:String,id:String)->bool:
	if not OFFERS.has(shop) or not OFFERS[shop].has(id):return false
	var price:int=OFFERS[shop][id]
	if shop=="foundry" and id=="armor" and flags.get("ore")=="carried":
		flags.ore="spent"
		price=0
	if price>gold:return false
	gold-=price
	match id:
		"capsule":capsules+=1
		"armor":armor_packs+=1
		"night":
			time_of_day=7.
			resupply_full()
			return true
	notify_stats()
	return true

func refill_tank() -> void:
	for kind in ["se","gun"]:
		for id in inventory[kind]:
			inventory[kind][id]=CATALOG[kind][id].ammo
	stats_changed.emit()

func add_exp(amount: int) -> void:
	hero_exp += amount
	var need := 40 + (hero_lv - 18) * 28
	while hero_exp >= need:
		hero_exp -= need
		hero_lv += 1
		hero_mhp += 16
		hero_hp = hero_mhp
		emit_signal("banner_requested", "等 级 提 升", "红狼达到 Lv %d · 最大HP %d" % [hero_lv, hero_mhp], Color("#ffd050"))
		need = 40 + (hero_lv - 18) * 28
	emit_signal("stats_changed")

func resupply_full() -> void:
	hero_hp = hero_mhp
	tank_sp = tank_msp
	boost = boost_max
	for id in inventory.hand:
		inventory.hand[id]=HAND_WPNS[id].ammo
	refill_tank()

func toast(message:String)->void:
	toast_requested.emit(message)

func notify_stats() -> void:
	emit_signal("stats_changed")
