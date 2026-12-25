class_name Carro
extends RigidBody3D
## Fisica arcade: 4 molas por raio, aderencia por piso, cambio automatico, nitro.
const FICHAS := {
	gorila = {nome = "Gorila GT 1.8", tipo = "Popular", massa = 940.0, cv = 125.0, vmax = 198.0, grip = 1.02, trac = 0},
	uninho = {nome = "Uninho Turbo", tipo = "Popular", massa = 850.0, cv = 118.0, vmax = 190.0, grip = 1.0, trac = 0},
	chevara = {nome = "Chevara SL", tipo = "Popular", massa = 960.0, cv = 122.0, vmax = 188.0, grip = .96, trac = 1},
	opalina = {nome = "Opalina SS 6", tipo = "Clássico", massa = 1180.0, cv = 190.0, vmax = 216.0, grip = .97, trac = 1},
	skaia = {nome = "Skaia R-Spec", tipo = "Importado", massa = 1420.0, cv = 330.0, vmax = 262.0, grip = 1.18, trac = 2}}
const ADER := {0: 1.16, 1: .94, 2: .70, 3: .66, 4: .85, 5: .58, 6: .52}
const RESIST := {0: .012, 1: .020, 2: .030, 3: .05, 4: .03, 5: .05, 6: .09}
var mundo: Mundo
var id := "gorila"
var F: Dictionary
var J: Dictionary
var rodas: Array = []       # [no, pos local, comp anterior, no chao, giro]
var acel := 0.0; var freio := 0.0; var dir := 0.0; var mao := false; var nitro := false
var tanque := 1.0
var piso := {tipo = 0, via = 0, urbano = true, dist = 0.0}
var marcha := 1; var rpm := 900.0; var kmh := 0.0; var derrap := 0.0; var esterco := 0.0
var sens := 6                # sensibilidade do giro, 1 a 10 (menu)
var _t := 0; var _pt := 0.0
var poeira: Array = []
var sons := {}
var farois: Array = []
var mat_luz: StandardMaterial3D; var mat_freio: StandardMaterial3D; var mat_pintura: StandardMaterial3D
var cor := Color(.75, .03, .03)
var no_chao := 0
var capotado := 0.0

func _init() -> void:
	collision_layer = 4; collision_mask = 1 | 2 | 8; continuous_cd = true; can_sleep = false; contact_monitor = true; max_contacts_reported = 4
	linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; linear_damp = 0.0; angular_damp = .6
	var pm := PhysicsMaterial.new(); pm.friction = .25; pm.bounce = .12; physics_material_override = pm

static func visual(n: String, c: Color) -> Dictionary:
	var g: Node3D = load("res://models/%s.glb" % n).instantiate(); var r := {no = g}
	var cor_m: MeshInstance3D = g.find_child("Carroceria*", true, false); cor_m.mesh = cor_m.mesh.duplicate()
	for s in cor_m.mesh.get_surface_count():
		var m: StandardMaterial3D = cor_m.mesh.surface_get_material(s).duplicate(); cor_m.mesh.surface_set_material(s, m)
		match m.resource_name:
			"Pintura": m.albedo_color = c; m.metallic = .35; m.roughness = .25; m.clearcoat_enabled = true; m.clearcoat = .8; m.clearcoat_roughness = .08; r.pintura = m
			"Farol": m.emission_enabled = true; m.emission = Color(1, .95, .8); m.emission_energy_multiplier = 0.0; r.farol = m
			"Lanterna": m.emission_enabled = true; m.emission = Color(1, .03, .02); m.emission_energy_multiplier = .1; r.lanterna = m
			"Letreiro": m.emission_enabled = true; m.emission_energy_multiplier = .8
			"Cromado": m.metallic = .9
	var rd: Node3D = g.find_child("Roda*", true, false)
	if rd: rd.get_parent().remove_child(rd); r.roda = rd
	return r

