class_name MapaGps
extends Control
## Mapa em tela cheia: arrasta com um dedo, zoom com dois, toque marca o destino.
var jogo; var gps: Gps; var mundo: Mundo; var carro: Carro; var est: Estrada
var centro := Vector2.ZERO; var z := .05; var _faixa := 0.0; var toques := {}; var _mexeu := false; var _ini := Vector2.ZERO; var base: Node2D; var nos := {}; var agua: Array = []; var fonte: Font; var marca = null; var _dt := 0.0
var painel: PanelContainer; var l_nome: Label; var l_info: Label; var b_ir: Button; var b_lim: Button; var lista: PanelContainer
const COR := {0: Color(.95, .80, .42), 1: Color(.90, .72, .45), 2: Color(.72, .45, .28), 3: Color(1.0, .66, .16), 4: Color(.82, .86, .92), 5: Color(.80, .67, .48), 6: Color(.62, .42, .28), 7: Color(1.0, .66, .16), 8: Color(.50, .56, .64), 9: Color(.52, .46, .36), 10: Color(.44, .32, .23), 11: Color(1.0, .66, .16)}
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_STOP; process_mode = Node.PROCESS_MODE_ALWAYS; fonte = ThemeDB.fallback_font; clip_contents = true; visible = false
	var fd := ColorRect.new(); fd.color = Color(.10, .125, .15); fd.set_anchors_and_offsets_preset(PRESET_FULL_RECT); fd.mouse_filter = MOUSE_FILTER_IGNORE; fd.z_index = -10; add_child(fd)
	base = Node2D.new(); base.z_index = -8; add_child(base)
	for a in est.dados.agua:
		var p := PackedVector2Array(); for i in range(0, a.size() - 2, 2): p.append(Vector2(a[i], a[i + 1]))
		var tr := Geometry2D.triangulate_polygon(p); if tr.size(): var pl := Polygon2D.new(); pl.polygon = p; pl.color = Color(.13, .30, .44); base.add_child(pl)
	painel = PanelContainer.new(); painel.add_theme_stylebox_override("panel", _cx()); add_child(painel); painel.set_anchors_and_offsets_preset(PRESET_CENTER_BOTTOM); painel.grow_horizontal = GROW_DIRECTION_BOTH; painel.grow_vertical = GROW_DIRECTION_BEGIN; painel.offset_bottom = -18
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 22); painel.add_child(h); var v := VBoxContainer.new(); v.custom_minimum_size.x = 390; h.add_child(v); l_nome = _rot(26); l_nome.clip_text = true; v.add_child(l_nome); l_info = _rot(20); l_info.modulate = Color(.75, .85, 1); v.add_child(l_info)
	b_ir = _bt("INICIAR ROTA", Color(1, .60, .05), Color(.05, .05, .05), Vector2(220, 74)); b_ir.pressed.connect(func(): gps.ativo = true; fechar()); h.add_child(b_ir)
	b_lim = _bt("LIMPAR", Color(.20, .25, .33), Color.WHITE, Vector2(130, 74)); b_lim.pressed.connect(func(): marca = null; gps.limpar()); h.add_child(b_lim); painel.visible = false
	var col := VBoxContainer.new(); col.add_theme_constant_override("separation", 12); add_child(col); col.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT); col.offset_left = -112; col.offset_right = -22; col.offset_top = 22; col.grow_horizontal = GROW_DIRECTION_BEGIN
	for e: Array in [["✕", fechar], ["+", func(): zoom(1.7, size * .5)], ["−", func(): zoom(1 / 1.7, size * .5)], ["◎", func(): centro = mundo.global2d(carro.global_position); z = maxf(z, .12)]]:
		var b := _bt(e[0], Color(.10, .14, .20, .95), Color.WHITE, Vector2(84, 78)); b.add_theme_font_size_override("font_size", 36); b.pressed.connect(e[1]); col.add_child(b)
	lista = PanelContainer.new(); lista.add_theme_stylebox_override("panel", _cx()); add_child(lista); lista.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE); lista.offset_right = 320; lista.offset_left = 0
	var sv := VBoxContainer.new(); lista.add_child(sv); var ti := _rot(24); ti.text = "Destinos"; ti.modulate = Color(1, .75, .25); sv.add_child(ti); var sc := ScrollContainer.new(); sc.size_flags_vertical = SIZE_EXPAND_FILL; sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; sv.add_child(sc); var li := VBoxContainer.new(); li.size_flags_horizontal = SIZE_EXPAND_FILL; li.add_theme_constant_override("separation", 7); sc.add_child(li)
	var ds := []; for p in mundo.mapa.pontos: ds.append([p[0], Vector2(p[1][0], p[1][1])])
	for c in est.dados.cidades: if c[3] <= 1 and not c[0] in ["Fortaleza", "Quixadá"]: ds.append([c[0], Vector2(c[1], c[2])])
	for d: Array in ds:
		var b := _bt(d[0], Color(.12, .17, .24), Color.WHITE, Vector2(0, 54)); b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.clip_text = true; b.add_theme_font_size_override("font_size", 19); b.mouse_filter = MOUSE_FILTER_PASS; b.size_flags_horizontal = SIZE_EXPAND_FILL; b.pressed.connect(func(): marcar(d[1], d[0]); _enquadrar()); li.add_child(b)
	gps.mudou.connect(func(): _painel(); if visible and not gps.rota.is_empty() and _dt > 0: _enquadrar(); _dt = 0.0)
