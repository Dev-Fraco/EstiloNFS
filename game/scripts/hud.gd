class_name Hud
extends Control
## Velocimetro, minimapa e controles de toque (varios dedos ao mesmo tempo).
var jogo; var carro: Carro; var mundo: Mundo
var toques := {}            # dedo -> posicao
var botoes := {}            # nome -> [centro, raio, texto, cor]
var fonte: Font
var _t := 0.0; var mapa_no: Control; var info: Dictionary = {}; var aviso := ""; var aviso_t := 0.0; var toque_ativo := true
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; fonte = ThemeDB.fallback_font
	mapa_no = Control.new(); mapa_no.clip_contents = true; mapa_no.mouse_filter = MOUSE_FILTER_IGNORE; add_child(mapa_no); mapa_no.draw.connect(_mapa); resized.connect(_layout); _layout()
func _layout() -> void:
	var W := size.x; var H := size.y; mapa_no.position = Vector2(34, 26); mapa_no.size = Vector2(230, 190)
	botoes = {esq = [Vector2(120, H - 115), 82.0, "◀", Color(1, 1, 1)], dir = [Vector2(305, H - 115), 82.0, "▶", Color(1, 1, 1)], acel = [Vector2(W - 105, H - 130), 92.0, "ACELERA", Color(.3, 1, .5)], freio = [Vector2(W - 300, H - 95), 72.0, "FREIO", Color(1, .35, .3)], mao = [Vector2(W - 285, H - 255), 54.0, "MÃO", Color(1, .8, .2)], nitro = [Vector2(W - 120, H - 300), 60.0, "NITRO", Color(.25, .7, 1)], cam = [Vector2(W - 60, 60), 38.0, "CÂM", Color(1, 1, 1)], menu = [Vector2(W - 150, 60), 38.0, "MENU", Color(1, 1, 1)], volta = [Vector2(W - 240, 60), 38.0, "PISTA", Color(1, 1, 1)]}
func _input(e: InputEvent) -> void:
	if not visible: return
	if e is InputEventScreenTouch:
		if e.pressed:
			toques[e.index] = e.position; toque_ativo = true
			for n in ["cam", "menu", "volta"]:
				if e.position.distance_to(botoes[n][0]) < botoes[n][1] * 1.25: jogo.botao(n)
		else: toques.erase(e.index)
	elif e is InputEventScreenDrag: toques[e.index] = e.position
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.physical_keycode:
			KEY_C: jogo.botao("cam")
			KEY_ESCAPE: jogo.botao("menu")
			KEY_R: jogo.botao("volta")
func aperta(n: String) -> bool:
	for p in toques.values():
		if p.distance_to(botoes[n][0]) < botoes[n][1] * 1.18: return true
	return false
func comandos(dt: float) -> void:
	var k := func(a: int, b: int) -> bool: return Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b)
	var d := (1.0 if aperta("esq") or k.call(KEY_A, KEY_LEFT) else 0.0) - (1.0 if aperta("dir") or k.call(KEY_D, KEY_RIGHT) else 0.0); var ax := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	if absf(ax) > .15: d = -ax
	carro.dir = move_toward(carro.dir, d, dt * (4.0 if d != 0 else 6.0))
	carro.acel = maxf(1.0 if aperta("acel") or k.call(KEY_W, KEY_UP) else 0.0, Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT)); carro.freio = maxf(1.0 if aperta("freio") or k.call(KEY_S, KEY_DOWN) else 0.0, Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT)); carro.mao = aperta("mao") or Input.is_physical_key_pressed(KEY_SPACE) or Input.is_joy_button_pressed(0, JOY_BUTTON_A); carro.nitro = aperta("nitro") or Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_joy_button_pressed(0, JOY_BUTTON_X)
func avisar(t: String) -> void: aviso = t; aviso_t = 3.5
func _process(dt: float) -> void:
	if not visible: return
	aviso_t -= dt; queue_redraw(); _t -= dt
	if _t < 0: _t = .066; mapa_no.queue_redraw()