func montar(n: String, c: Color) -> void:
	for x in get_children(): remove_child(x); x.queue_free()
	rodas.clear(); poeira.clear(); farois.clear(); sons.clear(); id = n; cor = c; F = FICHAS[n]; J = JSON.parse_string(FileAccess.get_file_as_string("res://models/carros.json"))[n]; mass = F.massa
	center_of_mass_mode = CENTER_OF_MASS_MODE_CUSTOM; center_of_mass = Vector3(0, .34, 0); inertia = Vector3(F.massa * 1.55, F.massa * 1.75, F.massa * .42)
	var v := visual(n, c); add_child(v.no); mat_luz = v.farol; mat_freio = v.lanterna; mat_pintura = v.pintura
	var cs := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(J.W, .62, J.L); cs.shape = b; cs.position = Vector3(0, .68, 0); add_child(cs)
	var ct := CollisionShape3D.new(); var b2 := BoxShape3D.new(); b2.size = Vector3(J.W * .75, .4, J.L * .4); ct.shape = b2; ct.position = Vector3(0, 1.12, .15); add_child(ct)
	for i in 4:
		var no := Node3D.new(); var rd: Node3D = v.roda.duplicate(); no.add_child(rd); add_child(no); rodas.append([no, Vector3(J.bitola * .5 * (-1 if i % 2 == 0 else 1), J.wr, -J.eixos[0 if i < 2 else 1]), 0.0, false, rd])
		no.position = rodas[i][1]
	v.roda.free()
	for i in 2:
		var p := GPUParticles3D.new(); p.amount = 36; p.lifetime = 1.5; p.local_coords = false; p.emitting = false; p.fixed_fps = 0; p.visibility_aabb = AABB(Vector3(-30, -5, -30), Vector3(60, 20, 60)); var pm := ParticleProcessMaterial.new(); pm.direction = Vector3(0, .5, 1); pm.spread = 28; pm.initial_velocity_min = .6; pm.initial_velocity_max = 2.4; pm.gravity = Vector3(0, .35, 0); pm.scale_min = .7; pm.scale_max = 1.5
		var cv := Curve.new(); cv.add_point(Vector2(0, .25)); cv.add_point(Vector2(1, 1)); var ctx := CurveTexture.new(); ctx.curve = cv; pm.scale_curve = ctx; var gr := Gradient.new(); gr.set_color(0, Color(1, 1, 1, .5)); gr.set_color(1, Color(1, 1, 1, 0)); var gt := GradientTexture1D.new(); gt.gradient = gr; pm.color_ramp = gt; p.process_material = pm
		var q := QuadMesh.new(); q.size = Vector2(2.4, 2.4); var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.vertex_color_use_as_albedo = true; m.albedo_color = Color(.55, .38, .24); var g2 := GradientTexture2D.new(); g2.fill = GradientTexture2D.FILL_RADIAL; g2.fill_from = Vector2(.5, .5); g2.fill_to = Vector2(.5, 0); var gg := Gradient.new(); gg.set_color(0, Color.WHITE); gg.set_color(1, Color(1, 1, 1, 0)); g2.gradient = gg; m.albedo_texture = g2; q.material = m; p.draw_pass_1 = q
		p.position = Vector3(J.bitola * .5 * (-1 if i == 0 else 1), .15, -J.eixos[1] + .3); add_child(p); poeira.append([p, m])
		var s := SpotLight3D.new(); s.light_color = Color(1, .93, .78); s.spot_range = 62; s.spot_angle = 27; s.light_energy = 0; s.position = Vector3(.55 * (-1 if i == 0 else 1), .66, -J.L * .5 - .1); s.rotation = Vector3(-.045, 0, 0); add_child(s); farois.append(s)
	for n2 in ["motor_baixo", "motor_alto", "asfalto", "terra", "calcamento", "pneu", "vento", "nitro", "batida"]:
		var a := AudioStreamPlayer.new(); var w: AudioStreamWAV = load("res://audio/%s.wav" % n2).duplicate()
		if n2 != "batida": w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_begin = 0; w.loop_end = int(w.get_length() * w.mix_rate)
		a.stream = w; a.volume_db = -80 if n2 != "batida" else -6; add_child(a); sons[n2] = a
	if not body_entered.is_connected(_bateu): body_entered.connect(_bateu)
func tocar(sim: bool) -> void:
	for k in sons:
		if k != "batida": sons[k].playing = sim
func _bateu(_b: Node) -> void:
	if linear_velocity.length() > 5 and not sons.batida.playing: sons.batida.volume_db = clampf(-22 + linear_velocity.length() * .7, -20, 0); sons.batida.pitch_scale = randf_range(.8, 1.1); sons.batida.play()

func colocar(g: Vector2, ang: float, yv := INF) -> void:
	var y := maxf(mundo.altura(g), -5.0) if yv > 1e8 else yv; var q := PhysicsRayQueryParameters3D.create(mundo.local(g, y + (45.0 if yv > 1e8 else 2.0)), mundo.local(g, y - 5), 1); var h := get_world_3d().direct_space_state.intersect_ray(q)
	if h: y = h.position.y
	global_transform = Transform3D(Basis(Vector3.UP, ang + PI), mundo.local(g, y + .35)); linear_velocity = Vector3.ZERO; angular_velocity = Vector3.ZERO; reset_physics_interpolation(); capotado = 0
	for r in rodas: r[2] = 0.0

