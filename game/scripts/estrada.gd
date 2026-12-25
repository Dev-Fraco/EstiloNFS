class_name Estrada
extends Node3D
## Sinalizacao e obras reais da rodovia: marcos, velocidade, radares, postos, passarelas, defensas, semaforos.
var mundo: Mundo; var carro: Carro; var dados: Dictionary; var grade := {}; var vivos := {}; var _t := 0.0; var M := {}; var malhas := {}; var luzes := []; var radares := []; var relogio := 0.0; var _multa := 0.0
signal aviso(t: String)
func _init() -> void: dados = JSON.parse_string(FileAccess.get_file_as_string("res://data/estrada.json"))
func _mt(c: Color, r := .6, m := 0.0, e := 0.0) -> StandardMaterial3D:
	var x := StandardMaterial3D.new(); x.albedo_color = c; x.roughness = r; x.metallic = m
	if e > 0: x.emission_enabled = true; x.emission = c; x.emission_energy_multiplier = e
	return x
func _ready() -> void:
	for i in dados.objetos.size():
		var o: Dictionary = dados.objetos[i]; var k := Mundo.chave(Vector2(o.x, o.z))
		if not grade.has(k): grade[k] = []
		grade[k].append(i)
	M = {ferrugem = _mt(Color(.20, .10, .06), .5, .6), dorm = _mt(Color(.11, .085, .065), .95), branco = _mt(Color(.88, .88, .86)), verm = _mt(Color(.70, .03, .03)), azul = _mt(Color(.02, .11, .42)), verde = _mt(Color(.01, .25, .11)), amar = _mt(Color(.92, .62, .03)), preto = _mt(Color(.02, .02, .02)), zinco = _mt(Color(.62, .64, .66), .38, .75), cinza = _mt(Color(.42, .43, .44)), vidro = _mt(Color(.06, .09, .11), .08, .3), luzt = _mt(Color(1, .97, .9), .5, 0, .8), mata = _mt(Color(.10, .30, .22)), concreto = mundo.mats.concreto}
	for f in 2:
		var g := []; for c: Color in [Color(1, .05, .03), Color(1, .6, .03), Color(.05, 1, .35)]: g.append(_mt(c * .25, .5, 0, .01)); g[-1].emission = c
		luzes.append(g)
func mover(d: Vector3) -> void: for i in vivos: vivos[i].position += d; vivos[i].reset_physics_interpolation()
func _physics_process(dt: float) -> void:
	relogio += dt; _t -= dt; _multa -= dt
	for f in 2: # ciclo 18 s; o cruzamento oposto alterna
		var x := fmod(relogio + f * 9.0, 18.0); var on := 2 if x < 6.5 else 1 if x < 8.5 else 0
		for q in 3: luzes[f][q].emission_energy_multiplier = 4.0 if q == on else .02
	for r in radares:
		if is_instance_valid(r[0]) and _multa < 0 and not carro.freeze and carro.kmh > r[1] * 1.07 and carro.global_position.distance_to(r[0].global_position) < 13: _multa = 6.0; r[2].light_energy = 9.0; create_tween().tween_property(r[2], "light_energy", 0.0, .35); aviso.emit("Radar! %d km/h onde o limite é %d" % [roundi(carro.kmh), int(r[1])])
	if _t > 0: return
	_t = .3; var g := mundo.global2d(carro.global_position); var c := Mundo.chave(g)
	for i in vivos.keys():
		var o: Dictionary = dados.objetos[i]
		if Vector2(o.x, o.z).distance_squared_to(g) > (44100.0 if o.t == "loja" else 810000.0) or not mundo.blocos.has(Mundo.chave(Vector2(o.x, o.z))): vivos[i].queue_free(); vivos.erase(i)
	radares = radares.filter(func(r): return is_instance_valid(r[0]) and not r[0].is_queued_for_deletion())
	var fila := []
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for i: int in grade.get(c + Vector2i(dx, dz), []):
				var o: Dictionary = dados.objetos[i]; var dd := Vector2(o.x, o.z).distance_squared_to(g)
				if not vivos.has(i) and dd < (32400.0 if o.t == "loja" else 490000.0) and mundo.blocos.has(Mundo.chave(Vector2(o.x, o.z))): fila.append([dd, i])
	fila.sort() # os mais proximos primeiro
	for f: Array in fila.slice(0, 14):
		var o: Dictionary = dados.objetos[f[1]]; var p := Vector2(o.x, o.z); var no := Node3D.new(); no.position = mundo.local(p, mundo.altura(p)); no.rotation.y = o.get("a", 0.0)
		add_child(no); vivos[f[1]] = no; call("_" + o.t, no, o); no.reset_physics_interpolation()
