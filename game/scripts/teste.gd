extends Node
## So roda com argumentos: -- foto=ARQ lugar=N hora=H modo=dirigir|livre  (cx,cy,cz,ax,az em metros globais)
var j; var A := {}; var t := 0; var t0 := 0.0
func _ready() -> void:
	for a in OS.get_cmdline_user_args(): var p := a.split("="); A[p[0]] = p[1] if p.size() > 1 else ""
	process_mode = Node.PROCESS_MODE_ALWAYS; j.passa = false
	if A.has("hora"): j.hora = float(A.hora)
	if A.has("carro"): j.sel = int(A.carro); j._trocar()
	if A.has("qual"): j.qual = int(A.qual); j._qualidade()
	if A.has("cx") and not A.has("px"): A.px = A.cx; A.pz = A.cz
	if A.has("px"): j.mundo.mapa.pontos.append(["teste", [float(A.px), float(A.pz), float(A.get("pa", "0"))]]); j.ir(j.mundo.mapa.pontos.size() - 1)
	elif A.has("lugar"): j.ir(int(A.lugar))
	if A.get("modo", "") == "dirigir": j.dirigir()
	if A.has("cx"): process_priority = 100; j.menu.visible = false
	t0 = Time.get_ticks_msec()
	if A.has("dest"): _dest()
	if A.has("toque"): _toque()
	if A.has("medir"): _medir()
func _dest() -> void:
	while not j.gps.pronto or j.carregando: await get_tree().process_frame
	var p: Array = j.mundo.mapa.pontos[int(A.dest)] if A.dest.is_valid_int() else []; var g := Vector2(p[1][0], p[1][1]) if p.size() else Vector2(float(A.dest.split(",")[0]), float(A.dest.split(",")[1])); var fr: Vector3 = -j.carro.global_transform.basis.z; print("gps pronto em ", Time.get_ticks_msec() / 1000.0); var q := Time.get_ticks_usec()
	j.gps.ir_para(g, p[0] if p.size() else "Ponto", j.mundo.global2d(j.carro.global_position), Vector2(fr.x, fr.z).normalized())
	while j.gps.ocupado(): await get_tree().process_frame
	print("rota em ms ", (Time.get_ticks_usec() - q) / 1000, " km ", j.gps.rota.get("total", -1) / 1000, " min ", j.gps.rota.get("tempo", 0) / 60, " pontos ", j.gps.rota.get("pts", []).size())
	for m in j.gps.rota.get("man", []).slice(0, 14): print("  ", roundi(m.s), " m ", m.tx, " | ", m.via, " ", roundi(m.an))
	j.gps.ativo = true; j.gps.chegou.connect(func(): print("CHEGOU t=", pt))
	if A.has("mapa"): j.botao("mapa"); if A.has("zm"): j.mapa_tela.z = float(A.zm); j.mapa_tela.centro = j.mundo.global2d(j.carro.global_position)
func _tq(i: int, p: Vector2, ap: bool) -> void: var e := InputEventScreenTouch.new(); e.index = i; e.position = p; e.pressed = ap; Input.parse_input_event(e); await get_tree().create_timer(.12).timeout
func _ar(i: int, p: Vector2) -> void: var e := InputEventScreenDrag.new(); e.index = i; e.position = p; Input.parse_input_event(e); await get_tree().create_timer(.12).timeout
func _medir() -> void: # freio e giro, com os botoes de verdade da tela
	while j.carregando or not j.mundo.tudo_pronto(): await get_tree().process_frame
	j.trafego.limpar(); j.trafego.set_physics_process(false); var c: Carro = j.carro; var g0: Vector2 = j.mundo.global2d(c.global_position); var R: Array = j.mundo.na_rota(g0); var d: Vector2 = R[3]; var ang := atan2(d.x, d.y); var esc: Vector2 = get_viewport().get_screen_transform().get_scale(); var bt: Dictionary = j.hud.botoes
	print("SENS carregada ", c.sens)
	if A.has("sens"): c.sens = int(A.sens)
	for v: float in [60.0, 100.0, 150.0]:
		for junto in 2:
			c.colocar(R[2], ang); for i in 40: await get_tree().physics_frame
			c.linear_velocity = -c.global_transform.basis.z * v / 3.6; var p0: Vector3 = c.global_position; var o0: Vector3 = j.mundo.local(Vector2.ZERO, 0); var n := 0
			if junto: _tq(1, bt.acel[0] * esc, true)
			_tq(0, bt.freio[0] * esc, true)
			while (n < 5 or c.kmh > 3) and n < 900: n += 1; await get_tree().physics_frame
			print("FREIO de ", v, " km/h", " com acelerador junto" if junto else "", ": ", snappedf(n / float(Engine.physics_ticks_per_second), .1), " s, ", snappedf(c.global_position.distance_to(p0 + j.mundo.local(Vector2.ZERO, 0) - o0), .1), " m, sobrou ", roundi(c.kmh), " km/h"); _tq(0, bt.freio[0] * esc, false); _tq(1, bt.acel[0] * esc, false)
			for i in 12: await get_tree().physics_frame
	for v: float in [20.0, 40.0, 70.0, 110.0, 160.0]:
		c.colocar(R[2], ang); for i in 40: await get_tree().physics_frame
		c.linear_velocity = -c.global_transform.basis.z * v / 3.6; _tq(0, bt.esq[0] * esc, true); var f0: Vector3 = c.global_transform.basis.z; var g1 := []
		for i in int(1.5 * Engine.physics_ticks_per_second):
			await get_tree().physics_frame
			if i == int(.5 * Engine.physics_ticks_per_second) or i == int(1.0 * Engine.physics_ticks_per_second): g1.append(roundi(rad_to_deg(f0.angle_to(c.global_transform.basis.z))))
		var w: float = absf(c.angular_velocity.y); print("GIRO a ", v, ": graus em 0,5s/1s ", g1, " raio ", snappedf(c.linear_velocity.length() / maxf(w, .001), .1), " m, saindo a ", roundi(c.kmh), " derrapa ", snappedf(c.derrap, .01), " up ", snappedf(c.global_transform.basis.y.y, .01)); _tq(0, bt.esq[0] * esc, false)
		for i in 12: await get_tree().physics_frame
	get_tree().quit()