func _txt(p: Vector2, t: String, s: int, c := Color.WHITE, al := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	var w := fonte.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x; var q := p - Vector2(w * .5 if al == HORIZONTAL_ALIGNMENT_CENTER else w if al == HORIZONTAL_ALIGNMENT_RIGHT else 0.0, 0); draw_string_outline(fonte, q, t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, 6, Color(0, 0, 0, .55)); draw_string(fonte, q, t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, c)
func _draw() -> void:
	if not carro or carro.rodas.is_empty(): return
	for n in botoes:
		var b: Array = botoes[n]; var on := aperta(n); var p: bool = n in ["cam", "menu", "volta"]; draw_circle(b[0], b[1], Color(b[3], .30 if on else .10)); draw_arc(b[0], b[1], 0, TAU, 40, Color(b[3], .85 if on else .42), 3, true)
		if n == "nitro": draw_arc(b[0], b[1] + 8, -PI / 2, -PI / 2 + TAU * carro.tanque, 40, Color(.25, .75, 1, .95), 7, true)
		_txt(b[0] + Vector2(0, 7 if not n in ["esq", "dir"] else 16), b[2], 15 if p else 46 if n in ["esq", "dir"] else 20, Color(1, 1, 1, .9))
	# velocimetro central
	var c := Vector2(size.x * .335, size.y - 96); var a0 := deg_to_rad(150); var a1 := deg_to_rad(390); draw_arc(c, 112, a0, a1, 60, Color(0, 0, 0, .45), 26, true); var f := clampf(carro.rpm / 7000, 0, 1); draw_arc(c, 112, a0, lerpf(a0, a1, f), 60, Color(.15, .85, 1) if f < .85 else Color(1, .25, .1), 12, true)
	for i in 8: var v := Vector2.from_angle(lerpf(a0, a1, i / 7.0)); draw_line(c + v * 92, c + v * 103, Color(1, 1, 1, .8) if i < 6 else Color(1, .3, .2), 3, true)
	_txt(c + Vector2(0, 14), str(roundi(carro.kmh)), 66); _txt(c + Vector2(0, 42), "km/h", 18, Color(.8, .85, .9)); _txt(c + Vector2(0, 72), "R" if carro.freio > 0 and carro.linear_velocity.dot(-carro.global_transform.basis.z) < -.5 else str(carro.marcha), 26, Color(1, .8, .25))
	var np: String = ["Asfalto", "Calçamento", "Carroçal", "Fora da pista", "Rocha", "Lama seca do Cedro", "Areia"][carro.piso.tipo]
	_txt(Vector2(284, 50), np, 24, [Color(.75, .85, 1), Color(1, .85, .6), Color(1, .6, .35), Color(.9, .8, .5), Color(.8, .8, .8), Color(.9, .7, .5), Color(1, .9, .6)][carro.piso.tipo], HORIZONTAL_ALIGNMENT_LEFT)
	_txt(Vector2(284, 80), info.get("local", ""), 19, Color(.9, .92, .95), HORIZONTAL_ALIGNMENT_LEFT); _txt(Vector2(284, 106), info.get("hora", ""), 19, Color(.9, .92, .95), HORIZONTAL_ALIGNMENT_LEFT)
	if aviso_t > 0: _txt(Vector2(size.x * .5, 150), aviso, 34, Color(1, 1, 1, clampf(aviso_t, 0, 1)))
func _mapa() -> void:
	if not carro or not mundo: return
	var m := mapa_no; var s := m.size; m.draw_rect(Rect2(Vector2.ZERO, s), Color(.04, .06, .09, .72)); var g := mundo.global2d(carro.global_position); var a := -carro.global_rotation.y; var z := lerpf(.42, .24, clampf(carro.kmh / 160, 0, 1)); var ce := s * Vector2(.5, .64); var c := Mundo.chave(g)
	for passo in 2:
		for dx in range(-1, 2):
			for dz in range(-1, 2):
				var k := c + Vector2i(dx, dz); var b = mundo.blocos.get(k)
				if not b: continue
				m.draw_set_transform_matrix(Transform2D(0, ce) * Transform2D(-a, Vector2.ZERO).scaled(Vector2(z, z)) * Transform2D(0, Vector2(k) * Mundo.CS - g))
				for v in b.vias:
					var r: bool = v.fl & 2; if r != (passo == 1): continue
					m.draw_polyline(v.p, Color(.2, .9, 1) if r else [Color(.78, .82, .88), Color(.85, .66, .42), Color(.70, .40, .24)][v.sf], (4.5 if r else 3.2 if v.cl <= 3 else 1.7) / z)
	m.draw_set_transform_matrix(Transform2D.IDENTITY); m.draw_colored_polygon(PackedVector2Array([ce + Vector2(0, -11), ce + Vector2(8, 9), ce + Vector2(0, 4), ce + Vector2(-8, 9)]), Color(1, .85, .2)); m.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, .5), false, 3)
	var nn := ce + Vector2(0, -78).rotated(-a); m.draw_string(fonte, nn.clamp(Vector2(8, 20), s - Vector2(20, 8)), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(1, .4, .35))