func _cx(no: Node3D, t: Vector3, p: Vector3, m: Material, col := false) -> MeshInstance3D:
	var x := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = t; b.material = m; x.mesh = b; x.position = p; x.visibility_range_end = 750 if t.length() > 3 else 330; no.add_child(x)
	if col: var s := StaticBody3D.new(); s.collision_layer = 2; s.collision_mask = 0; var c := CollisionShape3D.new(); var q := BoxShape3D.new(); q.size = t; c.shape = q; s.position = p; s.add_child(c); no.add_child(s)
	return x
func _cl(no: Node3D, r: float, h: float, p: Vector3, m: Material, frente := false, seg := 20) -> MeshInstance3D:
	var x := MeshInstance3D.new(); var b := CylinderMesh.new(); b.top_radius = r; b.bottom_radius = r; b.height = h; b.radial_segments = seg; b.rings = 1; b.material = m; x.mesh = b; x.position = p; x.visibility_range_end = 400; if frente: x.rotation.x = PI / 2
	no.add_child(x); return x
func _tx(no: Node3D, t: String, p: Vector3, alt: float, c := Color.WHITE, d := 260.0) -> void:
	var l := Label3D.new(); l.text = t; l.font_size = 80; l.pixel_size = alt / 80.0; l.outline_size = 0; l.modulate = c; l.position = p; l.visibility_range_end = d; l.double_sided = false; l.shaded = false; no.add_child(l)
func _poste(no: Node3D, h: float) -> void: _cl(no, .04, h, Vector3(0, h * .5, -.05), M.zinco, false, 8)
# a placa olha para +z local, que aponta para quem vem
func _km(no: Node3D, o: Dictionary) -> void: _poste(no, 1.9); _cx(no, Vector3(.62, .86, .03), Vector3(0, 1.75, 0), M.branco); _cx(no, Vector3(.57, .81, .03), Vector3(0, 1.75, .006), M.azul); _tx(no, "BR-" + o.br, Vector3(0, 1.98, .03), .15, Color.WHITE, 120); _tx(no, "km", Vector3(0, 1.80, .03), .13, Color.WHITE, 120); _tx(no, o.n, Vector3(0, 1.55, .03), .30, Color.WHITE, 160)
func _vel(no: Node3D, o: Dictionary) -> void:
	_poste(no, 2.7); _cl(no, .50, .03, Vector3(0, 2.6, 0), M.verm, true, 28); _cl(no, .40, .03, Vector3(0, 2.6, .006), M.branco, true, 28); _tx(no, o.n, Vector3(0, 2.63, .03), .50, Color(.03, .03, .03)); _tx(no, "km/h", Vector3(0, 2.34, .03), .13, Color(.03, .03, .03), 90)
	if o.has("radar"): _cx(no, Vector3(1.15, .52, .03), Vector3(0, 1.75, 0), M.branco); _tx(no, "FISCALIZAÇÃO\nELETRÔNICA", Vector3(0, 1.75, .03), .17, Color(.03, .03, .03), 140)
