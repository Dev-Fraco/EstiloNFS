extends Node3D
## Cena principal: ceu, dia/noite, camera, menu e ligacao entre os sistemas.
var mundo: Mundo; var carro: Carro; var trafego: Trafego; var hud: Hud; var menu: Control; var gps: Gps; var estrada: Estrada; var mapa_tela: MapaGps
var sol: DirectionalLight3D; var amb: Environment; var ceu: ShaderMaterial; var alvo_esc := 1.0; var lento := 0.0; var rapido := 0.0; var cam: Camera3D; var postes: Array = []
var hora := 16.0; var noite := 0.0; var modo_cam := 0; var jogando := false; var carregando := true; var destino := []; var girar := 0.6; var _ti := 0.0; var fora_t := 0.0; var ultimo := []
var ids: Array = Carro.FICHAS.keys(); var sel := 0; var cores := [Color(.75, .03, .03), Color(.02, .10, .45), Color(.9, .55, .02), Color(.02, .02, .025), Color(.85, .85, .85), Color(.03, .35, .12), Color(.35, .03, .45)]; var cor := 0; var lugar := 0; var qual := 1; var passa := true
var rotulos := {}; var linhas := {}; var tela: Label; var sombra_cfg := [0, 90, 160]
var cedro_cheio := false # o acude nasce seco, como pedido; no menu da para encher
var _margem: PackedVector2Array; var trafego_on := true; var escada := false; var rapidez: Rapidez; var _va := 0.0; var _puxa := 0.0
var giro := 6                 # sensibilidade do giro (menu)
const SALVO := "user://opcoes.json"
func _ready() -> void:
	Engine.max_fps = 60; _abrir()
	amb = Environment.new(); ceu = ShaderMaterial.new(); ceu.shader = load("res://shaders/ceu.gdshader"); var s := Sky.new(); s.sky_material = ceu; s.process_mode = Sky.PROCESS_MODE_INCREMENTAL; s.radiance_size = Sky.RADIANCE_SIZE_128; amb.background_mode = Environment.BG_SKY; amb.sky = s; amb.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; amb.ambient_light_sky_contribution = .5; amb.tonemap_mode = Environment.TONE_MAPPER_AGX; amb.tonemap_exposure = 1.18; amb.adjustment_enabled = true; amb.adjustment_saturation = 1.22; amb.adjustment_contrast = 1.06; amb.fog_enabled = true; amb.fog_mode = Environment.FOG_MODE_EXPONENTIAL; amb.fog_density = .00016; amb.fog_sky_affect = .12; amb.glow_enabled = true; amb.glow_intensity = .5; amb.glow_bloom = .02; amb.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new(); we.environment = amb; add_child(we)
	sol = DirectionalLight3D.new(); sol.shadow_enabled = true; sol.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; sol.shadow_bias = .06; sol.shadow_normal_bias = 1.6; add_child(sol)
	cam = Camera3D.new(); cam.far = 9000; cam.near = .15; cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(cam)
	for i in 5: var o := OmniLight3D.new(); o.light_color = Color(1, .68, .34); o.omni_range = 19; o.omni_attenuation = 1.1; o.light_energy = 0; add_child(o); postes.append(o)
	mundo = Mundo.new(); add_child(mundo); carro = Carro.new(); carro.sens = giro; carro.mundo = mundo; carro.freeze = true; add_child(carro); trafego = Trafego.new(); trafego.mundo = mundo; trafego.jogador = carro; add_child(trafego); trafego.ligado = trafego_on; gps = Gps.new(); add_child(gps); estrada = Estrada.new(); estrada.mundo = mundo; estrada.carro = carro; add_child(estrada)
	mundo.origem_mudou.connect(func(d): var v := carro.linear_velocity; var w := carro.angular_velocity; carro.global_position += d; carro.linear_velocity = v; carro.angular_velocity = w; carro.reset_physics_interpolation(); cam.position += d; trafego.mover(d); estrada.mover(d))
	_cedro(); rapidez = Rapidez.new(); rapidez.carro = carro; add_child(rapidez)
	var cl := CanvasLayer.new(); add_child(cl); hud = Hud.new(); hud.jogo = self; hud.carro = carro; hud.mundo = mundo; hud.gps = gps; hud.visible = false; cl.add_child(hud); estrada.aviso.connect(hud.avisar); gps.chegou.connect(func(): hud.avisar("Você chegou ao destino!")); mapa_tela = MapaGps.new(); mapa_tela.jogo = self; mapa_tela.gps = gps; mapa_tela.mundo = mundo; mapa_tela.carro = carro; mapa_tela.est = estrada; _menu(cl); cl.add_child(mapa_tela); _qualidade(); _trocar(); _rot(); ir(lugar); _luz()
	if OS.get_cmdline_user_args().size(): var t: Node = load("res://scripts/teste.gd").new(); t.j = self; add_child(t)
