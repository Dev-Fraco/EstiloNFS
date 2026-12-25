class_name Marcos
## Construcoes unicas: barragem do Acude do Cedro, Galinha Choca, placas da rota.
static func criar(m: Mundo) -> void:
	_barragem(m); _catedral(m); _cruzeiro(m); _galinha(m); _placas(m)
static func _add(m: Mundo, n: Node3D, g: Vector2, y: float) -> void: n.position = m.local(g, y); m.add_child(n); m.marcos.append([n, g, y])

static func _galinha(m: Mundo) -> void:
	var G: Dictionary = m.mapa.galinha; var malha := m._malha_glb("galinha", m.mats.rocha); var no := MeshInstance3D.new(); no.mesh = malha
	var sb := StaticBody3D.new(); sb.collision_layer = 1; var c := CollisionShape3D.new(); c.shape = malha.create_trimesh_shape(); sb.add_child(c); no.add_child(sb)
	_add(m, no, Vector2(G.pos[0], G.pos[1]), G.base)

## Acude do Cedro: barragem de 1906, pedroes, casaroes e espelho d'agua (tools/cedro.py)
const SO_VISUAL := ["grade", "corrente", "coluna", "poste", "lampada", "prata", "ferro", "madeira", "madeira_azul", "agua", "azul", "folha", "relva", "tijolao", "veneziana", "vitral", "zinco", "agulha", "moldura", "escuro"]
static func _barragem(m: Mundo) -> void:
	var D: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/cedro.json")); var g0 := Vector2(D.origem[0], D.origem[1]); var raiz := Node3D.new(); m.set_meta("cedro", D)
	for arq in ["cedro", "cedro_pedras", "cedro_agua"]:
		var c: Node = load("res://models/%s.glb" % arq).instantiate()
		for mi: MeshInstance3D in c.find_children("*", "MeshInstance3D", true, false):
			var malha: Mesh = mi.mesh.duplicate(); var no := MeshInstance3D.new(); no.mesh = malha; no.name = mi.name; raiz.add_child(no); var F := PackedVector3Array()
			for s in malha.get_surface_count():
				var nome: String = mi.mesh.surface_get_material(s).resource_name; malha.surface_set_material(s, m.mats.get("c_" + nome))
				if not nome in SO_VISUAL or nome == "grade":
					var ar := malha.surface_get_arrays(s); var V: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
					for i: int in ar[Mesh.ARRAY_INDEX]: F.append(V[i])
			if F.size():
				var sb := StaticBody3D.new(); sb.collision_layer = 1; var cs := CollisionShape3D.new(); var sh := ConcavePolygonShape3D.new(); sh.backface_collision = true; sh.set_faces(F); cs.shape = sh; sb.add_child(cs); no.add_child(sb)
			if mi.name == "agua": no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; no.visible = false; m.set_meta("cedro_agua", no)
			if mi.name == "muro": no.visible = false
			if mi.name == "detalhe": no.visibility_range_end = 900
		c.free()
	# balaustres do gradil em trechos de 40 m, so de perto
	var b := _balaustre(m.mats.c_prata); var P: Array = D.grade; var passo := 100
	for i0 in range(0, P.size(), passo):
		var bf := PackedFloat32Array(); var n := mini(passo, P.size() - i0); var cen := Vector3(P[i0 + n / 2][0], P[i0 + n / 2][1], P[i0 + n / 2][2])
		for i in n: var q: Array = P[i0 + i]; var s := sin(q[3]); var c := cos(q[3]); bf.append_array([c, 0.0, s, q[0] - cen.x, 0.0, 1.0, 0.0, q[1] - cen.y, -s, 0.0, c, q[2] - cen.z])
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = b; mm.instance_count = n; mm.buffer = bf; var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = cen; mi.visibility_range_end = 140; raiz.add_child(mi)
	# arvores plantadas sobre a pedra, em volta do chale
	var ma := MultiMesh.new(); ma.transform_format = MultiMesh.TRANSFORM_3D; ma.use_custom_data = true; ma.mesh = m.malhas.mata; ma.instance_count = D.arvores.size()
	for i in D.arvores.size(): var q: Array = D.arvores[i]; ma.set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 2.1).scaled(Vector3.ONE * q[3]), Vector3(q[0], q[1], q[2]))); ma.set_instance_custom_data(i, Color(.75 + .3 * fmod(i * .37, 1.0), .8 + .25 * fmod(i * .61, 1.0), .8, fmod(i * .29, 1.0)))
	var mia := MultiMeshInstance3D.new(); mia.multimesh = ma; mia.visibility_range_end = 1500; raiz.add_child(mia)
	var luz := []
	for q in D.luzes: var l := OmniLight3D.new(); l.position = Vector3(q[0], q[1] - .4, q[2]); l.omni_range = 15; l.light_color = Color(1, .95, .85); l.distance_fade_enabled = true; l.distance_fade_begin = 90; l.distance_fade_length = 30; l.visible = false; raiz.add_child(l); luz.append(l)
	m.set_meta("cedro_luz", luz); _add(m, raiz, g0, 0.0)
	var E := PackedVector2Array(); for q in D.eixo: E.append(Vector2(q[0], q[1]))
	m.marcos_piso = func(g: Vector2, y: float) -> bool:
		if absf(y - D.crista) > 2.5 or g.distance_squared_to(g0) > 90000.0: return false
		for i in E.size() - 1: if Geometry2D.get_closest_point_to_segment(g, E[i], E[i + 1]).distance_squared_to(g) < 9.0: return true
		return false