func _cx() -> StyleBoxFlat: var s := StyleBoxFlat.new(); s.bg_color = Color(.04, .06, .09, .93); s.set_corner_radius_all(10); s.content_margin_left = 18; s.content_margin_right = 18; s.content_margin_top = 12; s.content_margin_bottom = 12; return s
func _rot(t: int) -> Label: var l := Label.new(); l.add_theme_font_size_override("font_size", t); return l
func _bt(t: String, bg: Color, fg: Color, tam: Vector2) -> Button: var b := Button.new(); b.text = t; b.custom_minimum_size = tam; b.add_theme_font_size_override("font_size", 24); jogo._estilo(b, bg, fg); return b
func abrir() -> void:
	visible = true; centro = mundo.global2d(carro.global_position); z = .09; marca = gps.destino; toques.clear(); _painel()
	if not gps.rota.is_empty(): _enquadrar()
func fechar() -> void: visible = false; toques.clear(); jogo.mapa_fechado()
func marcar(g: Vector2, nome := "") -> void:
	if not gps.pronto: return
	var q := gps.perto(g)
	if q.is_empty() or q.d > 3000: l_nome.text = "Sem rua por aqui"; painel.visible = true; return
	marca = q.p; var nm := nome if nome != "" else gps.nome_via(q.t); var fr := -carro.global_transform.basis.z; gps.ativo = false; _dt = 1.0; gps.ir_para(q.p, nm, mundo.global2d(carro.global_position), Vector2(fr.x, fr.z).normalized()); _painel()
func _painel() -> void:
	painel.visible = marca != null or gps.destino != null
	if gps.destino == null: marca = null; painel.visible = false; return
	l_nome.text = gps.nome_dest; var ok := not gps.rota.is_empty() and not gps.ocupado(); b_ir.disabled = not ok; b_ir.text = "CONTINUAR" if gps.ativo else "INICIAR ROTA"
	if gps.falhou(): l_info.text = "Não achei caminho até lá"
	elif not ok: l_info.text = "Calculando a rota…"
	else: var mi := int(ceil(gps.rota.tempo / 60.0)); l_info.text = "%s · cerca de %s" % [gps.dist_txt(gps.falta), "%d min" % mi if mi < 60 else "%d h %02d min" % [mi / 60, mi % 60]]
func _enquadrar() -> void:
	var r := Rect2(marca if marca != null else centro, Vector2.ZERO).expand(mundo.global2d(carro.global_position))
	if not gps.rota.is_empty(): for p in gps.rota.pts: r = r.expand(p)
	var ut := size - Vector2(520, 260); z = clampf(minf(ut.x / maxf(r.size.x, 200), ut.y / maxf(r.size.y, 200)), .0035, .8); centro = r.get_center() - Vector2(90, -50) / z
