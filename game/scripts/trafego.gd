class_name Trafego
extends Node3D
## Carros que seguem as ruas reais. Quantidade conforme a via: cidade cheia, interior vazio.
const CORES := [Color(.8, .8, .8), Color(.12, .12, .13), Color(.45, .46, .48), Color(.7, .7, .68), Color(.35, .04, .04), Color(.05, .12, .3), Color(.55, .48, .35), Color(.1, .25, .15)]
var mundo: Mundo; var jogador: Carro; var carros: Array = []; var limite := 26; var _t := 0.0; var noite := 0.0; var meta := 0
func limpar() -> void:
	for c in carros: c.no.queue_free()
	carros.clear()
func mover(d: Vector3) -> void:
	for c in carros: c.no.position += d; c.no.reset_physics_interpolation()
func abrir_espaco(p: Vector3) -> void: # tira os carros de onde o jogador vai reaparecer
	for i in range(carros.size() - 1, -1, -1):
		if carros[i].no.position.distance_to(p) < 13: carros[i].no.queue_free(); carros.remove_at(i)
func _physics_process(dt: float) -> void:
	if not jogador or jogador.freeze: return
	var g := mundo.global2d(jogador.global_position); _t -= dt
	if _t < 0:
		_t = .2; var p := jogador.piso; meta = limite if p.urbano and p.tipo == 0 else int(limite * .6) if p.urbano and p.tipo == 1 else int(limite * .5) if p.via >= 0 and p.via <= 2 else 3
		if carros.size() < meta: _nascer(g)
	var P := jogador.global_position; var VJ := jogador.linear_velocity
	for i in range(carros.size() - 1, -1, -1):
		var c: Dictionary = carros[i]; var no: RigidBody3D = c.no; var d := no.position.distance_to(P)
		if d > 520 or (d > 230 and (no.position - P).dot(-jogador.global_transform.basis.z) < 0 and VJ.length() > 8) or c.morto > 7 or (carros.size() > meta + 6 and d > 330): no.queue_free(); carros.remove_at(i); continue
		if not no.freeze: c.morto += dt; continue
		_andar(c, dt, P, VJ, d)
func _nascer(g: Vector2) -> void:
	var fr := -jogador.global_transform.basis.z; var af := atan2(fr.z, fr.x); var vp: int = jogador.piso.via; var principal := vp >= 0 and vp <= 3
	for tent in 24:
		# a maioria nasce a frente e na mesma categoria de via do jogador
		var foco := randf() < .8; var a := af + randf_range(-.45, .45) if foco else randf() * TAU; var q := g + Vector2.from_angle(a) * randf_range(120, 420); var b = mundo.blocos.get(Mundo.chave(q))
		if not b or b.vias.is_empty(): continue
		var i := -1; var pq := q - Vector2(b.k) * Mundo.CS; var md := 70.0 if foco else 200.0
		for t in b.vias.size():
			var w: Dictionary = b.vias[t]
			if w.cl >= 6 or (foco and principal and w.cl > 3): continue
			var dd: float = pq.distance_to(w.p[0]) if w.p.size() < 3 else minf(pq.distance_to(w.p[0]), pq.distance_to(w.p[w.p.size() / 2]))
			if dd < md: md = dd; i = t
		if i < 0: continue
		var v: Dictionary = b.vias[i]
		if v.sf == 2 and randf() < .7: continue
		var W: Vector2 = Vector2(b.k) * Mundo.CS + v.p[0]
		if W.distance_to(g) < 110 or W.distance_to(g) > 450: continue
		var ok := true
		for c in carros: if mundo.global2d(c.no.position).distance_to(W) < 16: ok = false
		if not ok: continue
		var r := randf(); var n: String = "onibus" if v.cl <= 3 and v.fl & 4 and r < .10 else "caminhao" if v.cl <= 2 and r < (.08 if v.fl & 4 else .32) else ["gorila", "uninho", "chevara", "opalina", "gorila", "uninho"][randi() % 6]
		var vis := Carro.visual(n, CORES[randi() % CORES.size()] if n != "onibus" else [Color(.85, .85, .82), Color(.75, .6, .1), Color(.1, .3, .55)][randi() % 3]); var no := RigidBody3D.new(); no.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC; no.freeze = true; no.collision_layer = 8; no.collision_mask = 1 | 2 | 4 | 8; no.add_child(vis.no)
		var L := 11.5 if n == "onibus" else 8.6 if n == "caminhao" else 4.0; var LW := 2.4 if L > 5 else 1.6; no.mass = 7000.0 if L > 5 else 950.0; var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(LW, 2.4 if L > 5 else 1.05, L); cs.shape = bx; cs.position.y = 1.7 if L > 5 else .78; no.add_child(cs); add_child(no)
		if L < 5:
			var J: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://models/carros.json"))[n]
			for w in 4: var rd: Node3D = vis.roda.duplicate(); rd.position = Vector3(J.bitola * .5 * (-1 if w % 2 == 0 else 1), J.wr, -J.eixos[0 if w < 2 else 1]); no.add_child(rd)
			vis.roda.free()
		var c := {no = no, k = b.k, i = i, s = 0.0, inv = not (v.fl & 1) and randf() < .5, v = 0.0, L = L, morto = 0.0, vis = vis, f = randf_range(.8, 1.1), par = 0.0}; c.v = _vmax(v) * c.f; carros.append(c); _luz(c); _pos(c, true)
		no.body_entered.connect(func(_x): pass)
		return