func _physics_process(dt: float) -> void:
	if freeze or not mundo: return
	var es := get_world_3d().direct_space_state; var B := global_transform.basis; var frente := -B.z; var vel := linear_velocity; var vf := vel.dot(frente); kmh = absf(vf) * 3.6; _t += 1
	if _t % 4 == 0: piso = mundo.piso(mundo.global2d(global_position), global_position.y)
	var ade: float = ADER[piso.tipo] * F.grip; var g := 9.81
	# direcao: menos angulo em alta
	var sf := .55 + sens * .09; var gl := 1.35 + sens * .09; var alvo := dir * minf(lerpf(.62, .13, clampf(kmh / 190.0, 0, 1) ** .55) * sf, .78); esterco = move_toward(esterco, alvo, dt * sf * lerpf(4.6, 2.4, clampf(kmh / 160, 0, 1)))
	var ac := 0.0 if freio > .05 else acel # o freio sempre vence o acelerador
	# cambio
	var rel := [3.5, 2.05, 1.42, 1.06, .84]; var vm: float = F.vmax / 3.6; var kr: float = 6600.0 / (vm * 1.03 * rel[4]); var rr: float = absf(vf) * kr * rel[marcha - 1]
	if rr > 6350 and marcha < 5: marcha += 1; _pt = .16
	elif marcha > 1 and absf(vf) * kr * rel[marcha - 2] < 4700: marcha -= 1
	_pt -= dt; rpm = lerpf(rpm, clampf(rr, 900 + acel * 2600 * clampf(1 - kmh / 25, 0, 1), 7000), 1 - exp(-dt * 12))
	var nit := nitro and tanque > 0 and acel > .1 and kmh > 15; tanque = clampf(tanque - dt * .19, 0, 1) if nit else minf(tanque + dt * (.035 + .05 * clampf(derrap, 0, 1)), 1)
	var pot: float = F.cv * 735.5 * 1.25 * (1.0 if _pt < 0 else .25) * lerpf(.72, 1.0, clampf(sin((rpm - 900) / 6100 * PI * .62 + .25), 0, 1)); var fm := minf(pot / maxf(absf(vf), 5.0), F.massa * 9.2)
	if vf > vm: fm *= clampf(1 - (vf - vm) / 3, 0, 1)
	if nit: fm += F.massa * 3.4 * clampf(1 - (vf - vm * 1.16) / 6, 0, 1)
	var re := freio > .05 and vf < 1.0 and acel < .05
	var total := 0; var desl := 0.0
	for i in 4:
		var r: Array = rodas[i]; var o: Vector3 = global_transform * (r[1] + Vector3(0, .42, 0)); var comp: float = .42 + .20 + J.wr; var q := PhysicsRayQueryParameters3D.create(o, o - B.y * comp, 1); q.exclude = [get_rid()]; var h := es.intersect_ray(q)
		if not h: r[2] = 0.0; r[3] = false; r[0].position.y = move_toward(r[0].position.y, J.wr - .10, dt); r[0].rotation.y = esterco if i < 2 else 0.0; continue
		total += 1; r[3] = true; var x: float = comp - o.distance_to(h.position); var tr := 0.0
		if piso.tipo == 1: tr = (sin(vf * _t * dt * 9.0 + i * 1.7) * .5 + randf() - .5) * .010 * clampf(kmh / 25, 0, 1)
		elif piso.tipo >= 2: tr = (randf() - .5) * .030 * clampf(kmh / 60, 0, 1)
		x += tr; var vc: float = clampf((x - r[2]) / dt, -4, 4) if r[2] > 0 else 0.0; r[2] = x; var k: float = F.massa * g / 4.0 / .16; var fn := maxf(0, k * (x - .04) + vc * F.massa * 1.15 + (k * 5 * (x - .32) if x > .32 else 0.0)); fn = minf(fn, F.massa * 26)
		var n: Vector3 = h.normal; var pc: Vector3 = h.position; var ba := pc - global_position; apply_force(B.y.lerp(n, .5).normalized() * fn, ba)
		var fr := frente.rotated(B.y, esterco) if i < 2 else frente; fr = (fr - n * fr.dot(n)).normalized(); var ld := fr.cross(n).normalized(); var vp := vel + angular_velocity.cross(pc - global_transform * center_of_mass); var vl := vp.dot(ld); var vlong := vp.dot(fr)
		var mu := ade * (.52 if mao and i >= 2 else 1.0); var peso := lerpf(fn, F.massa * g / 4, .5); var flat_: float = -vl * F.massa / 4.0 / dt * (.30 if i < 2 else .32); var flon := 0.0
		var tra: bool = (F.trac == 0 and i < 2) or (F.trac == 1 and i >= 2) or F.trac == 2; var div := 4.0 if F.trac == 2 else 2.0
		if tra: flon += fm * ac / div
		var fre := freio > 0 and not re
		if re and tra and vf > -11: flon -= F.massa * 4.2 / div
		if fre: flon -= signf(vlong) * minf(freio * F.massa * 19.0 / 4, absf(vlong) * F.massa / 4 / dt)
		if mao and i >= 2: flon = -signf(vlong) * minf(F.massa * 4.5 / 2, absf(vlong) * F.massa / 4 / dt)
		if acel < .05 and freio < .05: flon -= vlong * F.massa * .012 + signf(vlong) * minf(F.massa * .12, absf(vlong) * F.massa / 8 / dt)
		flon -= vlong * F.massa * RESIST[piso.tipo] * .25
		var lim := mu * peso * (maxf(gl, 1.55) if fre else 1.0 if mao else gl); var tot := Vector2(flat_, flon); var ex := tot.length() / maxf(lim, 1); if absf(vl) > 1.5: desl = maxf(desl, clampf((absf(vl) - 1.5) / 5, 0, 1))
		if ex > 1: flat_ = clampf(flat_, -lim, lim) * (.94 if ex > 1.6 else 1.0); flon = clampf(flon, -sqrt(maxf(lim * lim - flat_ * flat_ * .75, 0)), sqrt(maxf(lim * lim - flat_ * flat_ * .75, 0)))
		apply_force(ld * flat_ + fr * flon, ba + B.y * .22)
		r[0].position.y = clampf(.42 + r[1].y - (comp - x) + J.wr, J.wr - .15, J.wr + .16) ; r[0].rotation.y = esterco if i < 2 else 0.0; r[4].rotate_x(-(0.0 if mao and i >= 2 else vlong) / J.wr * dt)
	no_chao = total; derrap = lerpf(derrap, desl, .2)
	apply_central_force(-vel * vel.length() * .42 - B.y * vf * vf * .35)
	if total >= 2: # controle de estabilidade: segura a guinada, solta com freio de mao
		var alvo_g: float = vf * tan(esterco) / (J.eixos[0] - J.eixos[1]); var lm: float = ade * g * gl / maxf(absf(vf), 4); alvo_g = clampf(alvo_g, -lm, lm); apply_torque(B.y * (alvo_g - angular_velocity.dot(B.y)) * F.massa * (1.2 if mao else 5.5))
	elif total == 0: apply_torque(-angular_velocity * F.massa * .5 + B.y.cross(Vector3.UP) * F.massa * 2.0)
	capotado = capotado + dt if B.y.y < .35 and vel.length() < 4 else 0.0
	_efeitos(nit, dt)