func _abrir() -> void:
	if FileAccess.file_exists(SALVO):
		var d = JSON.parse_string(FileAccess.get_file_as_string(SALVO))
		if d is Dictionary: sel = clampi(d.get("carro", 0), 0, ids.size() - 1); cor = clampi(d.get("cor", 0), 0, cores.size() - 1); qual = clampi(d.get("qual", 1), 0, 2); hora = d.get("hora", 16.0); giro = clampi(d.get("giro", 6), 1, 10); lugar = clampi(d.get("lugar", 0), 0, 10); trafego_on = d.get("trafego", true); cedro_cheio = d.get("cedro", false); escada = d.get("escada", false)
func _salvar() -> void:
	if OS.get_cmdline_user_args().size() > 0: return
	var f := FileAccess.open(SALVO, FileAccess.WRITE); if f: f.store_string(JSON.stringify({carro = sel, cor = cor, qual = qual, hora = hora, lugar = lugar, giro = giro, trafego = trafego_on, escada = escada, cedro = cedro_cheio}))
func _qualidade() -> void:
	mundo.raio = [1, 2, 3][qual]; mundo.fracao_mato = [.4, .75, 1.0][qual]; trafego.limite = [12, 20, 28][qual]; get_viewport().scaling_3d_scale = [.65, .82, 1.0][qual]; get_viewport().msaa_3d = Viewport.MSAA_DISABLED if qual == 0 else Viewport.MSAA_2X; sol.shadow_enabled = qual > 0; sol.directional_shadow_max_distance = sombra_cfg[qual]; amb.glow_enabled = qual > 0; if rapidez: rapidez.ligado = true
	mundo.alvo_chave = Vector2i(99999, 99999)
	alvo_esc = get_viewport().scaling_3d_scale; mundo.capim_raio = [0, 2, 3][qual]; mundo.capim_dens = [0.0, .7, 1.0][qual]
	for k in mundo.capim: mundo.capim[k].queue_free()
	mundo.capim.clear()
func _cedro() -> void: (mundo.get_meta("cedro_agua") as Node3D).visible = cedro_cheio
func _na_agua(g: Vector2) -> bool:
	if not cedro_cheio or absf(g.x + 6500) > 5000 or absf(g.y - 300) > 5000: return false
	var D: Dictionary = mundo.get_meta("cedro")
	if carro.global_position.y > D.agua - .7: return false
	if _margem.is_empty(): for q in D.margem: _margem.append(Vector2(q[0], q[1]))
	return Geometry2D.is_point_in_polygon(g, _margem)
func _trocar() -> void: carro.escada = escada; carro.montar(ids[sel], cores[cor]); carro.luzes(noite); carro.tocar(jogando)
func ir(i: int) -> void:
	lugar = i; destino = mundo.mapa.pontos[i][1]; carregando = true; carro.freeze = true; trafego.limpar(); var g := Vector2(destino[0], destino[1]); mundo.recentrar(g); carro.global_position = mundo.local(g, mundo.h_longe(g.x, g.y) + 3); mundo.alvo_chave = Vector2i(99999, 99999)
func botao(n: String) -> void:
	match n:
		"cam": modo_cam = (modo_cam + 1) % 3
		"menu": jogando = false; hud.visible = false; hud.toques.clear(); menu.visible = true; carro.freeze = true; carro.tocar(false)
		"volta": _voltar()
		"mapa": if not carregando: hud.toques.clear(); hud.visible = false; get_tree().paused = true; mapa_tela.abrir()