func _curva(no: Node3D, o: Dictionary) -> void: _poste(no, 2.5); var a := _cx(no, Vector3(.80, .80, .03), Vector3(0, 2.4, 0), M.preto); a.rotation.z = PI / 4; var b := _cx(no, Vector3(.74, .74, .03), Vector3(0, 2.4, .006), M.amar); b.rotation.z = PI / 4; _seta_m(no, Vector3(0, 2.4, .03), .52, M.preto, o.n == "e", true)
func _seta(no: Node3D, o: Dictionary) -> void: _poste(no, 1.7); _cx(no, Vector3(.55, .72, .03), Vector3(0, 1.45, 0), M.amar); _seta_m(no, Vector3(0, 1.45, .03), .62, M.preto, o.n == "e", false)
func _seta_m(no: Node3D, p: Vector3, t: float, m: Material, esq: bool, dobra: bool) -> void:
	var k := "%s%s" % [esq, dobra]
	if not malhas.has(k):
		var P := PackedVector2Array([Vector2(-.13, -.5), Vector2(.0, -.5), Vector2(.0, .02), Vector2(.17, .02), Vector2(.17, -.14), Vector2(.48, .10), Vector2(.17, .34), Vector2(.17, .16), Vector2(-.13, .16)]) if dobra else PackedVector2Array([Vector2(-.28, .5), Vector2(.02, .5), Vector2(.32, 0), Vector2(.02, -.5), Vector2(-.28, -.5), Vector2(.02, 0)])
		var V := PackedVector3Array(); for i in Geometry2D.triangulate_polygon(P): V.append(Vector3(P[i].x * (-1 if esq else 1), P[i].y, 0))
		var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); var mm := StandardMaterial3D.new(); mm.albedo_color = Color(.02, .02, .02); mm.cull_mode = BaseMaterial3D.CULL_DISABLED; mm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; am.surface_set_material(0, mm); malhas[k] = am
	var x := MeshInstance3D.new(); x.mesh = malhas[k]; x.position = p; x.scale = Vector3(t, t, t); x.visibility_range_end = 200; no.add_child(x)
func _cidade(no: Node3D, o: Dictionary) -> void:
	var w := maxf(2.4, o.n.length() * .27 + .7); for s: float in [-.35, .35]: _cl(no, .05, 3.0, Vector3(w * s, 1.5, -.06), M.zinco, false, 8)
	_cx(no, Vector3(w, .95, .04), Vector3(0, 2.7, 0), M.branco); _cx(no, Vector3(w - .08, .87, .04), Vector3(0, 2.7, .006), M.azul); _tx(no, o.n, Vector3(0, 2.72, .04), .46)
func _radar(no: Node3D, o: Dictionary) -> void:
	_cl(no, .09, 4.4, Vector3(0, 2.2, 0), M.cinza, false, 10); _cx(no, Vector3(.55, .62, .7), Vector3(0, 4.4, 0), M.branco); _cx(no, Vector3(.30, .22, .05), Vector3(0, 4.45, .36), M.vidro); var l := OmniLight3D.new(); l.omni_range = 26; l.light_energy = 0; l.light_color = Color(.9, .95, 1); l.position = Vector3(0, 4.4, .8); no.add_child(l); radares.append([no, float(o.n), l])
func _semaforo(no: Node3D, o: Dictionary) -> void:
	var L: Array = luzes[1 if absf(sin(o.a)) > .707 else 0]; var br := minf(o.w * .6, 5.0); _cl(no, .09, 5.9, Vector3(0, 2.95, 0), M.cinza, false, 10); _cx(no, Vector3(br, .11, .11), Vector3(-br * .5, 5.8, 0), M.cinza)
	for p: Vector3 in [Vector3(-br, 5.25, .1), Vector3(0, 3.1, .16)]:
		_cx(no, Vector3(.36, 1.05, .22), p, M.preto); for i in 3: _cl(no, .115, .05, p + Vector3(0, .32 - i * .32, .12), L[i], true, 14)