func _vmax(v: Dictionary) -> float: return minf([27.0, 23.0, 16.0, 13.0, 10.0, 11.0, 6.0, 6.0][v.cl] * [1.0, .75, .62][v.sf], v.vel / 3.6 * 1.08 if v.vel else 99.0)
func _luz(c: Dictionary) -> void: c.vis.farol.emission_energy_multiplier = .1 + noite * 5; c.vis.lanterna.emission_energy_multiplier = .15 + noite * 1.5
func luzes(n: float) -> void:
	if absf(n - noite) < .1: return
	noite = n; for c in carros: _luz(c)
func _pos(c: Dictionary, teleporta := false) -> bool:
	var b = mundo.blocos.get(c.k)
	if not b: c.morto = 99.0; return false
	var v: Dictionary = b.vias[c.i]; var Q: PackedVector2Array = v.p; var s: float = c.s; var n := Q.size()
	for j in n - 1:
		var a := Q[n - 1 - j] if c.inv else Q[j]; var e := Q[n - 2 - j] if c.inv else Q[j + 1]; var l := a.distance_to(e)
		if s > l: s -= l; continue
		var d := (e - a) / maxf(l, .01); var lat: float = v.w * ((.25 if v.fl >> 5 != 3 else 1.8 / v.w) if not (v.fl & 1) else (.19 if v.fl >> 5 != 2 else (.55 + 5.32 - v.w * .5) / v.w if c.f < .95 else (.55 + 1.8 - v.w * .5) / v.w) * (1.0 if v.fl >> 5 == 2 or c.f > .95 else -1.0)); var p := a + d * s + Vector2(-d.y, d.x) * lat; var W := Vector2(c.k) * Mundo.CS + p; var y := mundo.altura(W); var y2 := mundo.altura(W + d * 2.0)
		if v.y.size(): var ya: float = v.y[n - 1 - j if c.inv else j]; var yb: float = v.y[n - 2 - j if c.inv else j + 1]; y = lerpf(ya, yb, s / maxf(l, .01)); y2 = y + (yb - ya) / maxf(l, .5) * 2.0
		var alvo := Transform3D(Basis.looking_at(Vector3(d.x, (y2 - y) / 2.0, d.y)), mundo.local(W, y + .04)); var no: RigidBody3D = c.no
		if teleporta: no.transform = alvo; no.reset_physics_interpolation()
		else: no.transform = Transform3D(no.transform.basis.orthonormalized().slerp(alvo.basis, .14), Vector3(lerpf(no.position.x, alvo.origin.x, .3), alvo.origin.y, lerpf(no.position.z, alvo.origin.z, .3)))
		return true
	var fim := Vector2(c.k) * Mundo.CS + (Q[0] if c.inv else Q[n - 1]); var op := []; var ant := (Q[0] - Q[1] if c.inv else Q[n - 1] - Q[n - 2]).normalized()
	for t in mundo.ligacoes(fim):
		if t[0] == c.k and t[1] == c.i: continue
		var w: Dictionary = mundo.blocos[t[0]].vias[t[1]]
		if (w.fl & 1 and t[2] == 1) or w.cl == 7: continue
		var R: PackedVector2Array = w.p; var d2 := (R[1] - R[0] if t[2] == 0 else R[R.size() - 2] - R[R.size() - 1]).normalized(); var x := ant.dot(d2)
		if x > -.5: op.append([t, (x + 1) * (3.0 if w.cl == v.cl else 1.0) * (1.0 if w.sf <= v.sf else .3)])
	if op.is_empty():
		if v.fl & 1: c.morto = 99.0; return false
		c.inv = not c.inv; c.s = 0.0; c.v = 2.0; return true
	var tot := 0.0; for x in op: tot += x[1]
	var r := randf() * tot
	for x in op:
		r -= x[1]
		if r <= 0: c.k = x[0][0]; c.i = x[0][1]; c.inv = x[0][2] == 1; c.s = maxf(s, 0.0); break
	return true
func _andar(c: Dictionary, dt: float, P: Vector3, VJ: Vector3, dj: float) -> void:
	var b = mundo.blocos.get(c.k)
	if not b: c.morto = 99.0; return
	var no: RigidBody3D = c.no; var fr := -no.transform.basis.z; var alvo: float = _vmax(b.vias[c.i]) * c.f; var vis: float = 6.0 + c.v * 1.4 + c.L * .5
	var to := P - no.position; var fd := to.dot(fr)
	if fd > 0 and fd < vis and (to - fr * fd).length() < 1.9: alvo = minf(alvo, maxf(0, VJ.dot(fr)) * .8 * clampf((fd - 5) / vis, 0, 1))
	for o in carros:
		if o == c: continue
		to = o.no.position - no.position; fd = to.dot(fr)
		if fd > 0 and fd < vis + o.L * .5 and (to - fr * fd).length() < 1.7 and (-o.no.transform.basis.z).dot(fr) > -.4: alvo = minf(alvo, o.v * clampf((fd - c.L * .5 - o.L * .5 - 2) / 8, 0, 1))
	c.par = c.par + dt if c.v < .3 else 0.0
	if c.par > 14: c.morto = 99.0
	c.v = move_toward(c.v, alvo, dt * (3.0 if alvo > c.v else 9.0)); c.s += c.v * dt; _pos(c)
	# batida do jogador solta o carro para a fisica
	if dj < 9:
		var rel: Vector3 = VJ - fr * c.v; var pr: Vector3 = no.global_transform.affine_inverse() * P
		if rel.length() > 2.5 and absf(pr.x) < (2.4 if c.L > 5 else 1.75) + absf(rel.dot(no.transform.basis.x)) * dt * 2 and absf(pr.z) < c.L * .5 + 2.2 + rel.length() * dt * 2 and rel.dot((no.position - P).normalized()) > 0: no.freeze = false; no.linear_velocity = fr * c.v; c.v = 0.0