func mapa_fechado() -> void: get_tree().paused = false; hud.visible = true
func _voltar() -> void:
	# devolve para a via mais proxima, virado no sentido em que estava
	var g := mundo.global2d(carro.global_position); var c := Mundo.chave(g); var m := 1e18; var r = null; var fr := -carro.global_transform.basis.z; var f2 := Vector2(fr.x, fr.z)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			var k := c + Vector2i(dx, dz); var b = mundo.blocos.get(k)
			if b:
				for v in b.vias:
					for j in v.p.size() - 1: var o := Vector2(k) * Mundo.CS; var q := Geometry2D.get_closest_point_to_segment(g, o + v.p[j], o + v.p[j + 1]); var yq := Mundo._y_seg(v, j, q - o, b.H); var e := q.distance_squared_to(g) + pow((yq - carro.global_position.y) * 3.0, 2); if e < m: m = e; r = [q, (v.p[j + 1] - v.p[j]).normalized(), yq, v.fl & 1, v.w]
	if r == null: ir(lugar); return
	if gps.ativo and not gps.rota.is_empty() and gps.desvio < 40: # com GPS: vira para o lado da rota
		var i := clampi(gps.i_at, 0, gps.rota.pts.size() - 2); f2 = gps.rota.pts[i + 1] - gps.rota.pts[i]
	var d: Vector2 = r[1] if r[3] or r[1].dot(f2) > 0 else -r[1]; trafego.abrir_espaco(mundo.local(r[0], r[2]), 60.0); carro.colocar(r[0] + Vector2(-d.y, d.x) * minf(1.8, r[4] * .22), atan2(d.x, d.y), r[2]); hud.avisar("De volta à pista")
func _physics_process(dt: float) -> void:
	if not is_instance_valid(mundo): return
	var g := mundo.global2d(carro.global_position)
	if not carregando: mundo.recentrar(g); g = mundo.global2d(carro.global_position)
	mundo.colisores(g, dt)
	if jogando and not carregando:
		if not has_meta("auto"): hud.comandos(dt)
		if carro.capotado > 2.5: _voltar()
		if _na_agua(g): _voltar(); hud.avisar("Caiu no açude!")
		var y := mundo.altura(g)
		if carro.global_position.y < y - 8: carro.colocar(g, carro.global_rotation.y + PI)
		if not mundo.indice.has(Mundo.chave(g)):
			fora_t += dt; hud.avisar("Fim do mapa: volte para a pista")
			if fora_t > 4: fora_t = 0; ir(lugar)
		else: fora_t = 0
		if not mundo.pronto_em(g):
			if not mundo.blocos.has(Mundo.chave(g)) and mundo.indice.has(Mundo.chave(g)): carro.freeze = true
		elif carro.freeze: carro.freeze = false
func _process(dt: float) -> void:
	var g := mundo.global2d(carro.get_global_transform_interpolated().origin); mundo.atualizar(g, carregando, Vector2(carro.linear_velocity.x, carro.linear_velocity.z) if jogando else Vector2.ZERO); Marcos.assentar(mundo)
	if carregando:
		tela.text = "Carregando %s…" % mundo.mapa.pontos[lugar][0]; tela.visible = true
		if mundo.pronto_em(Vector2(destino[0], destino[1])) and mundo.blocos.has(Mundo.chave(Vector2(destino[0], destino[1]))) and mundo.blocos[Mundo.chave(Vector2(destino[0], destino[1]))].has("corpo") and get_tree().get_frame() % 3 == 0:
			carregando = false; tela.visible = false; carro.colocar(Vector2(destino[0], destino[1]) + Vector2(-cos(destino[2]), sin(destino[2])) * 2.0, destino[2]); carro.position.y -= .3; carro.freeze = not jogando
	if passa and jogando: hora = fmod(hora + dt / 45.0, 24.0)
	# resolucao automatica: segura a fluidez sem o jogador mexer em nada
	if jogando and not carregando:
		var fps := Engine.get_frames_per_second(); var v := get_viewport(); lento = lento + dt if fps < 38 else 0.0; rapido = rapido + dt if fps > 55 else 0.0
		if lento > 2.0 and v.scaling_3d_scale > .55: v.scaling_3d_scale -= .08; lento = 0.0
		elif rapido > 6.0 and v.scaling_3d_scale < alvo_esc: v.scaling_3d_scale = minf(v.scaling_3d_scale + .05, alvo_esc); rapido = 0.0
	_ti -= dt
	if _ti < 0:
		var ff := -carro.global_transform.basis.z; gps.seguir(g, Vector2(ff.x, ff.z).normalized(), .25, carro.kmh)
	if _ti < 0: _ti = .25; _luz(); _info(g)
	var hz := 120 if carro.kmh > (260.0 if Engine.physics_ticks_per_second == 60 else 200.0) else 60
	if Engine.physics_ticks_per_second != hz: Engine.physics_ticks_per_second = hz
	_camera(dt); rapidez.passo(dt, jogando and not carregando and not carro.freeze, noite)
