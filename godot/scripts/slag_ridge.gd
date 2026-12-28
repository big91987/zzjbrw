extends RefCounted

## Datum for the old ore line. +X points up to the smelter, +Z runs along
## the bed of the dry gorge. Ground and hanging cars use the same survey.
const ORIGIN:=Vector3(-115.201,4.,121.329)
const YAW:=-PI/6.
const RUN:=111.684
const RISE:=36.72
const DECK:=4.392
const SUPPORTS:=[0.,29.73,78.61,RUN]

static func grid(x:float,z:float)->Vector2:
	return Vector2(x-ORIGIN.x,z-ORIGIN.z).rotated(YAW)

static func outside(x:float,z:float)->bool:
	return x< -135. or x>51. or z<58. or z>272.

static func river(z:float)->float:
	return 53.92+6.431*sin(.077*z+.39)+2.92*cos(z*.159)+.027*z

static func platform(p:Vector2)->float:
	var west:=(p-Vector2(-2.637,.89)).abs()-Vector2(13.613,9.32)
	var east:=(p-Vector2(RUN+7.417,2.735)).abs()-Vector2(13.906,13.175)
	return minf(maxf(west.x,west.y),maxf(east.x,east.y))

# First UV channel of the terrain. Distance is signed so the washed
# channel stays continuous between vertices on opposite banks.
static func sediment(p:Vector2)->Vector2:
	var ore:=smoothstep(14.3,34.82,p.x)*(1.-smoothstep(132.,156.,p.x))*(1.-smoothstep(53.,79.,absf(p.y)))
	return Vector2(ore,p.x-river(p.y))

static func line_height(x:float)->float:
	var i:=0 if x<SUPPORTS[1] else (1 if x<SUPPORTS[2] else 2)
	var left:float=SUPPORTS[i]
	var right:float=SUPPORTS[i+1]
	# A small sag between saddles. The constant is the ratio w/(2H).
	return DECK+x*RISE/RUN-.003832*(x-left)*(right-x)

static func shape(x:float,z:float,raw:float,coarse:float,stone:float)->float:
	var p:=grid(x,z)
	var u:=p.x
	var v:=p.y
	var belt:=smoothstep(-135.,-109.5,x)*(1.-smoothstep(24.,51.,x))*smoothstep(58.,97.,z)*(1.-smoothstep(238.,272.,z))
	belt*=1.-smoothstep(62.,95.,absf(v))
	var skew:=7.74*coarse+2.97*stone+1.372*sin(u*.281+v*.117)
	# A tilted bed of slate cut by two narrow washes spills towards the town.
	var west:=Vector2((u-32.+skew)/24.,(v+11.)/68.).length()
	var ridge:=(1.-smoothstep(.177,1.19,west))*(6.17+3.117*stone+3.69*coarse)
	var scarp:=u+skew+v*.11+3.174*cos(v*.122)
	var layer:=floorf(scarp*.167)+smoothstep(.53,.839,fposmod(scarp*.167,1.))
	var h:=raw+ridge+smoothstep(8.,34.,u)*(1.-smoothstep(32.,47.,u))*(layer-5.)*1.783
	var foot:=Vector2((u-102.+skew)/52.34,(v-2.14+coarse*7.42)/65.31).length()
	var face:=Vector2((u-114.31+skew)/31.43,(v-1.107+skew)/47.41).length()
	var lifts:=clampf((1.453-face)*3.926,.0,3.625)
	var bench:=floorf(lifts)+smoothstep(.511,.936,fposmod(lifts,1.))
	var peak:=13.9+coarse*8.11+stone*3.917+bench*7.77
	var spur:=Vector2((u-89.+skew)/22.79,(v+31.-skew)/21.43).length()
	var point:=Vector2((u-106.+skew)/28.,(v-36.+skew)/23.).length()
	peak+=maxf(1.-smoothstep(.1,.93,spur),1.-smoothstep(.0,1.,point))*(13.+coarse*6.41)
	h=lerpf(h,maxf(h,peak),1.-smoothstep(.651,1.24,foot))
	# Repeated flash floods leave alternating shelves, not a smooth V.
	var channel:=absf(u-river(v)-1.17*stone)
	var cut:=2.431+.00272*absf(v)+stone*.467+coarse*.286
	var apron:=smoothstep(3.6,10.,channel)*2.718
	var d:=channel+stone*2.141+.36*skew
	var bank:=smoothstep(6.82,11.16,d)*2.84+smoothstep(12.2,14.12,d)*3.147
	h=lerpf(cut+apron+bank,h,smoothstep(12.38,21.81,d))
	h=lerpf(raw,h,belt)
	var at:=platform(p)
	var pad:=ORIGIN.y+(RISE if u>RUN*.5 else .0)
	h=lerpf(pad,h,smoothstep(.284,10.82,at))
	if absf(v)<15. and u>=0 and u<=RUN:
		# Clear both cabins as they approach the upper landing. The grade
		# changes beneath the station but the foundations remain level.
		var clearance:=ORIGIN.y+line_height(u)-2.453
		h=lerpf(h,minf(h,clearance),1.-smoothstep(5.577,12.44,absf(v)))
	return h