## Catedral, praca e CEP medidos em fotos (tools/catedral.py)
static func _catedral(m: Mundo) -> void:
	var D: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/catedral.json")); var raiz := Node3D.new(); var c: Node = load("res://models/catedral.glb").instantiate(); var F := PackedVector3Array()
	for mi: MeshInstance3D in c.find_children("*", "MeshInstance3D", true, false):
		var malha: Mesh = mi.mesh.duplicate(); var ve := mi.name != "colisao"
		for s in malha.get_surface_count():
			var nome: String = mi.mesh.surface_get_material(s).resource_name; if ve: malha.surface_set_material(s, m.mats.get("c_" + nome))
			if not nome in SO_VISUAL or nome in ["tijolao", "relva"]:
				var ar := malha.surface_get_arrays(s); var V: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
				for i: int in ar[Mesh.ARRAY_INDEX]: F.append(V[i])
		if ve: var no := MeshInstance3D.new(); no.mesh = malha; no.name = mi.name; raiz.add_child(no); if mi.name == "grade": no.visibility_range_end = 130; no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	c.free(); var sb := StaticBody3D.new(); sb.collision_layer = 1; var cs := CollisionShape3D.new(); var sh := ConcavePolygonShape3D.new(); sh.backface_collision = true; sh.set_faces(F); cs.shape = sh; sb.add_child(cs); raiz.add_child(sb)
	var ma := MultiMesh.new(); ma.transform_format = MultiMesh.TRANSFORM_3D; ma.use_custom_data = true; ma.mesh = m.malhas.juazeiro; ma.instance_count = D.arvores.size()
	for i in D.arvores.size(): var q: Array = D.arvores[i]; ma.set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 2.1).scaled(Vector3.ONE * q[3]), Vector3(q[0], q[1], q[2]))); ma.set_instance_custom_data(i, Color(.75 + .3 * fmod(i * .37, 1.0), .8 + .25 * fmod(i * .61, 1.0), .8, fmod(i * .29, 1.0)))
	var mia := MultiMeshInstance3D.new(); mia.multimesh = ma; mia.visibility_range_end = 700; raiz.add_child(mia)
	for q: Array in D.letreiros: var l := Label3D.new(); l.text = q[0]; l.font_size = 128; l.pixel_size = q[5] / 128.0; l.outline_size = 0; l.modulate = Color(.95, .95, .92) if q[0] == "CEP" else Color(.40, .22, .06); l.position = Vector3(q[1], q[2], q[3]); l.rotation.y = q[4]; l.visibility_range_end = 220; raiz.add_child(l)
	var luz: Array = m.get_meta("cedro_luz")
	for q in D.luzes: var l := OmniLight3D.new(); l.position = Vector3(q[0], q[1] - .5, q[2]); l.omni_range = 18; l.light_color = Color(1, .95, .85); l.distance_fade_enabled = true; l.distance_fade_begin = 90; l.distance_fade_length = 30; l.visible = false; raiz.add_child(l); luz.append(l)
	_add(m, raiz, Vector2(D.origem[0], D.origem[1]), 0.0)
## Pedra do Cruzeiro: rocha fraturada sobre o relevo, cruz, antenas e mato (tools/cruzeiro.py)
static func _cruzeiro(m: Mundo) -> void:
	var D: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/cruzeiro.json")); var raiz := Node3D.new(); var c: Node = load("res://models/cruzeiro.glb").instantiate()
	for mi: MeshInstance3D in c.find_children("*", "MeshInstance3D", true, false):
		var malha: Mesh = mi.mesh.duplicate(); for s in malha.get_surface_count(): malha.surface_set_material(s, m.mats.get("c_" + mi.mesh.surface_get_material(s).resource_name))
		var no := MeshInstance3D.new(); no.mesh = malha; no.name = mi.name; raiz.add_child(no)
		if mi.name == "rocha": var sb := StaticBody3D.new(); sb.collision_layer = 1; var cs := CollisionShape3D.new(); cs.shape = malha.create_trimesh_shape(); sb.add_child(cs); no.add_child(sb)
		else: no.visibility_range_end = 1500
	c.free(); var ma := MultiMesh.new(); ma.transform_format = MultiMesh.TRANSFORM_3D; ma.use_custom_data = true; ma.mesh = m.malhas.mata_longe; ma.instance_count = D.arvores.size()
	for i in D.arvores.size(): var q: Array = D.arvores[i]; ma.set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 2.1).scaled(Vector3.ONE * q[3]), Vector3(q[0], q[1], q[2]))); ma.set_instance_custom_data(i, Color(.75 + .3 * fmod(i * .37, 1.0), .8 + .25 * fmod(i * .61, 1.0), .8, fmod(i * .29, 1.0)))
	var mia := MultiMeshInstance3D.new(); mia.multimesh = ma; mia.visibility_range_end = 900; mia.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; raiz.add_child(mia); _add(m, raiz, Vector2(D.origem[0], D.origem[1]), 0.0)