func _parada(no: Node3D, _o: Dictionary) -> void:
	_cx(no, Vector3(1.6, .10, 4.0), Vector3(.4, 2.5, 0), M.azul)
	for z: float in [-1.8, 1.8]: _cl(no, .05, 2.5, Vector3(1.0, 1.25, z), M.zinco, false, 8)
	_cx(no, Vector3(.05, 1.5, 3.6), Vector3(1.05, 1.35, 0), M.vidro); _cx(no, Vector3(.42, .08, 2.8), Vector3(.75, .5, 0), M.concreto, true)
func _posto(no: Node3D, o: Dictionary) -> void:
	# frente em +z; nome real do posto; cor da bandeira quando o cadastro informa
	no.position.y = maxf(no.position.y, o.y); var nm: String = o.get("n", "POSTO"); var nl := nm.to_lower(); var c: Material = M.amar if nl.contains("shell") else M.azul if nl.contains("ipiranga") else M.mata if nl.contains("br ") else [M.verm, M.mata, M.azul, M.amar][int(absf(o.x)) % 4]
	_cx(no, Vector3(29, 1.6, 21), Vector3(0, -.74, 0), M.concreto, true); _cx(no, Vector3(17, .75, 9.5), Vector3(-2, 5.3, 2.5), c); _cx(no, Vector3(16.6, .1, 9.1), Vector3(-2, 4.9, 2.5), M.branco); _cx(no, Vector3(17.1, .16, 9.6), Vector3(-2, 5.42, 2.5), M.branco)
	for x: float in [-7.0, 3.0]:
		_cx(no, Vector3(.45, 4.9, .45), Vector3(x, 2.45, 2.5), M.branco, true); _cx(no, Vector3(1.3, .18, 5.6), Vector3(x, .12, 2.5), M.concreto)
		for z: float in [.6, 4.4]: _cx(no, Vector3(.55, 1.6, .9), Vector3(x, 1.0, z), M.branco, true); _cx(no, Vector3(.57, .5, .92), Vector3(x, 1.45, z), c)
		_cx(no, Vector3(1.6, .05, .5), Vector3(x, 4.83, .5), M.luzt); _cx(no, Vector3(1.6, .05, .5), Vector3(x, 4.83, 4.5), M.luzt)
	_cx(no, Vector3(12, 3.5, 5), Vector3(-2, 1.75, -7.3), M.branco, true); _cx(no, Vector3(12.1, .7, 5.1), Vector3(-2, 3.3, -7.3), c); _cx(no, Vector3(8, 2.1, .1), Vector3(-2, 1.25, -4.78), M.vidro); _tx(no, "CONVENIÊNCIA", Vector3(-2, 3.3, -4.7), .5)
	_cx(no, Vector3(2.3, 6.2, .35), Vector3(12, 3.1, 8.5), c, true); for q in 3: _cx(no, Vector3(1.9, .8, .4), Vector3(12, 1.5 + q * 1.0, 8.5), M.preto); _tx(no, ["5,49", "4,29", "6,19"][q], Vector3(12, 1.5 + q * 1.0, 8.72), .55, Color(1, .8, .2))
	_tx(no, nm.to_upper().replace(" ", "\n") if nm.length() < 16 else "POSTO", Vector3(12, 5.2, 8.7), .42); _tx(no, nm.to_upper(), Vector3(-2, 5.3, 7.32), minf(.6, 15.0 / maxf(nm.length(), 1)))