func zoom(f: float, c: Vector2) -> void: var g := _g(c); z = clampf(z * f, .0035, 1.6); centro = g - (c - size * .5) / z
func _g(p: Vector2) -> Vector2: return centro + (p - size * .5) / z
func _p(g: Vector2) -> Vector2: return (g - centro) * z + size * .5
func _sobre_ui(p: Vector2) -> bool:
	if lista.get_global_rect().has_point(p) or (painel.visible and painel.get_global_rect().has_point(p)): return true
	return Rect2(size.x - 124, 0, 124, 400).has_point(p)
func _input(e: InputEvent) -> void:
	if not visible: return
	if e is InputEventKey and e.pressed and e.physical_keycode in [KEY_ESCAPE, KEY_M]: fechar(); get_viewport().set_input_as_handled()
	elif e is InputEventScreenTouch:
		if e.pressed:
			if _sobre_ui(e.position): return
			if toques.is_empty(): _mexeu = false; _ini = e.position
			else: _mexeu = true
			toques[e.index] = e.position
		elif toques.has(e.index):
			toques.erase(e.index)
			if toques.is_empty() and not _mexeu: marcar(_g(e.position))
	elif e is InputEventScreenDrag and toques.has(e.index):
		if toques.size() == 1:
			if not _mexeu and e.position.distance_to(_ini) > 14: _mexeu = true
			if _mexeu: centro -= (e.position - toques[e.index]) / z
		else:
			var o: Vector2 = Vector2.ZERO; for k in toques: if k != e.index: o = toques[k]
			var a: Vector2 = toques[e.index]; var g := _g((a + o) * .5); z = clampf(z * e.position.distance_to(o) / maxf(a.distance_to(o), 10), .0035, 1.6); centro = g - ((e.position + o) * .5 - size * .5) / z
		toques[e.index] = e.position
	elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and not _sobre_ui(e.position): zoom(1.2 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1 / 1.2, e.position)
func _process(_d: float) -> void:
	if not visible: return
	base.position = size * .5 - centro * z; base.scale = Vector2(z, z); var fx: float = roundf(log(z) / log(1.5)); var muda := fx != _faixa; _faixa = fx
	if gps.pronto:
		var a := _g(Vector2.ZERO) / Gps.CEL; var b := _g(size) / Gps.CEL; var vis := {}
		for k: Vector2i in gps.celulas:
			if k.x < floori(a.x) - 1 or k.y < floori(a.y) - 1 or k.x > ceili(b.x) or k.y > ceili(b.y): continue
			for nv in 3:
				if (nv == 1 and z < .010) or (nv == 2 and z < .045): continue
				var id := [k, nv]; vis[id] = 1
				if not nos.has(id): var n := Node2D.new(); n.position = Vector2(k) * Gps.CEL; n.z_index = 2 - nv; n.draw.connect(_cel.bind(n, k, nv)); base.add_child(n); nos[id] = n
				elif muda: nos[id].queue_redraw()
		for id in nos.keys(): if not vis.has(id): nos[id].queue_free(); nos.erase(id)
	queue_redraw()
func _cel(n: Node2D, k: Vector2i, nv: int) -> void:
	var G: Dictionary = gps.celulas[k][1]; var zf := pow(1.5, _faixa); var lg: float = [maxf(3.2, 11 * zf), maxf(1.6, 8.5 * zf), maxf(1.0, 6.0 * zf)][nv] / zf
	for s in 4: if G.has(nv * 4 + s): n.draw_multiline(G[nv * 4 + s], COR[nv * 4 + s], lg * (1.35 if s == 3 else 1.0))