## haste afunilada, colar e bola prateada, como no gradil original
static func _balaustre(mat: Material) -> Mesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for parte: Array in [[4, [[.030, 0.0], [.030, .98], [.034, 1.0], [.050, 1.20], [.054, 1.22], [.028, 1.235]]], [8, [[.026, 1.23], [.042, 1.25], [.049, 1.29], [.047, 1.34], [.033, 1.385], [0.0, 1.405]]]]:
		var n: int = parte[0]; var pf: Array = parte[1]
		for j in pf.size() - 1:
			for i in n:
				var q := []
				for e: Array in [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]]:
					var t: float = TAU * (e[0] + .5) / n; var p: Array = pf[e[1]]; var a: Array = pf[maxi(e[1] - 1, 0)] if n == 8 else pf[j]; var b: Array = pf[mini(e[1] + 1, pf.size() - 1)] if n == 8 else pf[j + 1]; var tn := t if n == 8 else TAU * (i + 1.0) / n
					q.append([Vector3(cos(t) * p[0], p[1], sin(t) * p[0]), Vector3(cos(tn) * (b[1] - a[1]), a[0] - b[0], sin(tn) * (b[1] - a[1])).normalized()])
				for w: int in [0, 1, 2, 0, 2, 3]: st.set_normal(q[w][1]); st.set_uv(Vector2.ZERO); st.set_color(Color.WHITE); st.add_vertex(q[w][0])
	var r := st.commit(); r.surface_set_material(0, mat); return r

static func _placas(m: Mundo) -> void:
	var verde := StandardMaterial3D.new(); verde.albedo_color = Color(.01, .22, .10); verde.roughness = .5; var cz := StandardMaterial3D.new(); cz.albedo_color = Color(.55, .55, .55)
	var cd := []; for c in JSON.parse_string(FileAccess.get_file_as_string("res://data/estrada.json")).cidades: if c[3] == 1: var na := m.na_rota(Vector2(c[1], c[2])); if na[1] < 2500: cd.append([na[0], c[0]])
	cd.sort_custom(func(a, b): return a[0] < b[0]); var total: float = m.rota_km[m.rota_km.size() - 1]; var km := 4.0; var i := 0
	while km < total - 2:
		while m.rota_km[i + 1] < km: i += 1
		var a := m.rota[i]; var b := m.rota[i + 1]; var d := (b - a).normalized(); var p := a.lerp(b, (km - m.rota_km[i]) / maxf(m.rota_km[i + 1] - m.rota_km[i], 1e-6)) + Vector2(-d.y, d.x) * (9.5 if km < m.mapa.km_br122 else 7.0)
		var no := Node3D.new(); no.rotation.y = atan2(-d.x, -d.y)
		var q := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(5.2, 2.1, .08); bm.material = verde; q.mesh = bm; q.position.y = 4.0; q.visibility_range_end = 900; no.add_child(q)
		for x: float in [-2.0, 2.0]: var c := MeshInstance3D.new(); var cm := BoxMesh.new(); cm.size = Vector3(.12, 5, .12); cm.material = cz; c.mesh = cm; c.position = Vector3(x, 2.4, -.1); c.visibility_range_end = 900; no.add_child(c)
		var px := ""; for c in cd: if px == "" and c[0] > km + 2 and c[1] != "Quixadá": px = "%s  %d km\n" % [c[1], roundi(c[0] - km)]
		var l := Label3D.new(); l.text = px + "Quixadá  %d km" % roundi(total - km); l.font_size = 96; l.pixel_size = .0062; l.outline_size = 0; l.position = Vector3(0, 4, .06); l.visibility_range_end = 500; no.add_child(l)
		_add(m, no, p, m.h_longe(p.x, p.y)); m.marcos.back().append("placa"); km += 6.0
## placas assentam no terreno quando o bloco carrega
static func assentar(m: Mundo) -> void:
	for e in m.marcos:
		if e.size() == 4 and m.blocos.has(Mundo.chave(e[1])): var y := m.altura(e[1]); if absf(y - e[2]) > .05: e[2] = y; e[0].position.y = y; e[0].reset_physics_interpolation()