func _info(g: Vector2) -> void:
	if not jogando: return
	var r := mundo.na_rota(g); var t := ""
	if r[1] < 60: t = ("%s · km %.1f · Quixadá a %.1f km" % ["BR-116" if r[0] < mundo.mapa.km_br122 else "BR-122", r[0] - (1.42 if r[0] < mundo.mapa.km_br122 else mundo.mapa.km_br122), mundo.mapa.km - r[0]]) if r[0] > 1.42 else "Fortaleza · Quixadá a %.1f km" % (mundo.mapa.km - r[0])
	else:
		var m := 1e18; for p in mundo.mapa.pontos: var e := Vector2(p[1][0], p[1][1]).distance_squared_to(g); if e < m: m = e; t = "Perto de " + p[0]
	if gps.ativo and t.contains(" · Quixadá"): t = t.split(" · Quixadá")[0]
	hud.info = {local = t, hora = "%02d:%02d" % [int(hora), int(fmod(hora, 1.0) * 60)]}
func _luz() -> void:
	var el := sin((hora - 6.0) / 12.0 * PI); noite = smoothstep(.14, -.10, el); var p := smoothstep(.55, .02, el) * (1 - noite); RenderingServer.global_shader_parameter_set("noite", noite)
	if mundo and mundo.has_meta("cedro_luz"): for l: OmniLight3D in mundo.get_meta("cedro_luz"): l.visible = noite > .15; l.light_energy = noite * 6.0
	var az := deg_to_rad(80 - (hora - 6) / 12.0 * 140)
	if el > -.06: sol.rotation = Vector3(-maxf(asin(clampf(el, .05, 1)), .06), az, 0); sol.light_energy = 2.0 * smoothstep(-.06, .30, el) ; sol.light_color = Color(1, .96, .88).lerp(Color(1, .55, .25), p)
	else: sol.rotation = Vector3(-.9, .6, 0); sol.light_energy = .10; sol.light_color = Color(.55, .68, 1)
	var bx := Color(.60, .73, .88).lerp(Color(.95, .56, .30), p).lerp(Color(.085, .080, .115), noite)
	for e: Array in [["alto", Color(.085, .25, .60).lerp(Color(.13, .17, .42), p).lerp(Color(.014, .022, .060), noite)], ["baixo", bx], ["sol_cor", sol.light_color], ["sol_dir", sol.global_basis.z], ["noite", noite], ["tempo", Time.get_ticks_msec() / 1000.0]]: ceu.set_shader_parameter(e[0], e[1])
	amb.ambient_light_color = Color(.80, .84, .92).lerp(Color(.85, .66, .56), p).lerp(Color(.36, .42, .62), noite); amb.ambient_light_energy = lerpf(lerpf(.60, .5, p), .95, noite); amb.fog_light_color = Color(.66, .74, .82).lerp(Color(.85, .55, .35), p).lerp(Color(.045, .048, .075), noite); amb.fog_light_energy = 1.0; amb.fog_density = .00013
	carro.luzes(noite); trafego.luzes(noite)
	var l := mundo.postes_perto(mundo.global2d(carro.global_position), 5) if noite > .05 else []
	for i in 5: postes[i].visible = i < l.size(); if i < l.size(): postes[i].position = l[i][1]; postes[i].light_energy = noite * 2.0