func _toque() -> void:
	while not j.gps.pronto or j.carregando: await get_tree().process_frame
	await get_tree().create_timer(1.0).timeout; var M = j.mapa_tela; var esc: Vector2 = get_viewport().get_screen_transform().get_scale(); var b: Vector2 = j.hud.botoes.mapa[0] if "botoes" in j.hud else Vector2(j.hud.size.x - 345, 64)
	await _tq(0, b * esc, true); await _tq(0, b * esc, false); print("T1 botao MAPA abre: ", M.visible, " pausado: ", get_tree().paused)
	var c: Vector2 = M.size * .5; var c0: Vector2 = M.centro; await _tq(0, c * esc, true); await _ar(0, (c + Vector2(60, 0)) * esc); await _ar(0, (c + Vector2(160, 40)) * esc); await _tq(0, (c + Vector2(160, 40)) * esc, false); print("T2 arrastar moveu ", (M.centro - c0) * M.z, " sem marcar: ", M.marca == null)
	var z0: float = M.z; await _tq(0, (c - Vector2(50, 0)) * esc, true); await _tq(1, (c + Vector2(50, 0)) * esc, true); await _ar(1, (c + Vector2(150, 0)) * esc); await _tq(1, c * esc, false); await _tq(0, c * esc, false); print("T3 pinca zoom x", M.z / z0, " sem marcar: ", M.marca == null)
	var q: Vector2 = M.size * Vector2(.6, .4); var alvo: Vector2 = M._g(q); await _tq(0, q * esc, true); await _tq(0, q * esc, false)
	while j.gps.ocupado(): await get_tree().process_frame
	await get_tree().create_timer(.3).timeout; print("T4 toque marcou a ", alvo.distance_to(M.marca), " m do dedo; rota ", j.gps.rota.total, " m; painel ", M.painel.visible, " ", M.l_nome.text, " | ", M.l_info.text)
	var bi: Vector2 = M.b_ir.get_global_rect().get_center(); await _tq(0, bi * esc, true); await _tq(0, bi * esc, false); print("T5 iniciar: mapa fechado ", not M.visible, " gps ativo ", j.gps.ativo, " pausado ", get_tree().paused)
	var tot: float = j.gps.rota.total; var desv: Array = j.gps.perto(j.mundo.global2d(j.carro.global_position) + Vector2(400, 400)).values(); j.carro.colocar(desv[2], 0.0); await get_tree().create_timer(6.0).timeout; print("T6 fora da rota recalculou: ", tot, " -> ", j.gps.rota.get("total"), " desvio ", j.gps.desvio)
	var pe: Vector2 = j.gps.rota.pts[-1]; j.gps.chegou.connect(func(): print("T7 chegou, rota limpa: ", j.gps.rota.is_empty())); j.gps.i_at = j.gps.rota.pts.size() - 2; j.carro.colocar(pe, 0.0); await get_tree().create_timer(2.0).timeout; print("T8 fim"); get_tree().quit()
func _process(_dt: float) -> void:
	if A.has("foto"):
		var tp: bool = not j.carregando and j.mundo.tudo_pronto(); get_viewport().disable_3d = not tp or (A.has("mapa"))
		if t == 0 and tp: print("pronto em ", (Time.get_ticks_msec() - t0) / 1000.0)
		if A.has("cx"): var g := Vector2(float(A.cx), float(A.cz)); var y: float = j.mundo.altura(g); j.cam.position = j.mundo.local(g, y + float(A.cy)); j.cam.look_at(j.mundo.local(Vector2(float(A.ax), float(A.az)), float(A.get("ay", str(y + .5))))); j.cam.fov = float(A.get("fov", "60"))
		if tp: t += 1
		if t == int(A.get("esp", "8")): await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png(A.foto); print("foto ", A.foto, " em ", (Time.get_ticks_msec() - t0) / 1000.0, "s  primitivas ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " chamadas ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)); get_tree().quit()

	elif A.has("piloto"): _log()