func _efeitos(nit: bool, _dt: float) -> void:
	var terra: bool = piso.tipo >= 2; var v := clampf(kmh / 90, 0, 1)
	for p in poeira:
		p[0].emitting = no_chao > 1 and ((terra and piso.tipo != 4 and kmh > 12) or derrap > .35); p[0].amount_ratio = clampf(v + derrap * .5, .15, 1); p[1].albedo_color = Color(.62, .58, .52) if not terra else Color(.60, .50, .40) if piso.tipo == 5 else Color(.56, .36, .22)
	var f := clampf((rpm - 900) / 6000, 0, 1); var S := sons
	S.motor_baixo.pitch_scale = .55 + f * 1.9; S.motor_alto.pitch_scale = .35 + f * 1.15; var vo := lerpf(-15, -7, acel)
	S.motor_baixo.volume_db = vo - f * 9; S.motor_alto.volume_db = vo - 13 + f * 12
	var ch := no_chao > 0
	for e: Array in [["asfalto", piso.tipo == 0, -16.0], ["calcamento", piso.tipo == 1, -7.0], ["terra", terra, -9.0]]: S[e[0]].volume_db = lerpf(S[e[0]].volume_db, e[2] + linear_to_db(maxf(v, .001)) if e[1] and ch else -60.0, .15); S[e[0]].pitch_scale = .7 + v * .6
	S.pneu.volume_db = lerpf(S.pneu.volume_db, -10 + linear_to_db(maxf(derrap, .001)) if ch and not terra else -60.0, .3); S.vento.volume_db = -34 + clampf(kmh / 200, 0, 1) * 24; S.nitro.volume_db = lerpf(S.nitro.volume_db, -10.0 if nit else -70.0, .25)
	mat_freio.emission_energy_multiplier = 3.0 if freio > .05 or mao else .25 + farois[0].light_energy * .12
func luzes(n: float) -> void:
	for s in farois: s.light_energy = n * 9.0; s.visible = n > .05
	mat_luz.emission_energy_multiplier = .1 + n * 4