func _camera(dt: float) -> void:
	var T := carro.get_global_transform_interpolated(); var p := T.origin
	if not jogando or carregando:
		girar += dt * .12; var a := T.basis.get_euler().y + girar; var alvo := p + Vector3(sin(a) * 5.4, 1.5, cos(a) * 5.4); cam.position = alvo; cam.look_at(p + Vector3(0, .6, 0)); cam.h_offset = 1.0; cam.fov = 48; return
	cam.h_offset = 0
	var fr := -T.basis.z; var v := carro.kmh; var ace := clampf((v - _va) / 3.6 / maxf(dt, .001), -30, 30); _va = v; _puxa = lerpf(_puxa, ace, 1 - exp(-dt * 3)); var fv := 1.0 - exp(-v / 130.0)
	cam.fov = lerpf(cam.fov, 60 + fv * 30 + clampf((v - 200) / 480, 0, 1) * 12 + (6 if carro.nitro and carro.tanque > 0 else 0), 1 - exp(-dt * 4))
	if modo_cam == 2: cam.global_transform = T * Transform3D(Basis.IDENTITY, Vector3(0, 1.05, -carro.J.L * .32)); cam.position += rapidez.tremor() * .5; return
	var d := (5.5 if modo_cam == 0 else 8.2) - fv * .7 + clampf(_puxa * .07, -.5, 1.1); var h := (1.9 if modo_cam == 0 else 3.1) - fv * .55; var pl := Vector3(fr.x, 0, fr.z).normalized(); var vv := carro.linear_velocity; vv.y = 0
	if vv.length() > 6 and vv.dot(pl) > 0: pl = pl.lerp(vv.normalized(), .45).normalized()
	var at: Vector3 = get_meta("cdir", pl); at = at.slerp(pl, 1 - exp(-dt * 6)) if at.dot(pl) > -.95 else pl; set_meta("cdir", at)
	var q := p - at * d + Vector3(0, h, 0); var rq := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.3, 0), q, 3); var hit := get_world_3d().direct_space_state.intersect_ray(rq)
	if hit: q = hit.position + hit.normal * .25
	var tr := .012 * clampf(v / 120, 0, 1) if carro.piso.tipo in [1, 2, 3] else 0.0; cam.position = q + Vector3(randf() - .5, randf() - .5, 0) * tr + rapidez.tremor(); cam.look_at(p + Vector3(0, 1.05, 0) + at * 3.5)
# ------------------------------------------------------------------ menu
func _menu(cl: CanvasLayer) -> void:
	menu = Control.new(); menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); menu.mouse_filter = Control.MOUSE_FILTER_IGNORE; cl.add_child(menu)
	tela = Label.new(); tela.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM); tela.grow_horizontal = Control.GROW_DIRECTION_BOTH; tela.position.y -= 70; tela.add_theme_font_size_override("font_size", 28); tela.add_theme_constant_override("outline_size", 8); tela.add_theme_color_override("font_outline_color", Color(0, 0, 0, .6)); cl.add_child(tela)
	var pn := PanelContainer.new(); var sb := StyleBoxFlat.new(); sb.bg_color = Color(.03, .05, .08, .86); sb.border_width_right = 5; sb.border_color = Color(1, .62, .08); sb.content_margin_left = 44; sb.content_margin_right = 34; sb.content_margin_top = 22; sb.content_margin_bottom = 22; pn.add_theme_stylebox_override("panel", sb); pn.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE); pn.custom_minimum_size.x = 660; menu.add_child(pn)
	var vb := VBoxContainer.new(); vb.add_theme_constant_override("separation", 12); vb.alignment = BoxContainer.ALIGNMENT_CENTER; pn.add_child(vb)
	var t := Label.new(); t.text = "ASFALTO & CARROÇAL"; t.add_theme_font_size_override("font_size", 40); t.add_theme_color_override("font_color", Color(1, .68, .12)); vb.add_child(t); var st := Label.new(); st.text = "Fortaleza → Quixadá pela BR-116"; st.add_theme_font_size_override("font_size", 20); vb.add_child(st)
	var par := func() -> HBoxContainer: var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); vb.add_child(h); return h
	_linha(vb, "carro", "Carro", func(d): sel = posmod(sel + d, ids.size()); _trocar(); carro.freeze = true)
	_linha(vb, "lugar", "Local", func(d): ir(posmod(lugar + d, mundo.mapa.pontos.size())))
	var h1: HBoxContainer = par.call(); var h2: HBoxContainer = par.call(); var h3: HBoxContainer = par.call()
	_linha(h1, "cor", "Cor", func(d): cor = posmod(cor + d, cores.size()); carro.cor = cores[cor]; Carro.pintar(carro.vis, cores[cor]), true)
	_linha(h1, "hora", "Hora", func(d): hora = fposmod(roundf(hora) + d * 2, 24); _luz(), true)
	_linha(h2, "qual", "Gráficos", func(d): qual = posmod(qual + d, 3); _qualidade(), true)
	_linha(h2, "giro", "Giro", func(d): giro = clampi(giro + d, 1, 10); carro.sens = giro; _salvar(), true)
	_linha(h3, "trafego", "Tráfego", func(_d): trafego_on = not trafego_on; trafego.ligado = trafego_on; _salvar(), true)
	_linha(vb, "cedro", "Cedro", func(_d): cedro_cheio = not cedro_cheio; _cedro(); _salvar())
	_linha(h3, "escada", "Escada", func(_d): escada = not escada; carro.por_escada(escada); _salvar(), true)
	var b := Button.new(); b.text = "DIRIGIR"; b.custom_minimum_size.y = 76; b.add_theme_font_size_override("font_size", 34); _estilo(b, Color(1, .60, .05), Color(.05, .05, .05)); b.pressed.connect(dirigir); vb.add_child(b); _rot()
	var cr := Label.new(); cr.text = "Mapa: © OpenStreetMap, Overture Maps · Relevo: SRTM · Satélite: CBERS-4A/INPE · Alturas: Google Open Buildings (CC BY 4.0)\nCarros (CC BY 4.0, Sketchfab): B.M.A, egomes, Laerte.Hubaleque, soujagah,\nwinterborn, David_Holiday, Lexyc16, own.guest, DanielZhabotinsky"; cr.add_theme_font_size_override("font_size", 13); cr.modulate.a = .6; vb.add_child(cr)
