extends SkeletonModifier3D

## Two-bone reach used both for the driver's contacts and the workers'
## hand grips. Targets and bend directions are in skeleton space.
var skeleton:Skeleton3D

func _limb(parts:Array,side:String)->Dictionary:
	var a:int=skeleton.find_bone(parts[0]+side)
	var b:int=skeleton.find_bone(parts[1]+side)
	var c:int=skeleton.find_bone(parts[2]+side)
	return {"a":a,"b":b,"c":c,"upper":skeleton.get_bone_rest(b).origin.length(),"lower":skeleton.get_bone_rest(c).origin.length()}

func _solve(limb:Dictionary,target:Vector3,pole:Vector3,balance:float=1.)->float:
	var start:=skeleton.get_bone_global_pose(limb.a)
	var joint:=skeleton.get_bone_global_pose(limb.b)
	var end:=skeleton.get_bone_global_pose(limb.c)
	var delta:=end.origin.lerp(target,balance)-start.origin
	var reach:=delta.length()
	if reach<.001:return .0
	var axis:=delta/reach
	var hi:float=limb.upper
	var lo:float=limb.lower
	var d:=clampf(reach,absf(hi-lo)+.001,hi+lo-.002)
	var f:=(hi*hi+d*d-lo*lo)/(2.*d)
	var across:=pole.slide(axis).normalized()
	var elbow:=start.origin+axis*f+across*sqrt(maxf(.0,hi*hi-f*f))
	var finish:=start.origin+axis*d
	var upper_spin:=Quaternion(start.origin.direction_to(joint.origin),start.origin.direction_to(elbow))
	var lower_spin:=Quaternion(joint.origin.direction_to(end.origin),elbow.direction_to(finish))
	start.basis=Basis(upper_spin)*start.basis
	joint.origin=elbow
	joint.basis=Basis(lower_spin)*joint.basis
	end.origin=finish
	skeleton.set_bone_global_pose(limb.a,start)
	skeleton.set_bone_global_pose(limb.b,joint)
	skeleton.set_bone_global_pose(limb.c,end)
	return maxf(0.,reach-d)
