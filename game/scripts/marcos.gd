class_name Marcos
## Construcoes unicas: barragem do Acude do Cedro, Galinha Choca, placas da rota.
static func criar(m: Mundo) -> void:
	_barragem(m); _galinha(m); _placas(m)
static func _add(m: Mundo, n: Node3D, g: Vector2, y: float) -> void: n.position = m.local(g, y); m.add_child(n); m.marcos.append([n, g, y])

static func _galinha(m: Mundo) -> void:
	var G: Dictionary = m.mapa.galinha; var malha := m._malha_glb("galinha", m.mats.rocha); var no := MeshInstance3D.new(); no.mesh = malha
	var sb := StaticBody3D.new(); sb.collision_layer = 1; var c := CollisionShape3D.new(); c.shape = malha.create_trimesh_shape(); sb.add_child(c); no.add_child(sb)
	_add(m, no, Vector2(G.pos[0], G.pos[1]), G.base)

## 415 m de crista, 4 m de largura, 20 m de altura, raio de 254 m
static func _barragem(m: Mundo) -> void:
	var D: Dictionary = m.mapa.barragem; var A: Array = D.arco; var top: float = D.topo; var cen := Vector2(D.centro[0], D.centro[1]); var g0 := Vector2(A[A.size() / 2][0], A[A.size() / 2][1])
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var n := A.size(); var alt := func(t: float) -> float: return 3.0 + 18.5 * (1.0 - pow(absf(t * 2 - 1), 2.2))
	# perfil: (raio relativo, altura relativa ao topo). Interior do arco/exterior em rampa de alvenaria
	var perf := func(t: float) -> Array:
		var h: float = alt.call(t); var b: float = 2.0 + h * .55; return [Vector2(-2.6, -h), Vector2(-2.0, -.75), Vector2(-2.3, -.45), Vector2(-2.3, 0), Vector2(2.3, 0), Vector2(2.3, -.45), Vector2(2.0, -.75), Vector2(b, -h)]
	for i in n - 1:
		var P0 := Vector2(A[i][0], A[i][1]); var P1 := Vector2(A[i + 1][0], A[i + 1][1]); var d0 := (P0 - cen).normalized(); var d1 := (P1 - cen).normalized(); var p0: Array = perf.call(float(i) / (n - 1)); var p1: Array = perf.call(float(i + 1) / (n - 1)); var u0 := i * 7.03; var u1 := (i + 1) * 7.03; var vv := 0.0
		for q in p0.size() - 1:
			var a: Vector2 = p0[q]; var b: Vector2 = p0[q + 1]; var c: Vector2 = p1[q]; var e: Vector2 = p1[q + 1]
			var pt := func(P: Vector2, d: Vector2, s: Vector2) -> Vector3: var w := P + d * s.x - g0; return Vector3(w.x, s.y, w.y)
			var va: Vector3 = pt.call(P0, d0, a); var vb: Vector3 = pt.call(P0, d0, b); var vc: Vector3 = pt.call(P1, d1, c); var ve: Vector3 = pt.call(P1, d1, e); var l0 := a.distance_to(b); var nn := (vb - va).cross(vc - va).normalized()
			if nn.dot(Vector3(d0.x * (-1 if q < 3 else 1 if q > 3 else 0), 1 if q == 3 else 0.0, d0.y * (-1 if q < 3 else 1 if q > 3 else 0))) < 0: nn = -nn
			for t: Array in [[va, u0, vv], [vb, u0, vv + l0], [vc, u1, vv], [vb, u0, vv + l0], [ve, u1, vv + l0], [vc, u1, vv]]: st.set_normal(nn); st.set_uv(Vector2(t[1], t[2])); st.add_vertex(t[0])
			vv += l0
	st.generate_tangents(); var malha := st.commit(); malha.surface_set_material(0, m.mats.pedra)
	var no := MeshInstance3D.new(); no.mesh = malha; var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var sh := malha.create_trimesh_shape(); sh.backface_collision = true; cs.shape = sh; sb.add_child(cs); no.add_child(sb)
	# parapeito: pilares de pedra e grade de ferro dos dois lados
	var pil := BoxMesh.new(); pil.size = Vector3(.45, 1.25, .45); var pm := StandardMaterial3D.new(); pm.albedo_texture = m._tx("concreto_cor.jpg"); pm.normal_enabled = true; pm.normal_texture = m._tx("concreto_nor.jpg"); pm.uv1_triplanar = true; pm.uv1_scale = Vector3(.6, .6, .6); pm.albedo_color = Color(1.0, .95, .86); pil.material = pm; var cap := BoxMesh.new(); cap.size = Vector3(.62, .14, .62); cap.material = pm; var tc: Array[Transform3D] = []; var fe := StandardMaterial3D.new(); fe.albedo_color = Color(.10, .12, .12); fe.metallic = .7; fe.roughness = .5
	var barra := BoxMesh.new(); barra.size = Vector3(1, .06, .06); barra.material = fe; var bal := BoxMesh.new(); bal.size = Vector3(.035, .9, .035); bal.material = fe
	var tp: Array[Transform3D] = []; var tb: Array[Transform3D] = []; var tl: Array[Transform3D] = []
	for lado: float in [-1.8, 1.8]:
		var ant := Vector3.INF; var np := 104
		for i in np + 1:
			var f := float(i) / np * (n - 1); var i0 := mini(int(f), n - 2); var P := Vector2(A[i0][0], A[i0][1]).lerp(Vector2(A[i0 + 1][0], A[i0 + 1][1]), f - i0); var d := (P - cen).normalized(); var w := P + d * lado - g0; var v := Vector3(w.x, 0, w.y); var bs := Basis(Vector3.UP, atan2(d.x, d.y)); tp.append(Transform3D(bs, v + Vector3(0, .6, 0))); tc.append(Transform3D(bs, v + Vector3(0, 1.28, 0)))
			if ant != Vector3.INF:
				var mid := (ant + v) * .5; var L := ant.distance_to(v)
				for y: float in [.2, 1.05]: tb.append(Transform3D(bs * Basis.from_scale(Vector3(L, 1, 1)), mid + Vector3(0, y, 0)))
				for q in range(1, 13): tl.append(Transform3D(bs, ant.lerp(v, q / 13.0) + Vector3(0, .62, 0)))
			ant = v
	for e: Array in [[pil, tp], [cap, tc], [barra, tb], [bal, tl]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = e[0]; mm.instance_count = e[1].size()
		var bf := PackedFloat32Array()
		for t: Transform3D in e[1]: bf.append_array([t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y, t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z])
		mm.buffer = bf
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.custom_aabb = AABB(Vector3(-260, -30, -260), Vector3(520, 40, 520)); no.add_child(mi)
		if e[0] == bal: mi.visibility_range_end = 420
	_add(m, no, g0, top)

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
