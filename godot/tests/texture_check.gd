extends SceneTree

## Read back both desktop and mobile imports on CPU, including the format
## this computer does not select. Test the material's channels at full size.
var files:=0
var failures:=0
var normals:=0
var lossless:=0
var native_gray:=0
var exact_bytes:=0
var exact_pixels:=0
var minimum:=INF
var largest:=0.
var worst_rms:=0.
var largest_angle:=0.
var packed_bytes:=0
var expanded_bytes:=0

func _initialize()->void:
	_scan("res://assets")
	if files==0 or lossless==0:failures+=1
	print("CHANNELS exact_maps=",lossless," pixels=",exact_pixels," bytes=",exact_bytes," rgba8_bytes=",exact_pixels*4," native_l8=",native_gray)
	print("MATERIALS failures=",failures," files=",files," normals=",normals,
		" min_psnr=",minimum," max_error=",largest," normal_rms=",worst_rms,
		" normal_peak=",largest_angle," rgba8_bytes=",expanded_bytes," packed_bytes=",packed_bytes)
	quit(1 if failures else 0)

func _scan(folder:String)->void:
	if FileAccess.file_exists(folder.path_join(".gdignore")):return
	for child in DirAccess.get_directories_at(folder):
		_scan(folder.path_join(child))
	for file in DirAccess.get_files_at(folder):
		if not file.ends_with(".jpg.import"):continue
		var path:=folder.path_join(file)
		var settings:=ConfigFile.new()
		if settings.load(path)!=OK:
			_fail("Cannot read "+path)
			continue
		if settings.get_value("remap","importer","")=="redwolf.data_map":
			_check_channels(path.trim_suffix(".import"))
			continue
		var normal_map:=file=="normal.jpg.import" or file.contains("_nor_gl_")
		if settings.get_value("params","compress/mode")!=2:
			if normal_map:_fail("Unpacked normal "+path)
			elif file=="roughness.jpg.import":_check_channels(path.trim_suffix(".import"),true)
			continue
		var normal:=int(settings.get_value("params","compress/normal_map"))==1
		if normal!=normal_map:
			_fail("Unexpected normal import "+path)
			continue
		var source:=Image.new()
		if source.load_jpg_from_buffer(FileAccess.get_file_as_bytes(path.trim_suffix(".import")))!=OK:
			_fail("Invalid source "+path)
			continue
		files+=1
		if normal:normals+=1
		source.convert(Image.FORMAT_RG8 if normal else Image.FORMAT_RGB8)
		var formats:=["s3tc","etc2"] if normal else ["bptc","astc"]
		for tag:String in formats:
			var dest:String=settings.get_value("remap","path."+tag,"")
			_compare(source,path,tag,dest,normal)

func _check_channels(path:String,native:=false)->void:
	var packed:=load(path) as Texture2D
	var source:=Image.new()
	if not packed or source.load_jpg_from_buffer(FileAccess.get_file_as_bytes(path))!=OK:
		_fail("Cannot open "+path)
		return
	var single:=path.ends_with("/roughness.jpg")
	if not single and not (path.ends_with("/normal.jpg") or "_nor_gl_" in path.get_file()):
		_fail("Channel packing on a colour map "+path)
		return
	# Compare to the full RGB image, including all mip levels. Generate
	# its mipmaps first, independently of the packing order in the importer.
	source.generate_mipmaps()
	# A one-channel JPEG already uploads as luminance. A colour image
	# falling back to the stock importer would silently waste memory.
	if native:
		if source.get_format()!=Image.FORMAT_L8:
			_fail("Unpacked roughness "+path)
			return
	else:
		source.convert(Image.FORMAT_R8 if single else Image.FORMAT_RG8)
	var data:=packed.get_image()
	if not data or data.get_format()!=source.get_format() or data.get_size()!=source.get_size() or data.get_data()!=source.get_data():
		_fail("Surface channels changed "+path)
		return
	if native:
		native_gray+=1
		return
	lossless+=1
	exact_bytes+=data.get_data_size()
	exact_pixels+=data.get_data_size() if single else data.get_data_size()>>1

func _fail(message:String)->void:
	failures+=1
	push_error(message)

func _compare(source:Image,path:String,tag:String,dest:String,normal:bool)->void:
	var texture:=CompressedTexture2D.new()
	if dest=="" or texture.load(dest)!=OK:
		_fail("Missing "+tag+" texture for "+path)
		return
	var decoded:=texture.get_image()
	if not decoded or not decoded.is_compressed() or not decoded.has_mipmaps() or decoded.get_size()!=source.get_size():
		_fail("Mismatched size, compression or mipmaps "+dest)
		return
	if tag in ["s3tc","bptc"]:
		packed_bytes+=decoded.get_data_size()
		for level in decoded.get_mipmap_count()+1:
			expanded_bytes+=maxi(1,source.get_width()>>level)*maxi(1,source.get_height()>>level)*4
	if decoded.decompress()!=OK:
		_fail("Cannot decode "+dest)
		return
	decoded.clear_mipmaps()
	decoded.convert(source.get_format())
	if normal:_angles(source.get_data(),decoded.get_data(),path+" "+tag)
	var score:=source.compute_image_metrics(decoded,false)
	# The engine averages four channels even when the blue or alpha
	# channel is constant. Report error over channels carrying data.
	var channels:=2. if normal else 3.
	var db:=float(score.peak_snr)+10.*log(channels/4.)/log(10.)
	var peak:=float(score.max)
	minimum=minf(minimum,db)
	largest=maxf(largest,peak)
	var arm:=path.get_file().contains("_arm_")
	var limit:=15. if normal else (24. if arm else 36.)
	print_verbose("MAP ",path," ",tag," psnr=",db," peak=",peak)
	if db<(44. if normal else 42.) or peak>limit:
		_fail("Texture quality "+path+" "+tag+" PSNR %.2f dB, peak %.1f"%[db,peak])

# Two similar red/green samples can point in very different directions near
# the rim of the unit circle. Reconstruct the tangent-space normal first.
func _angles(a:PackedByteArray,b:PackedByteArray,label:String)->void:
	var squared:=0.
	var peak:=0.
	for i in range(0,a.size(),2):
		if a[i]==b[i] and a[i+1]==b[i+1]:continue
		var u:=Vector3(a[i]/127.5-1.,a[i+1]/127.5-1.,0.)
		var v:=Vector3(b[i]/127.5-1.,b[i+1]/127.5-1.,0.)
		u.z=sqrt(maxf(.0,1.-u.length_squared()))
		v.z=sqrt(maxf(.0,1.-v.length_squared()))
		var delta:=rad_to_deg(u.angle_to(v))
		peak=maxf(peak,delta)
		squared+=delta*delta
	var rms:=sqrt(2.*squared/a.size())
	worst_rms=maxf(worst_rms,rms)
	largest_angle=maxf(largest_angle,peak)
	if rms>1. or peak>12.:
		_fail("Normal direction "+label+" RMS %.3f°, peak %.3f°"%[rms,peak])