const CORES := {preto = [Color(.03, .03, .035), Color.WHITE], verde = [Color(.02, .30, .12), Color.WHITE], azul = [Color(.03, .13, .42), Color.WHITE], verm = [Color(.62, .04, .03), Color(1, .95, .75)], amar = [Color(.93, .66, .05), Color(.08, .06, .05)], rosa = [Color(.60, .10, .34), Color.WHITE], branco = [Color(.86, .85, .81), Color(.10, .13, .30)], itau = [Color(.90, .40, .03), Color(.03, .08, .35)], bb = [Color(.95, .80, .05), Color(.03, .13, .45)], caixa = [Color(.02, .22, .55), Color(1, .62, .1)]}
var _cor_m := {}
## letreiro com o nome real, na fachada certa. o.m = casa ja tem marquise e caixa de letreiro
func _loja(no: Node3D, o: Dictionary) -> void:
	var b := INF; var g := Vector2(o.x, o.z); var lt := Vector2(cos(o.a), -sin(o.a)); for s: float in [-.5, 0.0, .5]: b = minf(b, mundo.altura(g + lt * s * o.w)) # mesma base da casa, que usa o canto mais baixo
	no.position.y = b + .05; var c: Array = CORES[o.c]; var nm: String = o.n.to_upper(); var w := minf(o.w * .92, maxf(2.2, nm.length() * .42 + .6)); var y := 3.42 if o.m else clampf(o.h - .55, 2.7, 3.6); var al := .84 if o.m else .62; var z := .20 if o.m else .07
	if not _cor_m.has(o.c): _cor_m[o.c] = _mt(c[0], .45, 0, .0)
	if o.g: _cx(no, Vector3(.14, 1.5, .14), Vector3(0, o.h + 1.5, -.3), M.branco); _cx(no, Vector3(.9, .14, .14), Vector3(0, o.h + 1.75, -.3), M.branco); w = minf(o.w * .8, nm.length() * .3 + .4)
	else: _cx(no, Vector3(w, al, .10), Vector3(0, y, z), _cor_m[o.c]).visibility_range_end = 170
	_tx(no, nm, Vector3(0, y, z + .06), minf(al * .62, w / maxf(nm.length(), 1) * 1.35), Color(.12, .12, .14) if o.g else c[1], 110)
## portal da estrada do Cedro (foto de 2025): pilares com base de pedra e arco abatido com telha
func _portal(no: Node3D, o: Dictionary) -> void:
	if not _cor_m.has("cal"): _cor_m.cal = _mt(Color(.80, .77, .69), .9); _cor_m.telha = _mt(Color(.40, .19, .11), .9); _cor_m.pedra = _mt(Color(.25, .235, .215), .95)
	var v: float = o.w * .5 + 1.5; var n := 14
	for s: float in [-1.0, 1.0]:
		_cx(no, Vector3(1.25, 3.2, 1.3), Vector3(s * v, .6, 0), _cor_m.pedra, true); _cx(no, Vector3(1.05, 3.2, 1.1), Vector3(s * v, 3.7, 0), _cor_m.cal, true); _cx(no, Vector3(1.4, .3, 1.35), Vector3(s * v, 5.2, 0), _cor_m.cal)
		_cx(no, Vector3(.12, .9, 7.0), Vector3(s * (v + .3), .45, -4.0), _cor_m.cal, true)
	for i in n:
		var x := (float(i) + .5) / n * 2.0 - 1.0; var y := 5.55 + .95 * (1.0 - x * x); var dx := (v + .9) * 2.0 / n; var inc := atan2(-1.9 * x, v + .9)
		var b := _cx(no, Vector3(dx * 1.06, .85, .95), Vector3(x * (v + .9), y, 0), _cor_m.cal); b.rotation.z = inc; var t := _cx(no, Vector3(dx * 1.06, .14, 1.55), Vector3(x * (v + .9), y + .50, 0), _cor_m.telha); t.rotation.z = inc
func _aviso(no: Node3D, o: Dictionary) -> void:
	for s: float in [-.8, .8]: _cx(no, Vector3(.08, 2.2, .08), Vector3(s, 1.1, -.05), M.zinco)
	_cx(no, Vector3(2.1, 1.25, .05), Vector3(0, 1.75, 0), M.branco); _cx(no, Vector3(2.04, 1.19, .05), Vector3(0, 1.75, .006), M.azul)
	for i in o.l.size(): _tx(no, o.l[i], Vector3(0, 2.12 - i * .36, .04), .24)
