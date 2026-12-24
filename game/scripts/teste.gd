extends Node
## So roda com argumentos: -- foto=ARQ lugar=N hora=H modo=dirigir|livre  (cx,cy,cz,ax,az em metros globais)
var j; var A := {}; var t := 0; var t0 := 0.0
func _ready() -> void:
	for a in OS.get_cmdline_user_args(): var p := a.split("="); A[p[0]] = p[1] if p.size() > 1 else ""
	j.passa = false
	if A.has("hora"): j.hora = float(A.hora)
	if A.has("carro"): j.sel = int(A.carro); j._trocar()
	if A.has("qual"): j.qual = int(A.qual); j._qualidade()
	if A.has("lugar"): j.ir(int(A.lugar))
	if A.get("modo", "") == "dirigir": j.dirigir()
	if A.has("cx"): process_priority = 100; j.menu.visible = false
	t0 = Time.get_ticks_msec()
func _process(_dt: float) -> void:
	if A.has("foto"):
		var tp: bool = not j.carregando and j.mundo.tudo_pronto(); get_viewport().disable_3d = not tp
		if t == 0 and tp: print("pronto em ", (Time.get_ticks_msec() - t0) / 1000.0)
		if A.has("cx"): var g := Vector2(float(A.cx), float(A.cz)); var y: float = j.mundo.altura(g); j.cam.position = j.mundo.local(g, y + float(A.cy)); j.cam.look_at(j.mundo.local(Vector2(float(A.ax), float(A.az)), float(A.get("ay", str(y + .5))))); j.cam.fov = float(A.get("fov", "60"))
		if tp: t += 1
		if t == int(A.get("esp", "8")): await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png(A.foto); print("foto ", A.foto, " em ", (Time.get_ticks_msec() - t0) / 1000.0, "s  primitivas ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " chamadas ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)); get_tree().quit()

	elif A.has("piloto"): _log()
var pt := 0.0; var pico := 0.0; var bat := 0; var prox := 0.0; var t100 := 0.0; var presos := 0; var minmm := 1e9
func _physics_process(dt: float) -> void:
	if not A.has("piloto") or j.carregando or not j.jogando: return
	if pt == 0.0: j.set_meta("auto", true); j.carro.body_entered.connect(func(_b): bat += 1)
	pt += dt; var c: Carro = j.carro; var g: Vector2 = j.mundo.global2d(c.global_position); pico = maxf(pico, c.kmh)
	if t100 == 0.0 and c.kmh > 100: t100 = pt
	if A.piloto == "reto": c.acel = 1; c.freio = 0; c.dir = 0
	elif A.piloto == "curva": c.acel = 1.0 if c.kmh < 90 else 0.2; c.dir = 1.0 if pt > 8 else 0.0; c.mao = pt > 10 and pt < 11
	else:
		var r: Array = j.mundo.na_rota(g); var i := 0
		while i < j.mundo.rota_km.size() - 2 and j.mundo.rota_km[i + 1] < r[0] + (.014 + c.kmh * .00022): i += 1
		var a: Vector2 = j.mundo.rota[i]; var b: Vector2 = j.mundo.rota[i + 1]; var d := (b - a).normalized(); var al := a + d * clampf((r[0] + .014 + c.kmh * .00022 - j.mundo.rota_km[i]) * 1000, 0, a.distance_to(b)) + Vector2(-d.y, d.x) * 2.2; var lo: Vector3 = c.global_transform.affine_inverse() * j.mundo.local(al, c.global_position.y); var an := atan2(-lo.x, -lo.z)
		c.dir = clampf(an * 3.5, -1, 1); var vm := 130.0 if absf(an) < .08 else 60.0 if absf(an) < .3 else 28.0
		for t2 in j.trafego.carros:
			var q: Vector3 = c.global_transform.affine_inverse() * t2.no.global_position
			if q.z < 0 and q.z > -c.kmh * .35 - 8 and absf(q.x) < 2: vm = minf(vm, t2.v * 3.6)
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