static func clear_run(x:float,z:float,gap:float)->bool:
	if outside(x,z):return false
	var q:=grid(x,z)
	if platform(q)<gap:return true
	return absf(q.y)<66. and absf(q.x-river(q.y))<3.94+gap

static func outwash(world:WorldBuilder,gravel:Array,shale:Array,brush:Array,thorns:Array,petals:Array)->void:
	var rng:=RandomNumberGenerator.new()
	rng.seed=581774
	# After a flood the outside bend accumulates fans of plate-like iron
	# shale. Keep the inner strip and the working yards free of obstacles.
	for i in 668:
		var z:=rng.randf_range(-62.417,65.732)
		var side:=1. if i%2 else -1.
		var from_stream:=i<193
		var u:=river(z)+rng.randf_range(4.08,12.94)*side if from_stream else rng.randf_range(10.21,143.774)
		var q:=Vector2(u,z)
		if platform(q)<.161:continue
		var site:=ORIGIN+Vector3(u,.0,z).rotated(Vector3.UP,YAW)
		if site.x< -123. or site.z<78.:continue
		var rd:=world.road_distance(site.x,site.z)
		if rd<4.051:continue
		var moisture:=world.noise_detail.get_noise_2d(site.x*2.08,site.z*2.08)
		var dry:=smoothstep(-.36,.26,moisture)
		var contour:=world.normal_at(site.x,site.z)
		var damp:=from_stream or (contour.y>.917 and dry<.61)
		if not from_stream and contour.y>.96 and not damp and i%3!=0:continue
		var fan:=rng.randf_range(1.74,6.631)
		var yaw:=rng.randf_range(-PI,PI)
		for j in rng.randi_range(6,19):
			var d:=sqrt(rng.randf())
			var offset:=Vector2.from_angle(rng.randf()*TAU)*d*fan
			if from_stream:offset=Vector2(offset.x*.438,offset.y).rotated(-YAW)
			var p:=Vector2(site.x,site.z)+offset
			if clear_run(p.x,p.y,.627) or (rd-d*fan<3.721 and world.road_distance(p.x,p.y)<3.721):continue
			var at:=Vector3(p.x,world.height_at(p.x,p.y),p.y)
			var n:=world.normal_at(p.x,p.y,.214)
			if n.y<.712:continue
			var heading:=yaw+rng.randf_range(-1.537,1.537)
			if damp and n.y>.784 and j%4!=0:
				var stem:=world._align_to_normal(n.lerp(Vector3.UP,.704),heading)
				var sc:=rng.randf_range(.523,1.778)*(1.064-.429*d)
				var clump:=Transform3D(stem.scaled(Vector3.ONE*sc),at-Vector3.UP*.052*sc)
				if j%7==1 and dry<.421:
					petals.append(clump)
				elif j%3==1:
					brush.append(clump)
				else:
					thorns.append(clump)
				continue
			var sz:=rng.randf_range(.111,1.397)*(1.086-d*.876)*smoothstep(.683,.937,n.y)
			var pose:=world._align_to_normal(n,heading)
			if j%2==0 or sz<.21:
				world.Landforms.scatter(gravel,at,pose,minf(.681,sz*.871))
			else:
				pose=pose.scaled_local(Vector3(1.14,rng.randf_range(.452,1.043),.833)*sz)
				shale[(i+j)%3].append(Transform3D(pose,at-n*.097*sz))