## praca: piso, canteiros com meio-fio, arvores, bancos e postes
func _praca(no: Node3D, o: Dictionary) -> void:
	var b := no.position.y; var alt := func(x: float, z: float) -> float: return mundo.altura(Vector2(o.x + x, o.z + z)) - b
	var chao := func(L: Array, dy: float, m: Material) -> void:
		var V := PackedVector3Array(); for i in range(0, L.size(), 2): V.append(Vector3(L[i], alt.call(L[i], L[i + 1]) + dy, L[i + 1]))
		if V.size(): _sup(no, V, m, false)
	if o.has("tj"): chao.call(o.p, .14, _tex_m("praca_clara", "concreto", Color(1.95, 1.8, 1.62), .4)); chao.call(o.tj, .165, mundo.mats.c_tijolao)
	else: chao.call(o.p, .14, _tex_m("praca", "calcada", Color(1.9, 1.75, 1.55), .45))
	chao.call(o.j, .26, _tex_m("canteiro", "sertao", Color(.95, 1.02, .55), .3))
	var meio := func(L: Array, h: float, w: float) -> void:
		var P := []; for i in range(0, L.size(), 2): P.append([o.x + L[i], o.z + L[i + 1]])
		if P.size() > 2: _sup(no, _extr({x = o.x, z = o.z, p = P}, [Vector2(-w, -.3), Vector2(-w, h), Vector2(w, h), Vector2(w, -.3)], func(p: Vector2) -> float: return mundo.altura(p) - b), M.concreto, false)
	meio.call(o.bo, .16, .10); for L: Array in o.b: meio.call(L, .38, .09)
	for tp in 2:
		var L: Array = o.av.filter(func(v): return int(v[2]) == tp); if L.is_empty(): continue
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = mundo.malhas.carnauba if tp else mundo.malhas.juazeiro; mm.instance_count = L.size()
		for i in L.size(): var v: Array = L[i]; mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, v[0] * 3.0).scaled(Vector3.ONE * (.8 + .35 * fmod(absf(v[1]), 1.0))), Vector3(v[0], alt.call(v[0], v[1]) + .1, v[1]))); mm.set_instance_custom_data(i, Color(.85 + .25 * fmod(absf(v[0]), 1.0), .9 + .2 * fmod(absf(v[1]), 1.0), .85, fmod(absf(v[0] * .37), 1.0)))
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.visibility_range_end = 600; no.add_child(mi)
	for v: Array in o.av:
		var s := StaticBody3D.new(); s.collision_layer = 2; s.collision_mask = 0; var cc := CollisionShape3D.new(); var cy := CylinderShape3D.new(); cy.radius = .28; cy.height = 4; cc.shape = cy; s.position = Vector3(v[0], alt.call(v[0], v[1]) + 2.1, v[1]); s.add_child(cc); no.add_child(s)
	for v: Array in o.bc:
		var q := Node3D.new(); q.position = Vector3(v[0], alt.call(v[0], v[1]) + .14, v[1]); q.rotation.y = v[2]; no.add_child(q); _cx(q, Vector3(1.7, .07, .46), Vector3(0, .45, 0), M.concreto); for e: float in [-.6, .6]: _cx(q, Vector3(.12, .45, .40), Vector3(e, .22, 0), M.concreto)
	for v: Array in o.lz:
		var p := Vector3(v[0], alt.call(v[0], v[1]) + .14, v[1]); _cl(no, .055, 4.2, p + Vector3(0, 2.1, 0), M.preto, false, 8); var gl := MeshInstance3D.new(); var e := SphereMesh.new(); e.radius = .20; e.height = .40; e.radial_segments = 12; e.rings = 6; e.material = M.luzt; gl.mesh = e; gl.position = p + Vector3(0, 4.35, 0); gl.visibility_range_end = 300; no.add_child(gl)