func _txt(p: Vector2, t: String, s: int, c := Color.WHITE) -> void: var q := p - Vector2(fonte.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x * .5, 0); draw_string_outline(fonte, q, t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, 7, Color(.03, .05, .08, .95)); draw_string(fonte, q, t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, c)
func _draw() -> void:
	var tela := Rect2(Vector2.ZERO, size).grow(60)
	if not gps.pronto: _txt(size * .5, "Carregando o mapa…", 30)
	if not gps.rota.is_empty():
		var P: PackedVector2Array = gps.rota.pts; var L := PackedVector2Array(); var ant := Vector2(1e9, 1e9)
		for i in range(gps.i_at if gps.ativo else 0, P.size()):
			var q := _p(P[i]); if q.distance_squared_to(ant) > 9 or i == P.size() - 1: L.append(q); ant = q
		if L.size() > 1: draw_polyline(L, Color(.02, .10, .28), 13, true); draw_polyline(L, Color(.18, .62, 1), 8, true)
	var ocup: Array[Rect2] = []
	for o in est.dados.objetos:
		if z > .05 and o.t in ["posto", "prf", "radar"]:
			var q := _p(Vector2(o.x, o.z)); if not tela.has_point(q): continue
			draw_circle(q, 11, Color(.05, .45, .25) if o.t == "posto" else Color(.10, .25, .65) if o.t == "prf" else Color(.75, .2, .1)); _mini(q + Vector2(0, 6), {posto = "P", prf = "PRF", radar = "R"}[o.t], 15 if o.t != "prf" else 10)
	for p in mundo.mapa.pontos:
		if p[0].begins_with("Açude") or p[0].begins_with("Galinha"): var q := _p(Vector2(p[1][0], p[1][1])); if tela.has_point(q): draw_circle(q, 8, Color(.95, .4, .25)); _rotulo(ocup, q + Vector2(0, -14), p[0].split(" - ")[0], 20, Color(1, .82, .6))
	for nv in 4:
		if nv >= 2 and z < [0, 0, .018, .035][nv]: break
		for c in est.dados.cidades: if c[3] == nv: var q := _p(Vector2(c[1], c[2])); if tela.has_point(q): _rotulo(ocup, q, c[0], [28, 23, 18, 16][nv], Color(1, 1, 1, .95))
	if marca != null: var q := _p(marca); draw_colored_polygon(PackedVector2Array([q, q + Vector2(-13, -26), q + Vector2(13, -26)]), Color(.95, .15, .12)); draw_circle(q + Vector2(0, -32), 17, Color(.95, .15, .12)); draw_circle(q + Vector2(0, -32), 7, Color.WHITE)
	var g := _p(mundo.global2d(carro.global_position)); var fr := -carro.global_transform.basis.z; var a := Vector2(fr.x, fr.z).angle() + PI / 2; var s := PackedVector2Array()
	for v: Vector2 in [Vector2(0, -20), Vector2(14, 15), Vector2(0, 7), Vector2(-14, 15)]: s.append(g + v.rotated(a))
	draw_circle(g, 26, Color(1, .85, .2, .22)); draw_colored_polygon(s, Color(1, .85, .2)); s.append(s[0]); draw_polyline(s, Color(.1, .1, .1), 2.5, true)
	var m := 100.0; while m * z < 90: m *= 2.5 if str(m).begins_with("2") else 2.0
	var e := Vector2(350, size.y - 26); draw_line(e, e + Vector2(m * z, 0), Color.WHITE, 3); _mini(e + Vector2(m * z * .5, -8), gps.dist_txt(m), 16)
	if marca == null: _txt(Vector2(size.x * .5 + 60, 46), "Toque no mapa para marcar o destino", 23, Color(1, 1, 1, .85))
func _mini(p: Vector2, t: String, s: int) -> void: draw_string(fonte, p - Vector2(fonte.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x * .5, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, Color.WHITE)
func _rotulo(oc: Array[Rect2], p: Vector2, t: String, s: int, c: Color) -> void:
	var w := fonte.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x; var r := Rect2(p - Vector2(w * .5 + 6, s), Vector2(w + 12, s + 8))
	for x in oc: if x.intersects(r): return
	oc.append(r); _txt(p, t, s, c)