var parado := 0.0; var pt := 0.0; var pico := 0.0; var bat := 0; var prox := 0.0; var t100 := 0.0; var presos := 0; var minmm := 1e9
func _physics_process(dt: float) -> void:
	if not A.has("piloto") or j.carregando or not j.jogando: return
	if pt == 0.0: j.set_meta("auto", true); j.carro.body_entered.connect(func(_b): bat += 1)
	pt += dt; var c: Carro = j.carro; var g: Vector2 = j.mundo.global2d(c.global_position); pico = maxf(pico, c.kmh)
	if t100 == 0.0 and c.kmh > 100: t100 = pt
	if A.piloto == "reto": c.acel = 1; c.freio = 0; c.dir = 0
	elif A.piloto == "curva": c.acel = 1.0 if c.kmh < 90 else 0.2; c.dir = 1.0 if pt > 8 else 0.0; c.mao = pt > 10 and pt < 11
	else:
		var R: PackedVector2Array = j.mundo.rota; var RK: PackedFloat32Array = j.mundo.rota_km; var r: Array = j.mundo.na_rota(g); var i := 0
		if A.piloto == "gps":
			if j.gps.rota.is_empty(): c.acel = 0; c.freio = 1; return
			R = j.gps.rota.pts; RK = PackedFloat32Array(); for x in j.gps.rota.ac: RK.append(x / 1000.0)
			var m9 := 1e18
			for k in range(maxi(j.gps.i_at - 3, 0), mini(j.gps.i_at + 30, R.size() - 1)): var q9 := Geometry2D.get_closest_point_to_segment(g, R[k], R[k + 1]); if q9.distance_to(g) < m9 - .5: m9 = q9.distance_to(g); r = [RK[k] + R[k].distance_to(q9) / 1000.0]
		while i < RK.size() - 2 and RK[i + 1] < r[0] + (.014 + c.kmh * .00022): i += 1
		var a: Vector2 = R[i]; var b: Vector2 = R[i + 1]; var d := (b - a).normalized(); var al := a + d * clampf((r[0] + .014 + c.kmh * .00022 - RK[i]) * 1000, 0, a.distance_to(b)) + Vector2(-d.y, d.x) * 2.2; var lo: Vector3 = c.global_transform.affine_inverse() * j.mundo.local(al, c.global_position.y); var an := atan2(-lo.x, -lo.z)
		c.dir = clampf(an * 3.5, -1, 1); var vm := 130.0 if absf(an) < .08 else 60.0 if absf(an) < .3 else 28.0
		for t2 in j.trafego.carros:
			var q: Vector3 = c.global_transform.affine_inverse() * t2.no.global_position
			if q.z < 0 and q.z > -c.kmh * .35 - 8 and absf(q.x) < 2: vm = minf(vm, t2.v * 3.6)
		if A.piloto == "gps": vm = minf(vm, float(A.get("vm", "80")))
		parado = parado + dt if c.kmh < 3 else 0.0
		if parado > 5: parado = 0; presos += 1; print("PRESO em ", g, " y=", c.global_position.y, " acel=", c.acel, " freio=", c.freio, " dir=", c.dir, " vel=", c.linear_velocity, " marcha=", c.marcha, " frente=", c.global_transform.basis.z, " perto=", j.trafego.carros.filter(func(x): return x.no.position.distance_to(c.position) < 14).map(func(x): return [c.to_local(x.no.position), x.no.freeze, x.v]), " toca=", c.get_colliding_bodies().map(func(b): return [b.name, b.get_class(), j.mundo.global2d(b.global_position)])); j._voltar()
		c.acel = 1.0 if c.kmh < vm else 0.0; c.freio = 1.0 if c.kmh > vm + 8 else 0.0
func _log() -> void:
	if pt < prox: return
	prox = pt + float(A.get("passo", "5")); var c: Carro = j.carro; var g: Vector2 = j.mundo.global2d(c.global_position); var r: Array = j.mundo.na_rota(g)
	var fre := 0
	for t2 in j.trafego.carros:
		var q: Vector3 = c.global_transform.affine_inverse() * t2.no.global_position
		if q.z < 0 and q.z > -300 and absf(q.x) < 25: fre += 1
	print("t=%.0f kmh=%.0f pico=%.0f 0-100=%.1f km=%.2f desvio=%.1f piso=%d alt=%.2f up=%.2f chao=%d trafego=%d/%d batidas=%d blocos=%d y=%.0f frente=%d" % [pt, c.kmh, pico, t100, r[0], r[1], c.piso.tipo, c.global_position.y - j.mundo.altura(g), c.global_basis.y.y, c.no_chao, j.trafego.carros.size(), j.trafego.meta, bat, j.mundo.blocos.size(), c.global_position.y, fre])
	if pt > float(A.get("dur", "60")): get_tree().quit()