func _tex_m(k: String, t: String, c: Color, esc: float) -> StandardMaterial3D:
	if not M.has(k): var m := StandardMaterial3D.new(); m.albedo_texture = load("res://textures/%s_cor.jpg" % t); m.normal_enabled = true; m.normal_texture = load("res://textures/%s_nor.jpg" % t); m.albedo_color = c; m.uv1_triplanar = true; m.uv1_world_triplanar = false; m.uv1_scale = Vector3.ONE * esc; m.roughness = .92; M[k] = m
	return M[k]
## linha do trem real: lastro, dormentes e trilhos
func _trilho(no: Node3D, o: Dictionary) -> void:
	var b := no.position.y; var h := func(p: Vector2) -> float: return mundo.altura(p) - b
	_sup(no, _extr(o, [Vector2(-1.9, -.3), Vector2(-1.25, .12), Vector2(1.25, .12), Vector2(1.9, -.3)], h), _tex_m("lastro", "pedrisco", Color(.62, .58, .55), .5), false)
	for s: float in [-.5, .5]: _sup(no, _extr(o, [Vector2(s - .035, .1), Vector2(s - .035, .26), Vector2(s + .035, .26), Vector2(s + .035, .1)], h), M.ferrugem, false)
	var T := []
	for i in o.p.size() - 1:
		var a := Vector2(o.p[i][0], o.p[i][1]); var e := Vector2(o.p[i + 1][0], o.p[i + 1][1]); var n := maxi(1, int(a.distance_to(e) / .65)); var d := (e - a).normalized()
		for q in n: var p := a.lerp(e, float(q) / n); T.append(Transform3D(Basis(Vector3.UP, atan2(d.x, d.y)), Vector3(p.x - o.x, h.call(p) + .13, p.y - o.z)))
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; var bx := BoxMesh.new(); bx.size = Vector3(1.9, .09, .2); bx.material = M.dorm; mm.mesh = bx; mm.instance_count = T.size(); for i in T.size(): mm.set_instance_transform(i, T[i])
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.visibility_range_end = 160; no.add_child(mi)
func _prf(no: Node3D, o: Dictionary) -> void:
	no.position.y = maxf(no.position.y, o.y); _cx(no, Vector3(25, 1.6, 17), Vector3(0, -.74, 0), M.concreto, true); _cx(no, Vector3(14, 3.6, 7), Vector3(0, 1.85, -3), M.branco, true); _cx(no, Vector3(14.1, .5, 7.1), Vector3(0, 2.9, -3), M.azul); _cx(no, Vector3(14.1, .16, 7.1), Vector3(0, 2.55, -3), M.amar); _cx(no, Vector3(17, .4, 14), Vector3(0, 4.4, 0), M.azul)
	for x: float in [-7.6, 7.6]: _cx(no, Vector3(.4, 4.2, .4), Vector3(x, 2.1, 6.3), M.branco, true)
	for x: float in [-4.5, 0, 4.5]: _cx(no, Vector3(2.4, 1.3, .08), Vector3(x, 1.6, .52), M.vidro)
	_tx(no, o.n, Vector3(0, 4.42, 7.03), .34, Color.WHITE, 400)
func _sup(no: Node3D, V: PackedVector3Array, m: Material, col: bool) -> void:
	var N := PackedVector3Array(); for i in range(0, V.size(), 3): var n := (V[i + 2] - V[i]).cross(V[i + 1] - V[i]).normalized(); N.append_array([n, n, n])
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_NORMAL] = N; var a := ArrayMesh.new(); a.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); a.surface_set_material(0, m); var x := MeshInstance3D.new(); x.mesh = a; no.add_child(x)
	if col: var s := StaticBody3D.new(); s.collision_layer = 2; s.collision_mask = 0; var c := CollisionShape3D.new(); var q := ConcavePolygonShape3D.new(); q.set_faces(V); q.backface_collision = true; c.shape = q; s.add_child(c); no.add_child(s)