func _estilo(b: Button, bg: Color, fg: Color) -> void:
	for e in ["normal", "hover", "pressed"]: var s := StyleBoxFlat.new(); s.bg_color = bg.lightened(.12) if e == "hover" else bg.darkened(.2) if e == "pressed" else bg; s.set_corner_radius_all(6); b.add_theme_stylebox_override(e, s)
	for e in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]: b.add_theme_color_override(e, fg)
	b.focus_mode = Control.FOCUS_NONE
func _linha(vb: Control, id: String, nome: String, f: Callable, curta := false) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 8 if not curta else 4); h.size_flags_horizontal = Control.SIZE_EXPAND_FILL; vb.add_child(h); linhas[id] = h; var n := Label.new(); n.text = nome; n.custom_minimum_size.x = 100 if not curta else 74; n.add_theme_font_size_override("font_size", 20 if not curta else 17); n.modulate.a = .7; h.add_child(n)
	var a := Button.new(); a.text = "◀"; var l := Label.new(); l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.add_theme_font_size_override("font_size", 23 if not curta else 19); l.clip_text = true; var b := Button.new(); b.text = "▶"
	for x in [[a, -1], [b, 1]]: x[0].custom_minimum_size = Vector2(64 if not curta else 50, 58); x[0].add_theme_font_size_override("font_size", 24); _estilo(x[0], Color(.13, .18, .25), Color.WHITE); x[0].pressed.connect(func(): f.call(x[1]); _rot())
	h.add_child(a); h.add_child(l); h.add_child(b); rotulos[id] = l
func _rot() -> void:
	if carro.F.is_empty(): return
	var F: Dictionary = carro.F; rotulos.carro.text = "%s · até %d km/h" % [F.nome, F.vmax]; rotulos.cor.text = ["Vermelho", "Azul", "Laranja", "Preto", "Branco", "Verde", "Roxo"][cor]; rotulos.cor.add_theme_color_override("font_color", cores[cor].lightened(.45)); rotulos.lugar.text = mundo.mapa.pontos[lugar][0]; rotulos.hora.text = "%02d:00" % int(hora); rotulos.giro.text = "%d de 10" % giro; rotulos.qual.text = ["Baixo", "Médio", "Alto"][qual]
	rotulos.cedro.text = "Açude com água" if cedro_cheio else "Açude seco"; rotulos.trafego.text = "Com" if trafego_on else "Sem"; rotulos.escada.text = "Com" if escada else "Sem"; linhas.escada.modulate.a = 1.0 if ids[sel] == "uno" else 0.0
	for b in linhas.escada.get_children(): if b is Button: b.disabled = ids[sel] != "uno"
func dirigir() -> void: trafego.abrir_espaco(carro.global_position, 60.0); jogando = true; menu.visible = false; hud.visible = true; carro.freeze = carregando; carro.tocar(true); _salvar()
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_GO_BACK_REQUEST:
		if mapa_tela.visible: mapa_tela.fechar()
		elif jogando: botao("menu")
		else: get_tree().quit()