## extruda um perfil fechado (x lateral, y altura) ao longo dos pontos
func _extr(o: Dictionary, perf: Array, y0: Callable) -> PackedVector3Array:
	var V := PackedVector3Array(); var P := []; for p in o.p: P.append(Vector2(p[0], p[1]))
	var b := Vector2(o.x, o.z); var ant := []
	for i in P.size():
		var d: Vector2 = ((P[mini(i + 1, P.size() - 1)] - P[maxi(i - 1, 0)]) as Vector2).normalized(); var m := Vector2(-d.y, d.x); var y: float = y0.call(P[i]); var at := []
		for q: Vector2 in perf: var w: Vector2 = P[i] - b + m * q.x; at.append(Vector3(w.x, y + q.y, w.y))
		if i: for q in perf.size(): var r := (q + 1) % perf.size(); V.append_array([ant[q], at[q], at[r], ant[q], at[r], ant[r]])
		ant = at
	return V
func _defensa(no: Node3D, o: Dictionary) -> void:
	var b := no.position.y; var h := func(p: Vector2) -> float: return mundo.altura(p) - b
	_sup(no, _extr(o, [Vector2(-.02, .50), Vector2(.05, .56), Vector2(-.02, .65), Vector2(.05, .74), Vector2(-.02, .82), Vector2(-.05, .82), Vector2(-.05, .50)], h), M.zinco, true)
	for i in o.p.size() - 1:
		var a := Vector2(o.p[i][0], o.p[i][1]); var e := Vector2(o.p[i + 1][0], o.p[i + 1][1]); var n := maxi(1, int(a.distance_to(e) / 4.0))
		for q in n: var p := a.lerp(e, float(q) / n); _cx(no, Vector3(.10, .8, .10), Vector3(p.x - o.x, h.call(p) + .4, p.y - o.z), M.zinco).visibility_range_end = 130
func _muro(no: Node3D, o: Dictionary) -> void: var b := no.position.y; _sup(no, _extr(o, [Vector2(-.30, -.2), Vector2(-.30, .10), Vector2(-.12, .32), Vector2(-.08, .85), Vector2(.08, .85), Vector2(.12, .32), Vector2(.30, .10), Vector2(.30, -.2)], func(p: Vector2) -> float: return mundo.altura(p) - b), M.concreto, true)
func _passarela(no: Node3D, o: Dictionary) -> void:
	var top := -1e9; for p in o.p: top = maxf(top, mundo.altura(Vector2(p[0], p[1])))
	var y := top + 5.9 - no.position.y; var f := func(_p: Vector2) -> float: return y
	_sup(no, _extr(o, [Vector2(-1.2, -.35), Vector2(-1.2, 0), Vector2(1.2, 0), Vector2(1.2, -.35)], f), M.concreto, false)
	for s: float in [-1.15, 1.15]:
		for a: float in [.35, .7, 1.1]: _sup(no, _extr(o, [Vector2(s - .025, a), Vector2(s - .025, a + .05), Vector2(s + .025, a + .05), Vector2(s + .025, a)], f), M.amar if a > 1 else M.zinco, false)
	var n: int = o.p.size()
	for e in 2:
		var a := Vector2(o.p[0 if e == 0 else n - 1][0], o.p[0 if e == 0 else n - 1][1]); var b := Vector2(o.p[1 if e == 0 else n - 2][0], o.p[1 if e == 0 else n - 2][1]); var d := (a - b).normalized(); var g := mundo.altura(a) - no.position.y; var L := a - Vector2(o.x, o.z)
		_cx(no, Vector3(.6, y - g, .6), Vector3(L.x, (y + g) * .5 - .3, L.y), M.concreto, true); var r := _cx(no, Vector3(1.9, .22, sqrt(100.0 + pow(y - g, 2))), Vector3(L.x + d.x * 5, (y + g) * .5, L.y + d.y * 5), M.concreto); r.rotation = Vector3(atan2(y - g, 10.0), atan2(d.x, d.y), 0)
